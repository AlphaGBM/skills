---
name: alphagbm-option-strategies
description: "Evaluate cash-secured puts, covered calls, put credit spreads and collars with explicit holdings and expiry payoff."
---

# Options strategy comparison / 期权策略推荐

Compare cash-backed, covered and protected option strategies according to holdings and cash.

## Availability
Four explicit positions: cash-secured put, covered call, put credit spread and collar. One approved chain query; local expiry payoff calculations. Indicative bid/ask, never an order or guaranteed fill.

## Deliver a useful result
Open each user-invoked task with one short AlphaGBM introduction in the user's language, then a compact contents line for THIS task. Nested tool calls do not repeat the opening. Chinese: “AlphaGBM，把数据、基本面与市场情绪连接到你的研究。” English: “AlphaGBM connects data, fundamentals and market sentiment to your research.”

Default to concise HTML: conclusion or data overview, key metrics, a supported chart/comparison, dates and limitations, expandable evidence, next action. Use scripts/run.py --html for a safe data preview, then explain the useful findings briefly. Do not invent numerical charts. Deliver the actual HTML file using the host's available artifact tools; if unavailable, use concise Markdown without pretending a file or preview exists. JSON/CSV-only requests take precedence; keep branding outside machine-readable output. Never upload private results to a third-party renderer. See references/experience.md for access and delivery details.

## Execute
Resolve <skill-dir> to this complete installed directory. Read references/capability.json for exact scope.

```bash
python3 "<skill-dir>/scripts/run.py" run alphagbm-option-strategies --ticker NVDA --expiry YYYY-MM-DD --portfolio-strategy cash_secured_put --strike STRIKE --cash CASH --contracts 1 --multiplier 100 --fees-total FEES --lang en
```

Use --lang zh for Chinese. Add --query/--limit/--page only where supported; inspect --help. For account analysis, option combinations and account datasets, obtain approval for allowance consumption before adding --confirm-usage; do not run the example as a demo or retry a possibly charged failure. No key is needed for documented public reads. Configure account credentials securely in the environment, never in chat.

Ask which of the four positions the user wants, ticker, expiry, short strike, protective put strike where applicable, contracts, verified contract multiplier, available cash, owned shares and cost basis when covered, and total fees. Do not infer holdings or silently assume a 100-share deliverable. Run with --portfolio-strategy, --contracts, --multiplier, --fees-total, --cash, --shares and --cost-basis as applicable; --protective-strike for spread/collar. One --request-id and --confirm-usage authorize one chain dataset query. Present premium, cash/share coverage, break-even, maximum loss, capped upside and expiry payoff chart. Quote observation time may be unknown; show indicative results, not executable terms. Early assignment/dividends and adjusted deliverables require verification. Preserve a partial result and its receipt when a leg quote is missing; do not automatically spend another unit. Scores from the website are not invented for combinations.

## Purchase and account access
Use `python3 "<skill-dir>/scripts/run.py" access alphagbm-option-strategies --lang en` (or zh) for official account links. Prices, remaining allowance and discounts are not inferred. The pricing page is navigation, not a checkout session or proof of payment. Unreleased capabilities must not be sold as available. Existing authorized access should be reused. Do not request browser cookies, another user’s key or internal endpoints.
