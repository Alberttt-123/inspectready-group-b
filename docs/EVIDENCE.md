## 30 November extension evidence

Four application services, Helm revision 7 and all four DB accounts are recorded in `evidence/cloud/actions-release-final.json`. Task persistence and the visible failed provider request are recorded in `evidence/actions-cloud.json`. Real DeepSeek Flash generation and explicit demo saving/retrieval are recorded in `evidence/actions-provider-success.json`; original screenshots show the earlier three-service baseline.

# Executed evidence index

| Requirement | Actual evidence | Status |
|---|---|---|
| Profile + Dataset + Analysis | cloud/deployments.json, cloud/resources.txt | All Ready |
| Three images in ACR | cloud/registry-push.log, images.txt | Pushed |
| Task 1 Docker runtime | cloud/container-running.txt, container-health.json | Passed |
| Task 2 registry to Kubernetes | cloud/registry-push.log, deployments.json, events.txt | Passed |
| Task 3 Helm MySQL + migration | cloud/helm-releases.txt, profile-migration.json, profile-migration-verified.json | Passed |
| Task 4 services + Ingress workflow | cloud/resources.txt, ingress.yaml, nginx-site.conf; http_smoke.json | Passed |
| Service database ownership | cloud/db-ownership-*.json | Own DB allowed, other DBs denied |
| Profile Pod recovery | cloud/recovery-old-pod.txt, recovery-result.json | Persisted record preserved |
| Domain access | http_smoke.json public hostname | Passed |
| Integrated ML and validation | verified_analysis.json, tests/test_project.py | Executed, weak predictive performance disclosed |
| HPA / node failover | optional manifest only | NOT executed |
| Screenshots and backup video | Six screenshot groups included in report; original captures retained privately | Screenshots collected; video pending |
| Final report / presentation | PDF draft and saved presentation | Group B / section 1001 entered; student review pending |

No claim of production authentication, TLS, multi-tenant isolation or high availability. Public hostname was blocked by the in-app browser. Subsequent native Edge captures confirm the deployed dashboard and generated report, alongside the real public HTTP tests. Do not fabricate screenshots or expand runtime evidence into untested claims.

Report body <=25 pages excluding cover/references/appendix. Actual completed contribution and AI-use disclosure remain required. Group B / section 1001 and assigned responsibilities are recorded; responsibilities are not evidence of completed work. The report contains the supplied student IDs, which are excluded from the public source copy. See CAPTURE_GUIDE_CN.md for the six-figure evidence plan and short backup recording.

Additional Docker verification: cloud/docker-capture-retry.log records a fresh standalone container and HTTP 200 after bounded startup retries. An earlier premature curl attempt failed; it is not represented as a passing health probe. The proof container was subsequently removed. Screenshots are supplied inside the report, not published as raw account-console captures.
