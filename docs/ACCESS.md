# Access and billing

The v4 capability register is `catalog/product.json`. Public reads currently expose published news, macro event records, compute contracts, the SK hynix topic and dated stock and option opportunities. These are bounded public scopes, not full licensed archives.

Stock research uses the existing account stock workflow, approval flag and server preflight. Existing shared subscription/allowance rules apply. No production account has been charged during release verification.

Account datasets use the authenticated `/api/v1/datasets/query` service. One successful bounded query uses one shared account unit; empty results cost zero. Research searches return at most 20 records. Each page or report-detail query is a separate request; retries must reuse the same request ID. Use `access alphagbm-data-reports` or `access alphagbm-data-sentiment` to inspect remaining allowance before approving a query. Supply-chain searches inherit the existing customer snapshot audience policy; account credits do not bypass that policy. Bulk exports are not implemented. Data services and structured results are presented as AlphaGBM products; retain record dates, definitions and factual provenance. Existing dedicated research keys have source/expiry/rate controls; those controls alone are not proof of payment. This runner does not accept internal research keys to bypass account metering.

Social discussion stops with CAPABILITY_NOT_RELEASED before any HTTP request. NDX uses the deployed ndx-supplement API: authenticated status is free; data operations require approval and account allowance. Missing snapshot configuration is reported explicitly. Exact-option analysis preflights server support and never substitutes another contract. Four option positions use one approved chain query, then compute expiry economics locally; missing quotes preserve the receipt instead of automatically charging again. Course packages include 35 real chapter outlines and public Chinese text only; protected lessons remain on the website. Their local learning guide costs no account units.

For pricing use https://www.alphagbm.com/zh/pricing or /en/pricing. No price, discount, balance, direct Stripe session or automatic payment confirmation is fabricated. A future task-linked checkout requires backend support; a pricing-page link does not implement it. Do not sell a pending capability.

Current verification records belong in VERIFICATION.md. A successful terminal public read does not establish native host activation, paid success, universal freshness or complete account integration.
