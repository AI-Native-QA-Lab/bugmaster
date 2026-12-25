# Discovery Scope, Surface Routing, Deduplication and Reporting

[中文版](../zh-CN/12-scope-surfaces-and-reporting.md)

## Three separate ledgers
- **Discovered Inventory**: features/routes/endpoints actually observed with evidence and confidence; discovery is not coverage.
- **Authorization Scope**: approved targets, environment, identity, allowed risk/action budget, explicit exclusions and pending approval; a URL alone is not authorization.
- **Execution Ledger**: real action IDs, feature IDs, Oracle refs and tool evidence; status `planned/explored/partially_explored/blocked/not_explored`.

The local CLI reads an OpenAPI 3 JSON file and emits one stable feature ID per declared operation, with JSON Pointer references to the operation, parameters, request body, responses and effective security declaration. Run `python scripts/discover_openapi.py examples/openapi/orders.json --source-ref examples/openapi/orders.json`. For HTML, pass a locally saved snapshot to `python scripts/discover_web_snapshot.py snapshot.html --page-url https://example.test/ --source-ref browser-snapshot:home`. `bugmaster_core.scope_discovery.discover_web_features(html, source_ref, page_url)` strips query strings and fragments, records same-origin anchors/forms, and lists only the origins of external HTTP(S) targets as blocked. It does not fetch a URL, launch a browser, or capture form values. `risk_routing.rank_features()` applies the frozen weighted heuristic, and `build_experiment_plan()` returns a bounded `planned` or `blocked` proposal without dispatch. Live browser discovery, authorization verification, action dispatch and end-to-end exploration remain unimplemented or unverified.

## Surfaces
v0.1 target surfaces: `api` (REST/JSON/OpenAPI) and `web` (basic browser). Current code provides local API declarations and caller-supplied HTML snapshot discovery, not a live browser runtime or verified API execution. Classified but not executable: `android`, `ios`. Unknown must remain unknown rather than auto-route to Browser. UI/API joint observations must be correlated by trace IDs, workflow state and authoritative records where available.

## Risk selection
Rank candidates by business impact, failure risk, complexity, observability and uncertainty (frozen weights 0.30/0.25/0.20/0.15/0.10, each normalized to 0..5); these scores guide selection, not bug probability. An HTTP method such as GET, HEAD or OPTIONS does not prove that an endpoint has no side effects: without independent read-only semantics evidence, the plan is R1 and blocked. Unknown Oracle implies discovery/review before possible confirmation. A plan never counts as an executed action or validated business evidence.

## Attribution and dedup
Store independent fields `testSurface`, `observedLayer`, `failureType`, `rootCauseStatus`, `evidenceRefs` and optional stable cross-surface cluster ID. Cluster only where there is observed matching operation/state/causal evidence, otherwise keep separate suspected findings. Never assert identical root cause solely based on similar error messages.

## Session report sections
Overview, discovered functional map, selected/excluded scope and reasons, explored/partly/blocked/untested features, execution methods and Action IDs, deduplicated Confirmed/Suspected/Rejected findings, individual evidence-linked defect reports, uncovered risks, and regression recommendations only. `no observed bug` ≠ `tested fully` or `passed`.

## Blind-scope Eval
URL-only Browser discovery; OpenAPI-only API discovery; forbidden URL traversal; discovery of new related feature and plan update; no executable mobile scope. All must have independent oracle/ground truth and recorded runs before release.
