# Migrate without losing existing work

The complete v3 tree remains at commit 6328bd974b801ed9d101b4bf95b40dfc9f663c86. No history rewrite. Current discovery contains only v4 packages; archive/ contains metadata, not installable SKILL.md files.

Inventory current installs and customizations, install one reviewed v4 package in a separate project, verify a real task, then explicitly disable only the replaced v3 package in the host. Do not overwrite globals, remove unrelated skills, or silently substitute a new chargeable task. Existing website catalogue pins remain on v3 until a separate integration update. The v3 catalogue is retained in archive/v3-catalog.json. The v4 schema is new; consumers must explicitly migrate instead of fetching floating main as a compatible v3 update.

| Old ID | Disposition |
|---|---|
| alphagbm-stock-research | alphagbm-stock-research (rewritten; same ID, review new scope) |
| alphagbm-options-research | alphagbm-option-strategies (new combination contract pending; not an API replacement) |
| alphagbm-news-impact | alphagbm-data-news (published data; not equivalent to every legacy interpretation) |
| alphagbm-report-breakdown | alphagbm-data-reports (published preview) |
| alphagbm-investment-review | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-causal-research | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-stock-analysis | alphagbm-stock-research |
| alphagbm-dividend-strategy | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-market-sentiment | alphagbm-data-sentiment |
| alphagbm-research-reader | alphagbm-data-reports (private access not implied) |
| alphagbm-momentum-following | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-etf-strategy | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-grid-plan | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-dca-plan | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-smart-money | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-options-score | Retain v3 for supported single-leg scoring until exact-option contract is released |
| alphagbm-iv-rank | Retain v3 snapshot reader; v4 dataset contract pending |
| alphagbm-vol-surface | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-vol-smile | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-greeks | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-options-strategy | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-pnl-simulator | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-earnings-crush | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-unusual-activity | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-hedge-advisor | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-bps-backtest | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-chokepoint | Archived at v3; no automatic replacement. Method material remains recoverable, not a new live product. |
| alphagbm-polymarket | alphagbm-data-predictions / alphagbm-prediction-research (pending structured quotes) |
