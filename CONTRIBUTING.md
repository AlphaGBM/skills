# Contributing

Create a feature branch from main and submit a focused PR. This is the v4 reconstruction preview; see archive/README.md for the v3 baseline.

Edit catalog/product.json, runtime/product.py and docs/EXPERIENCE.md, then run scripts/build_catalog.py. Do not hand-edit generated packages. Each new callable capability needs its actual endpoint, access/usage contract, response validation and failure behavior; a directory entry alone is not an API release. Do not claim undisclosed rights or price savings.

Run `python3 -m unittest discover -s scripts -p 'test_*.py'` and `python3 scripts/build_catalog.py --check`. Keep the retained transport/workflow regression tests. Validate self-contained installation and one real task within authorized access. Describe terminal, native-host and paid verification separately. No secrets, private datasets or customer inputs in examples/tests. Do not run paid requests to reproduce a bug without authorization.

Use https://github.com/AlphaGBM/skills/discussions for shared questions and https://github.com/AlphaGBM/skills/issues/new/choose for bugs, including optional sibling repositories. Contributions do not require starring the project. Existing .github issue templates and moderation guidelines remain applicable.
