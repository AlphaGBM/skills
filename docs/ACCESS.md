# Access and billing

The v4 capability register is `catalog/product.json`. Public reads currently expose published news, macro event records, compute contracts, the SK hynix topic and eligible stock opportunities. These are bounded public scopes, not full licensed archives.

Stock research uses the existing account stock workflow, approval flag and server preflight. Existing shared subscription/allowance rules apply. No production account has been charged during release verification.

Research reports and market sentiment use the authenticated `/api/v1/datasets/query` service. One successful bounded query uses one shared account unit; empty results cost zero. Research searches return at most 20 records. Each page or report-detail query is a separate request; retries must reuse the same request ID. Use `access alphagbm-data-reports` or `access alphagbm-data-sentiment` to inspect remaining allowance before approving a query. Supply-chain exports and other pending account datasets remain unavailable. Data services and structured results are presented as AlphaGBM products; retain record dates, definitions and factual provenance. Existing dedicated research keys have source/expiry/rate controls; those controls alone are not proof of payment. This runner does not accept internal research keys to bypass account metering.

Unavailable datasets and exact-option/multi-leg services stop with CAPABILITY_NOT_RELEASED before any HTTP request. Course packages navigate the existing public/sign-in/member chapter access; they do not extract locked source files.

For pricing use https://www.alphagbm.com/zh/pricing or /en/pricing. No price, discount, balance, direct Stripe session or automatic payment confirmation is fabricated. A future task-linked checkout requires backend support; a pricing-page link does not implement it. Do not sell a pending capability.

Current verification records belong in VERIFICATION.md. A successful terminal public read does not establish native host activation, paid success, universal freshness or complete account integration.
