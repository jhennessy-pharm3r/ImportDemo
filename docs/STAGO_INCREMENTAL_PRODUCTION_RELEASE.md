# Incremental production release — 2026-12-01

User authorized pushing the validated app updates while remaining evidence gates continue. Source snapshot: fa58ccf2275c13669352fb191e85b8dca7105303. This is a selective publication, not a merge of unfinished PR #5; existing main history and live QA report are preserved. The historical ingestion branch remains independent.

- 45/130 reconciled FDA periods, 44 original whole ZIP hashes, 165,031,087 scanned source rows, 5,263 exact declared manufacturer FEI observations, 874 name review observations.
- 564 dated catalogue observations, 22 dated regulatory product-site decisions, direct regulatory references, 21 name-review FEIs, four additional dated material families, four FDA charge IDs mapped, 125 current USITC reference rows, ten original dated tariff chapter PDFs. No inference of specific commercial import, current ingredient formulation, actual duty or permit.
- 131 explicit allowlisted public assets; no raw checkpoint archive or development reports in Pages artifact. Public application stage and live SHA verification use release-specific files.
- Remaining gates stay in draft PR #5: complete full historical scan and aggregate, historical refusal gap, product-specific IFU/SDS (public navigation failed), dated catalogue ambiguity, historical rate model and verified shipment/product/permit identities. Partial coverage is not zero or complete history.

The release status must be determined from the deployment run and live asset SHA report; a Git commit by itself is not a verified deployment.
