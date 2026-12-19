# AlphaGBM Skills

**Bring AlphaGBM datasets, stock and options research, and courses into your AI workspace.**

[中文](docs/README.zh.md) · [Install one task](docs/INSTALLATION.md) · [Capabilities](docs/CATALOG.md) · [Access and pricing](docs/ACCESS.md) · [Upgrade from v3](docs/MIGRATION.md)

## Choose what you need

| Need | Start here |
|---|---|
| Learn how to use AlphaGBM | `alphagbm-guide` |
| Get data | One dataset per Skill: news, research, macro, sentiment, compute, and other scoped datasets |
| Research one stock | `alphagbm-stock-research` |
| Analyze an exact option | `alphagbm-option-analysis` — exact contract, original website scoring |
| Find opportunities | `alphagbm-opportunities` — dated stock or option candidates |
| Compare option strategies | `alphagbm-option-strategies` — four positions with cash/share coverage and expiry payoff |
| Understand prediction markets | `alphagbm-prediction-research` — outcome prices and settlement rules |
| Learn | `alphagbm-stocks-course`, `alphagbm-options-course` — actual chapter learning paths |

**This branch is the v4.1 completion candidate, not a production availability claim.** It implements 23 task packages; Nasdaq historical membership/valuation and social discussion datasets still stop because a customer-facing data source is not configured. New account endpoints require the matching backend release. See [verification](docs/VERIFICATION.md) for what has actually been exercised. Installation does not create a subscription or grant dataset access.

## First useful result

Install the news package into your chosen client, then ask: “Use AlphaGBM to show a few published news items, with dates and sources. Give me a concise HTML preview.”

```sh
git clone https://github.com/AlphaGBM/skills.git alphagbm-skills-v4
cd alphagbm-skills-v4
git checkout --detach 09891e29a720c91fff8797561a56231fd4f73327
test ! -e .agents/skills/alphagbm-data-news && test ! -L .agents/skills/alphagbm-data-news && npx skills@1.9.0 add . --skill alphagbm-data-news --agent codex --copy -y
python3 .agents/skills/alphagbm-data-news/scripts/run.py run alphagbm-data-news --lang en --limit 3 --html news.html
```

This command installs the verified v4 package revision from the official repository after this release PR is merged. Before merge, reviewers use the contributor checkout linked in PR #40. The existing-directory guard stops instead of overwriting an installed package; upgrade instructions preserve customizations. For Claude Code/Cursor and WorkBuddy see the host-specific installation guide. Do not install all packages by default. The Python runner needs Python 3.9+ and no additional package dependencies.

Results start with a short introduction and task contents, then concise evidence. HTML is delivered as a real artifact when the host supports it; JSON data remains available. No synthetic fallback, fabricated dates, prices or subscription discounts.

## Plugins for Cursor and compatible clients

The repository also distributes three plugins: published news, free research and decision review, and free investing methods. See [Cursor marketplace configuration](.cursor-plugin/marketplace.json) and the [plugin installation guides](plugins/README.md). GitHub installation and official store listing are separate; Claude Code compatibility is retained without a Claude directory submission.

## Accounts and payment

[Plans](https://www.alphagbm.com/en/pricing) · [Account keys](https://www.alphagbm.com/api-keys) · [Courses](https://www.alphagbm.com/en/knowledge/courses)

Keep keys in your host's secure environment, never in a conversation. Prices, discounts and entitlement balances come from the account/checkout, not hardcoded Skill copy. Public samples are not a private research archive. Account dataset queries use the existing shared allowance and credits; this release does not add a checkout.

## Methods and community

Optional [Trading Skills](https://github.com/AlphaGBM/alphagbm-trading-skills) provide research methods; [Investment Masters](https://github.com/AlphaGBM/investment-masters) offers optional methodology profiles. Neither is required for data access. Questions for all three repositories go to [Discussions](https://github.com/AlphaGBM/skills/discussions); report actionable bugs through [Issues](https://github.com/AlphaGBM/skills/issues/new/choose). Never post keys or private research.

## Development

`catalog/product.json` is the v4 source of truth. Packages are generated, self-contained and contain no credentials. `catalog/catalog.json` is the generated v4 catalogue. The v3 snapshot is in `archive/v3-catalog.json`; websites pinned to the old commit do not migrate automatically.

```sh
python3 scripts/build_catalog.py
python3 scripts/build_catalog.py --check
python3 -m unittest discover -s scripts -p 'test_*.py'
```

[Contributing](CONTRIBUTING.md) · [Immutable v3 archive](archive/README.md) · [MIT license](LICENSE)

## Account data queries

Account datasets, including research reports and market sentiment, use the same account allowance as the website. Each successful query costs one unit (up to 20 research records per page); empty results cost zero. Obtain usage approval, configure `ALPHAGBM_API_KEY` securely, and use a stable `--request-id` with `--confirm-usage`. Retry an identical request with the same ID within 24 hours; never generate a new ID automatically after a network error. A four-position payoff calculation uses one approved option-chain query and computes locally. Public news, free methods and local course guidance retain their existing access rules. See [plans](https://www.alphagbm.com/pricing) and [account keys](https://www.alphagbm.com/api-keys).
