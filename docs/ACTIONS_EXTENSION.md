# Corrective Actions extension

The teammate-supplied local extension adds a fourth application service. The
integration preserves the existing Profile, Dataset and Analysis databases.
Actions reads reports through HTTP and stores reviewed tasks in actions_db.

Flow: selected report → generate LLM draft → use draft → human enters assignee
and due date → explicitly create task → retrieve tasks filtered by analysis_id.
Generation and form filling do not save tasks. The current implementation is
bounded LLM-assisted drafting, not autonomous inspection or tool execution.

Only budget_percent, model_fail_capture, risk_baseline_fail_capture and roc_auc
plus fixed context/instructions leave the server. Raw CSV, store records and
task assignee/date do not enter the provider request. Responses must be complete
JSON with 1–3 suggestions and validated fields/lengths. Failures are shown,
never replaced with fabricated successful outputs.

## Deployment

Keep the original inspectready-secrets unchanged. For a fresh install run
`python scripts/create_actions_secret.py` and apply secrets/actions.json in the
inspectready namespace. The added normal Kubernetes Job waits for MySQL and
creates only actions_db/actions_user. It runs concurrently with app startup,
so it is not a post-install hook that could deadlock Helm --wait.

Privately configure deepseek-api-key and, if needed, base-url/model in the
inspectready-actions-secrets Secret. Defaults are the official DeepSeek base
URL and deepseek-chat model, inherited from the supplied implementation.
Use only the endpoint authorized by the credential owner; do not guess a
third-party endpoint and transmit credentials there. Base URL must use HTTPS.
Restart the Actions Deployment after changing secret-backed environment values.
Provider attempts are limited to 40 per UTC day by default, including failures.
The counter is persisted in actions_db across Pod replacement and excluded
from task listings. AI_DAILY_REQUEST_LIMIT changes this limit. The counter
assumes the current single-worker, single-replica deployment; multiple replicas
need an atomic shared quota implementation.

All four app images use versioned ACR repositories. Set the Actions image tag
and registry in values-ecs.yaml before Helm upgrade. Existing MySQL PVCs and
the three original account passwords are preserved.

## Executed validation on 30 November 2026

- Twelve unit tests passed, including task persistence, report filtering,
  invalid-date rejection, aggregate-only payload and provider JSON validation.
- Helm revision 5 deployed four application services; DB bootstrap completed.
  Original three services use tag 0.2.0 and Actions uses 0.2.1.
- Cloud task creation returned 201, retrieval succeeded and another report's
  filtered list was empty. The record is explicitly labelled a human-entered
  deployment check, not AI-generated evidence.
- actions_user connects to actions_db and receives 1044 on the three old DBs.
- The supplied credential returned HTTP 401 at the official DeepSeek endpoint.
  Provider endpoint/model clarification is pending; no successful cloud
  suggestion generation is claimed.

Historical screenshots from 29 November show the three-service baseline.
They are not evidence of the fourth service or successful external AI calls.
The original model's weak AUC and retrospective limitations remain unchanged.
