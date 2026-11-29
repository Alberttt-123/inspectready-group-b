# InspectReady

## Corrective Actions update on 30 November 2026

Four application services are now deployed. See [Actions deployment and verification](docs/ACTIONS_EXTENSION.md). Twelve tests pass. Human-reviewed task persistence works in the cloud; the supplied provider credential returned 401 at the official DeepSeek endpoint, so successful live AI generation is pending provider configuration. Historical status and screenshots below describe the original baseline.


BA3073 cloud Business Analytics Platform: retrospective restaurant inspection preparation and corrective-action insights.

Public source submission: https://github.com/Alberttt-123/inspectready-group-b .

## Verified status

Live classroom demo: http://inspectready.47.111.227.58.sslip.io/

- Three Alibaba ACR images deployed as separate application Deployments and Services on K3s.
- Helm revision 3 is deployed. MySQL/PVC and all application/Ingress Pods are Ready.
- Actual SQLite-to-MySQL Profile migration verified one record. Each service can access only its own database.
- Public HTTP test passed frontend, Profile update, official CSV upload, ML analysis, saved report and raw-row access protection.
- Profile Pod replacement preserved its saved data. Domain resolution/access works. HPA and node failover were not tested.
- Seven automated tests pass. Official CSV refetch matches bundled SHA-256 exactly.
- The shared ECS was upgraded to nominal 8 GiB after resource pressure on 2 GiB. Existing IP-based website and AI assistant container were checked after reboot and remain responsive/healthy.
- This is a shared operator teaching demo over HTTP. The in-app browser blocked the public hostname; public HTTP behavior was verified independently. Genuine Edge/console captures were subsequently collected and included in the report. The backup video remains to be recorded.

## Quick start (Windows or Linux)

Python 3.11 is the container target. Existing local Python 3.12 also passed tests with installed dependencies.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/run_local.py
```

On Linux activate `.venv/bin/activate`. Open http://127.0.0.1:8080. Local ports 8001, 8002, 8003 and 8080 must be free. The gateway and apps bind only to localhost. Stop the launcher with Ctrl+C.

1. Save an operator profile.
2. Upload `data/chicago_restaurants_2023_2025.csv`.
3. Choose a 10%, 20% or 30% retrospective review budget; run analysis.
4. Inspect KPIs, monthly bars, violation-code counts and ranked historical inspection events.
5. Read the analytical report; download JSON or print from browser.
6. Refresh to confirm saved analysis and profile persist.

Local data is saved under ignored `runtime/`. This is a shared classroom operator workspace, not a multi-tenant authenticated product. Upload public case-study data only.

## Reproduce and test

From the project root:

```powershell
python scripts/reproduce.py
python -m unittest discover -s tests -v
node --check web/app.js
# In another terminal, while local services run:
python scripts/smoke_http.py
```

`evidence/verified_analysis.json` contains actual reproduced analytical results. `scripts/smoke_http.py` writes evidence only after all its real HTTP checks pass. Tests use synthetic modifications only to verify leakage resistance; those modified records are not used as case-study observations.

## Scientific boundary

Question: can a simple model help prioritize *historical inspection events* for internal preparation at a fixed review budget? This is not a unique-store scheduling optimizer or prospective food-safety detector.

Scope: Chicago Restaurant / Canvass records dated 2023–2025 with Pass, Pass w/ Conditions or Fail outcomes. Training: 2023; threshold validation: 2024; test: 2025. Predictors: recorded risk, ZIP, month, count and failure rate from strictly earlier inspection dates. The classifier is logistic regression. Current violations and current outcomes never enter predictors. Metadata is assumed available before inspection; the portal lacks field-level historical publication times, so this assumption is unverified.

The historical test is sequential: earlier 2025 outcomes can inform later 2025 events; same-date outcomes cannot. It is not a frozen January forecast for the whole year. Threshold candidates maximize validation F1; test metrics are never used to select the threshold. Risk comparator ties use date and inspection ID; this arbitrary tie break affects capture comparisons.

Actual results at 20% review budget: test n=5,961; ROC AUC 0.522; model failure capture 21.01%; official risk-category comparator 18.70%; random expected capture 20.01%. This is weak discrimination and no evidence of causal operational benefit. Do not advertise high prediction accuracy. Confidence intervals and calibration remain future work.

## Structure and further instructions

- `app/`: APIs, analytics, persistence.
- `web/`: buildless frontend; no CDN or paid API dependency.
- `deploy/`: Helm chart for three Deployments/Services, MySQL StatefulSet/PVC and Ingress.
- `scripts/`: local run, data reproduction, migration, ACR publishing, server inspection.
- `docs/DEPLOYMENT.md`: cloud runbook and cleanup.
- `docs/EVIDENCE.md`: guideline task mapping and remaining evidence.
- `docs/PRESENTATION.md`: demonstration and Q&A preparation.
- `docs/architecture.md`: API boundaries and ownership.
- `data/provenance.json`: retrieval query, checksum and snapshot metadata.

## Attribution and AI disclosure

Data: City of Chicago, *Food Inspections*, dataset 4ijn-s7e5, https://data.cityofchicago.org/d/4ijn-s7e5 (snapshot metadata records retrieval 2026-11-29). Reference dataset terms: https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html . Inspect the publisher's current terms before redistribution; this repository does not invent an open-data license.

Flask, pandas, NumPy, scikit-learn, requests, mysqlclient and Gunicorn are pinned in `requirements.txt`. Consult their documentation and licenses for adapted use. Kubernetes https://kubernetes.io/docs/ ; Helm https://helm.sh/docs/ ; Alibaba ACR https://www.alibabacloud.com/help/en/acr/ . Add APA-formatted references to the actual submission.

Codex assisted source code, configuration, tests, technical documentation and numerical reproduction. No generative AI API is part of the platform. The automated report uses templates populated by executed results. Students must review the outputs, write their own business interpretation and critical evaluation, disclose AI assistance and completed contributions, and ensure that their AI use matches the course policy. Section 7 explicitly permits report and slide generation by the take-home AI Learning Assistant; actual Codex assistance is disclosed here. This README is engineering documentation, not a final submission report.

## Assessment evidence and submission

Group B, section 1001. This repository contains the application source, frozen
public-data snapshot, deployment/migration scripts, tests and executed evidence.
Report, slides, personal student identifiers, private credentials, runtime
databases and backup video are excluded from this public repository.

- See [evidence index](docs/EVIDENCE.md) for the task-to-evidence mapping.
- See [capture guide](docs/CAPTURE_GUIDE_CN.md) for the six-figure report plan.
- See [responsibility allocation](docs/TEAM_ALLOCATION.md); assigned work is not
  a verified claim of completed individual contributions.
- Numerical values vary by less than 0.00002 between local and cloud execution
  for ROC AUC/AP; reported rounded results and budget counts agree.

Evidence records a real deployment on 29 November 2026, rather than a guarantee
that the temporary classroom host will remain available. The optional HPA
manifest is an unexecuted example. Do not claim production high availability.
