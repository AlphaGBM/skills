# v4 reconstruction verification — 2026-12-18

## Verified

- 25 generated, self-contained packages; installer discovery found exactly25 and no archived v3 Skill.
- skill-creator frontmatter validator:25 passed using isolated PyYAML environment (system Python lacks PyYAML).
- 93 offline tests passed on Python3.9.6: retained HTTP/auth/usage, stock, option, news/report and review regression tests plus product pending-capability rejection, public-only reads, pagination, HTML escaping, output preflight and preservation, language, archive discovery and isolated execution.
- Public terminal reads without credentials succeeded for news, public reports, macro, compute, sentiment, Hynix and stock opportunities. Returned records retain their actual dates, empty/partial flags and source limitations. Success is not a general freshness or coverage guarantee.
- skills@1.9.0 installed the selected news package in three isolated projects for Codex, Claude Code and Cursor. This verifies installation, not model execution within those native clients. WorkBuddy v4 native discovery/execution is not verified.
- Chrome inspected Chinese mobile news and English dark guide. News preview now uses short cards and clickable sources; full evidence collapses. Mobile width390 has no horizontal page overflow. HTML uses no external scripts or image services.
- Independent five-scenario forward review caught a Python3.9 direct-execution issue, JSON loss on rendering failure, ignored pagination, verbose raw tables and mixed-language guide. Those findings led to targeted fixes and regression tests. The direct CLI now runs without a runpy workaround. Final independent retest confirmed those fixes and identified three additional issues: article collection mismatch, undisclosed five-row preview truncation, and an overclaiming pending-option discovery description. All three were corrected, with collection and truncation regressions added.

## Not verified / not implemented by this repository

No live paid analysis, new billing backend, private research purchase, task-linked checkout or subscription changes. No new data rights, private PDF export, full social feed, licensed Nasdaq history redistribution, exact-option analysis, full multi-leg service or structured Polymarket quote/history API. Fourteen packages explicitly stop before network calls because their external capability is not released. Two courses provide navigation only; existing website permissions apply.

Seven public-read tasks, one existing account stock workflow, one local guide, two course navigators, fourteen pending entries =25. These counts are capability states, not25 live APIs. Stock's current structured workflow does not guarantee independent homepage/sentiment fields; do not claim website feature parity until the backend projection is updated.

## Archive and tests

Complete v3 source and all28 old packages/tests/demos remain in Git at6328bd974b801ed9d101b4bf95b40dfc9f663c86. Demo/old generated-layout tests are archived with their implementation. Retained transport and workflow behavior tests are still exercised; packaging assertions now target v4. No history rewrite, changes to installed user copies or automatic website catalogue migration.

## Release preparation

The README pins package revision 72d61dd6f08f8f1c71109261b2f740085979093d and protects an existing install. Public-fork installs at this revision succeeded for Codex, Claude Code and Cursor. WorkBuddy complete-package installation and the installed news runner succeeded in an isolated directory; native host activation remains unverified. Website staging uses this same package revision.
