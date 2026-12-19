---
name: alphagbm-option-analysis
description: "Analyze one exact option contract using AlphaGBM website scores."
---

# Single option analysis / 单只期权分析

Analyze an exact option contract, not an entire ticker scan.

## Availability
Requires an account key, explicit allowance approval and exact expiry/strike/right. Quotes and scores retain missing-data flags. No automatic paid retries. Requires server exactContract capability.

## Deliver a useful result
Open each user-invoked task with one short AlphaGBM introduction in the user's language, then a compact contents line for THIS task. Nested tool calls do not repeat the opening. Chinese: “AlphaGBM，把数据、基本面与市场情绪连接到你的研究。” English: “AlphaGBM connects data, fundamentals and market sentiment to your research.”

Default to concise HTML: conclusion or data overview, key metrics, a supported chart/comparison, dates and limitations, expandable evidence, next action. Use scripts/run.py --html for a safe data preview, then explain the useful findings briefly. Do not invent numerical charts. Deliver the actual HTML file using the host's available artifact tools; if unavailable, use concise Markdown without pretending a file or preview exists. JSON/CSV-only requests take precedence; keep branding outside machine-readable output. Never upload private results to a third-party renderer. See references/experience.md for access and delivery details.

## Execute
Resolve <skill-dir> to this complete installed directory. Read references/capability.json for exact scope.

```bash
python3 "<skill-dir>/scripts/run.py" run alphagbm-option-analysis --ticker NVDA --expiry YYYY-MM-DD --strike STRIKE --right PUT --strategy sell_put --lang en
```

Use --lang zh for Chinese. Add --query/--limit/--page only where supported; inspect --help. For account analysis, option combinations and account datasets, obtain approval for allowance consumption before adding --confirm-usage; do not run the example as a demo or retry a possibly charged failure. No key is needed for documented public reads. Configure account credentials securely in the environment, never in chat.

Confirm the underlying, expiry, strike, CALL/PUT and buy/sell direction. Preserve contract identity and quote time. Scores are strategy references, not probabilities. A missing contract must never be replaced with a higher-ranked candidate.

## Purchase and account access
Use `python3 "<skill-dir>/scripts/run.py" access alphagbm-option-analysis --lang en` (or zh) for official account links. Prices, remaining allowance and discounts are not inferred. The pricing page is navigation, not a checkout session or proof of payment. Unreleased capabilities must not be sold as available. Existing authorized access should be reused. Do not request browser cookies, another user’s key or internal endpoints.
