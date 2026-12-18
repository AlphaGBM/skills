# AlphaGBM Skills

**Bring AlphaGBM datasets, stock and options research, and courses into your AI workspace.**

[中文](docs/README.zh.md) · [Install one task](docs/INSTALLATION.md) · [Capabilities](docs/CATALOG.md) · [Access and pricing](docs/ACCESS.md) · [Upgrade from v3](docs/MIGRATION.md)

## Choose what you need

| Need | Start here |
|---|---|
| Learn how to use AlphaGBM | `alphagbm-guide` |
| Get data | One dataset per Skill: news, research, macro, sentiment, compute, and other scoped datasets |
| Research one stock | `alphagbm-stock-research` |
| Analyze an exact option | `alphagbm-option-analysis` — external contract pending |
| Find opportunities | `alphagbm-opportunities` — published eligible stocks |
| Compare option strategies | `alphagbm-option-strategies` — external combination service pending |
| Understand prediction markets | `alphagbm-prediction-research` — structured quote access pending |
| Learn | `alphagbm-stocks-course`, `alphagbm-options-course` — course navigation |

**v4 is a reconstruction preview, not 25 live APIs.** Each package states its exact supported scope. Public data reads work without a key; account analysis requires existing account access and approved allowance. Several datasets remain unavailable because their external APIs or account integrations are not released. Installing a package does not make those services available or create a subscription. See the capability table before choosing a task.

## First useful result

Install the news package into your chosen client, then ask: “Use AlphaGBM to show a few published news items, with dates and sources. Give me a concise HTML preview.”

```sh
git clone https://github.com/AlphaGBM/skills.git alphagbm-skills-v4
cd alphagbm-skills-v4
git checkout --detach 0ef9df469ce06321d4409a58f3e8bf97c980d0ac
test ! -e .agents/skills/alphagbm-data-news && test ! -L .agents/skills/alphagbm-data-news && npx skills@1.9.0 add . --skill alphagbm-data-news --agent codex --copy -y
python3 .agents/skills/alphagbm-data-news/scripts/run.py run alphagbm-data-news --lang en --limit 3 --html news.html
```

This command installs the verified v4 package revision from the official repository after this release PR is merged. Before merge, reviewers use the contributor checkout linked in PR #39. The existing-directory guard stops instead of overwriting an installed package; upgrade instructions preserve customizations. For Claude Code/Cursor and WorkBuddy see the host-specific installation guide. Do not install all packages by default. The Python runner needs Python 3.9+ and no additional package dependencies.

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

Research reports and market sentiment use the same account allowance as the website. Each successful query costs one unit (up to 20 research records per page); empty results cost zero. Obtain usage approval, configure `ALPHAGBM_API_KEY` securely, and use a stable `--request-id` with `--confirm-usage`. Retry an identical request with the same ID within 24 hours; never generate a new ID automatically after a network error. Public news, free methods and course navigation keep their existing access rules. See [plans](https://www.alphagbm.com/pricing) and [account keys](https://www.alphagbm.com/api-keys).
