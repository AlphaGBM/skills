# AlphaGBM plugins

| Plugin | Includes | Access | License |
| --- | --- | --- | --- |
| [Published News](alphagbm-published-news/README.md) | Published editorial news | Public read; no AlphaGBM key | MIT |
| [Research & Review](alphagbm-research-review/README.md) | Event research and decision review | Free methods; public materials and volunteered notes only | Apache-2.0 |
| [Investing Methods](alphagbm-investing-methods/README.md) | Fifteen investing-method lenses | Free methods; no live feed | MIT |

Choose the plugin matching your task; installing all three is optional. Each guide includes its source revision and GitHub installation route. The method plugins do not access AlphaGBM internal data, APIs or paid services. The news plugin uses the documented public editorial feed.

Cursor uses `.cursor-plugin/marketplace.json`; Claude Code compatibility uses `.claude-plugin/marketplace.json`. Both list the same three plugin directories. Compatibility does not publish to an official directory or use a publisher account. A Claude directory listing is not being pursued.

These are versioned distribution copies of the source packages linked in each plugin README. When updating them, retain their license, copy the complete reviewed package, increment the affected plugin version, and validate both manifests and the installed task. Do not run `scripts/build_catalog.py` expecting it to update these copies; that generator maintains the product catalogue under `skills/`.
