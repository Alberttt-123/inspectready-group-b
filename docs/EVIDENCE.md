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
| Screenshots and backup video | Need actual capture in normal browser/terminal | Pending |
| Final report / presentation | PDF draft and saved presentation | Group B / section 1001 entered; student review pending |

No claim of production authentication, TLS, multi-tenant isolation or high availability. Public hostname was blocked by the in-app browser, so browser QA is limited to earlier local testing plus real public HTTP tests. Do not fabricate screenshots or expand runtime evidence into untested claims.

Report body <=25 pages excluding cover/references/appendix. Actual completed contribution and AI-use disclosure remain required. Group B / section 1001 and assigned responsibilities are recorded; responsibilities are not evidence of completed work. The report contains the supplied student IDs, which are excluded from the public source copy. See CAPTURE_GUIDE_CN.md for the six-figure evidence plan and short backup recording.
