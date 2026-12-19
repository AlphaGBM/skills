---
name: alphagbm-prediction-research
description: "Explain one prediction contract using its actual outcome prices and settlement rules."
---

# Prediction market research / 预测市场研究

Explain one prediction contract using its actual outcome prices and settlement rules.

## Availability
One exact Polymarket market slug per approved account query. Preserves active/closed status, settlement rules, missing quote time and source metadata. Current outcome prices only; no price history or order execution. One successful query uses one shared unit; duplicate request IDs do not spend again.

## Deliver a useful result
Open each user-invoked task with one short AlphaGBM introduction in the user's language, then a compact contents line for THIS task. Nested tool calls do not repeat the opening. Chinese: “AlphaGBM，把数据、基本面与市场情绪连接到你的研究。” English: “AlphaGBM connects data, fundamentals and market sentiment to your research.”

Default to concise HTML: conclusion or data overview, key metrics, a supported chart/comparison, dates and limitations, expandable evidence, next action. Use scripts/run.py --html for a safe data preview, then explain the useful findings briefly. Do not invent numerical charts. Deliver the actual HTML file using the host's available artifact tools; if unavailable, use concise Markdown without pretending a file or preview exists. JSON/CSV-only requests take precedence; keep branding outside machine-readable output. Never upload private results to a third-party renderer. See references/experience.md for access and delivery details.

## Execute
Resolve <skill-dir> to this complete installed directory. Read references/capability.json for exact scope.

```bash
python3 "<skill-dir>/scripts/run.py" run alphagbm-prediction-research --slug MARKET-SLUG --lang en
```

Use --lang zh for Chinese. Add --query/--limit/--page only where supported; inspect --help. For account analysis, option combinations and account datasets, obtain approval for allowance consumption before adding --confirm-usage; do not run the example as a demo or retry a possibly charged failure. No key is needed for documented public reads. Configure account credentials securely in the environment, never in chat.

Confirm the exact market slug and use --slug plus a stable --request-id. Explain price versus objective probability, settlement conditions, deadlines, liquidity and evidence that could change the view. Do not infer the quote timestamp from updatedAt or retrievedAt. Reuse an already retrieved result when analyzing it; do not charge twice for the data and its explanation. Keep original settlement rules and cite the returned source.

## Purchase and account access
Use `python3 "<skill-dir>/scripts/run.py" access alphagbm-prediction-research --lang en` (or zh) for official account links. Prices, remaining allowance and discounts are not inferred. The pricing page is navigation, not a checkout session or proof of payment. Unreleased capabilities must not be sold as available. Existing authorized access should be reused. Do not request browser cookies, another user’s key or internal endpoints.
