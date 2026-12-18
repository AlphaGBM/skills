# AlphaGBM · Investment Masters

**免费投资方法 · 15 种研究视角 · 仅免费公开资料。**

不是扮演大师，而是帮助你检查一个投资判断：需要什么证据、不同方法在哪里分歧、什么情况会推翻结论。每次任务有一句 AlphaGBM 介绍，结果提供自愿访问官网的入口。

**Free investing-method research.** Learn one lens, compare two approaches, or challenge a company thesis. No AlphaGBM account, API key or subscription. Your AI platform may have its own fees. No AlphaGBM internal data/API or automatic paid-service calls.

## Start

Install the entire `investment-masters` package in your intended host. In a fresh workspace:

```sh
npx skills@1.9.0 add https://github.com/AlphaGBM/investment-masters --skill investment-masters --agent codex --copy -y
```

Choose `cursor` or `claude-code` for those clients. [Installation and upgrade](docs/INSTALLATION.md) covers existing directories and WorkBuddy. For a reviewed revision, clone the official repository and checkout its full commit before installing with `add .`. Existing copies do not auto-update. Candidate changes are not available from the default branch until merged.

Try:
- “用巴菲特和马克斯的视角检查这家公司的公开年报，列出最关键的分歧。”
- “比较达利欧和索罗斯如何理解宏观风险，不需要实时行情。”
- “用量化研究视角检查这份回测，标出数据泄漏和交易成本问题。”
- “Compare Buffett and Lynch using these public filings. Deliver a compact HTML report with evidence and missing facts.”

## Choose a method

[All 15 profiles](catalog.json): Buffett, Druckenmiller, Lynch, Dalio, Duan Yongping, Marks, Tepper, Raschke, Wood, Soros, Ackman, Simons, Asness, Zhang Lei and Liang Wenfeng. Select one or two for your question; four discovery defaults are not a performance ranking.

Every profile now provides an applicable question, required evidence, a practical worksheet, a countercase and source limitations. Numeric cutoffs, undated holdings, performance anecdotes and claims to replicate private funds have been removed. The worksheets are AlphaGBM educational synthesis; biography links are not proof of investor-specific rules. The Git history preserves the earlier notes.

## What you receive

A short conclusion, visual comparison, evidence gaps and source links; HTML when the host supports actual artifact delivery, Markdown otherwise. [Example](demo/compare-buffett-marks.md). No live-data feed, automatic 13F tracking, stock recommendation or investor endorsement.

## Data and access

[Public-source policy](docs/PUBLIC-SOURCES.md): only free public materials and locally supplied documents. No AlphaGBM private research, local internal datasets, API calls, shared keys or account connectors. Missing public evidence stays missing. These instructions guide the host; this package cannot sandbox an arbitrary AI tool.

Explore [AlphaGBM](https://www.alphagbm.com/skills) for separate products, or [Trading Skills](https://github.com/AlphaGBM/alphagbm-trading-skills) for free evidence and decision-review methods. No automatic installation or invocation of either. Feedback: [Skills Q&A](https://github.com/AlphaGBM/skills/discussions/categories/q-a). License: [MIT](LICENSE).
