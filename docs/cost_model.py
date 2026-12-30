"""Cost model for docs/07-cost.md. Edit the assumptions, then run: python docs/cost_model.py"""

ANALYSES_PER_DAY = 100
WORKING_DAYS = 22
EVAL_ANALYSES_PER_MONTH = 800     # 8 regression runs x 100 golden cases
CACHE_HIT_SHARE = 0.80            # share of the cacheable prefix read from cache; the rest is rewritten

# step: (tier, input tokens, cacheable part of input, output tokens, calls per analysis)
STEPS = {
    "Input screening and PII check": ("small", 3_000, 1_000, 300, 1.0),
    "Requirement extraction":        ("main",  8_000, 4_000, 1_500, 1.0),
    "Retrieval query planning":      ("small", 2_000, 1_000, 400, 1.0),
    "Solution generation":           ("main",  30_000, 8_000, 6_000, 1.0),
    "Validation critic":             ("main",  22_000, 8_000, 2_000, 1.0),
    "Revision loop (30% of runs)":   ("main",  34_000, 8_000, 4_000, 0.3),
    "Change plan (40% of runs)":     ("main",  10_000, 4_000, 2_000, 0.4),
    "Follow-up questions (4)":       ("main",  12_000, 8_000, 700, 4.0),
    "Groundedness check":            ("small", 20_000, 2_000, 500, 1.0),
}

# USD per 1M tokens, EU-resident endpoints: (input, cache read, cache write, output)
PRICES = {
    "AWS Bedrock (EU geo profile)": {
        "main":  (2.20, 0.11, 2.75, 11.00),      # Claude Sonnet 5.5
        "small": (0.11, 0.011, 0.1375, 0.55),    # Claude Haiku 5.5, prompts <= 100K
    },
    "Azure OpenAI (EU Data Zone)": {
        "main":  (2.40, 0.12, 3.00, 12.00),      # GPT-6.2 Sol
        "small": (0.12, 0.012, 0.15, 0.60),      # GPT-6 Luna
    },
    "Google Vertex AI (EU multi-region)": {
        "main":  (1.65, 0.0825, 2.0625, 8.25),   # Gemini 4 Hydrogen
        "small": (0.275, 0.0275, 0.275, 1.65),   # Gemini 3.1 Flash-Lite (no write surcharge assumed)
    },
}


def step_cost(prices, step, cache=True):
    tier, inp, cacheable, out, calls = step
    p_in, p_read, p_write, p_out = prices[tier]
    if cache:
        read = cacheable * CACHE_HIT_SHARE
        write = cacheable - read
        cost = (inp - cacheable) * p_in + read * p_read + write * p_write + out * p_out
    else:
        cost = inp * p_in + out * p_out
    return cost * calls / 1_000_000


if __name__ == "__main__":
    live = ANALYSES_PER_DAY * WORKING_DAYS
    total_in = sum(s[1] * s[4] for s in STEPS.values())
    total_out = sum(s[3] * s[4] for s in STEPS.values())
    print(f"Tokens per analysis: input {total_in:,.0f}, output {total_out:,.0f}")
    print(f"Tokens per month (live): input {total_in*live/1e6:,.0f}M, output {total_out*live/1e6:,.1f}M")
    for name, prices in PRICES.items():
        per = sum(step_cost(prices, s) for s in STEPS.values())
        raw = sum(step_cost(prices, s, cache=False) for s in STEPS.values())
        print(f"\n{name}")
        for label, s in STEPS.items():
            print(f"  {label:<32} ${step_cost(prices, s):.4f}")
        print(f"  per analysis ${per:.3f} (no caching ${raw:.3f})")
        print(f"  live ${per*live:,.0f} + evals ${per*EVAL_ANALYSES_PER_MONTH:,.0f}"
              f" = ${per*(live+EVAL_ANALYSES_PER_MONTH):,.0f}/month")
        for factor in (10, 100):
            print(f"  at {factor}x volume (live only): ${per*live*factor:,.0f}/month")
