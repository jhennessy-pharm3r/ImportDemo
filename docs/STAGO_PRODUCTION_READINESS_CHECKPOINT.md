# Production readiness — measured checkpoint, 2026-12-01

Draft [PR #5](https://github.com/jhennessy-pharm3r/ImportDemo/pull/5) is the integration branch. No merge or deployment of this branch is claimed. Reconcile against current main before release; do not blindly merge diverged PR #4.

## Executed evidence

- [Historical workflow](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46703825803): full ZIP SHA-256 and member CRC validation; separate checkpoints. January–November 2016 completed: 11 whole ZIPs, 34,011,599 source rows, 1,343 exact declared-FEI observations, 232 name-only review observations, zero rejected or duplicate source IDs. These are checkpoint counts, not released aggregate data. Do not double count January 2016 baseline.
- [Staged browser QA](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46705704476) passed; [data and staging validation](https://github.com/jhennessy-pharm3r/ImportDemo/actions/runs/46705704493) passed. Subsequent changes require fresh checks. Ten routes at 1440, 768 and 390 pixels; relationship filtering, persisted URL/back navigation, map, CSV/JSON export, Company 360, dossier and timeline pagination.
- [Source expansion manifest](../reports/regulated/source-expansion/manifest.json): DRAP 227-page original PDF hashed, 22 REF/address bounded marker checks pass, two conflicting references quarantined. DEA 253 text pages name-screen only; no exemption determination. Pool Norm K142132 original PDF validated; historical family evidence is not exact current SKU composition.
- Four catalogue editions downloaded and hashed: US 2019 144; CA 2022 141; CA 2025 132; IT 2022 139. Total 556 edition-specific reference/name machine candidates; six ambiguous name observations in US 2019. Files under reports/regulated/source-expansion/. Not 556 distinct products, verified compositions, or additions to the reviewed master.
- Zero verified specific commercial SKU shipment links. Declared FEI/code overlap, labeler, declared foreign regulatory manufacturing site, REF and composition remain separate evidence scopes.

## Remaining gates

| Gate | Measured status |
| --- | --- |
| All FDA history | External workflow still running. Complete all required months; validate aggregate publication, per-period counts and final QA. |
| Refusals | 2014–2018 and 2019–2023 official URLs again returned 404; four prior groups verified. Need authorized official data, not assumed zero. Authoritative charge mapping outstanding. |
| Facility identity | Five historical FEI candidates not confirmed in current registration; no name-only merge. |
| IFU/SDS | Public landing page retrieved; no individual product IFU/SDS verified. Use legitimate links or authorized access. |
| DEA/APHIS/wildlife | General rules and historical composition only; exact current REF, formulation, origin, species/processing and exemptions remain unverified. |
| HTS/PGA | Five dated archive downloads returned 403. API metadata identifies 2026 Rev 23 but ten-digit export validation failed. No unsupported tariff, HTS assignment or flag. |
| SKU import links | No authoritative shipment-level commercial identifier verified. |
| Catalogue expansion | 556 candidates await source-page review, conflict resolution and valid-time master integration. |
| Release | Reconcile current main, complete final data/browser validation, review/merge and deploy, verify live assets/browser. |

No paid acquisition, private portal login, FOIA submission, review bypass or unsupported regulatory conclusions. Prior verified data preserved.
