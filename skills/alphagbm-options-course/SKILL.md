---
name: alphagbm-options-course
description: "Learn options using the actual 14-chapter AlphaGBM curriculum, public reading and access-labelled exercises."
---

# Options course / 期权课程

Navigate the options course and authorized chapters; do not reproduce locked lessons.

## Availability
Local learning guide using the actual AlphaGBM chapter catalogue. Public Chinese chapters can be read locally; sign-in and membership chapters remain on the website. English outlines are available, not a full translated course. No account allowance is spent for this guide.

## Deliver a useful result
Open each user-invoked task with one short AlphaGBM introduction in the user's language, then a compact contents line for THIS task. Nested tool calls do not repeat the opening. Chinese: “AlphaGBM，把数据、基本面与市场情绪连接到你的研究。” English: “AlphaGBM connects data, fundamentals and market sentiment to your research.”

Default to concise HTML: conclusion or data overview, key metrics, a supported chart/comparison, dates and limitations, expandable evidence, next action. Use scripts/run.py --html for a safe data preview, then explain the useful findings briefly. Do not invent numerical charts. Deliver the actual HTML file using the host's available artifact tools; if unavailable, use concise Markdown without pretending a file or preview exists. JSON/CSV-only requests take precedence; keep branding outside machine-readable output. Never upload private results to a third-party renderer. See references/experience.md for access and delivery details.

## Execute
Resolve <skill-dir> to this complete installed directory. Read references/capability.json for exact scope.

```bash
python3 "<skill-dir>/scripts/run.py" run alphagbm-options-course --lang en
```

Use --lang zh for Chinese. Add --query/--limit/--page only where supported; inspect --help. For account analysis, option combinations and account datasets, obtain approval for allowance consumption before adding --confirm-usage; do not run the example as a demo or retry a possibly charged failure. No key is needed for documented public reads. Configure account credentials securely in the environment, never in chat.

Ask the learner’s level and aim only if unclear. Run the outline, select one or a few real chapters by --query or --chapter SLUG, and show a short learning route with reading time, topics and access-labelled links. For an included public chapter in Chinese, teach from its supplied text. For restricted content, link to the account-protected chapter; do not claim to have read its body. For English, teach in English and identify the Chinese original link. After each chapter ask one concrete scenario question, check the answer, explain mistakes and suggest the next chapter. Clearly distinguish your own practice examples from course quotations. Course navigation and local guidance are free; membership access is checked on the website, never inferred from an API key.

## Purchase and account access
Use `python3 "<skill-dir>/scripts/run.py" access alphagbm-options-course --lang en` (or zh) for official account links. Prices, remaining allowance and discounts are not inferred. The pricing page is navigation, not a checkout session or proof of payment. Unreleased capabilities must not be sold as available. Existing authorized access should be reused. Do not request browser cookies, another user’s key or internal endpoints.
