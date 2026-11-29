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
URL and deepseek-flash model, selected from the authenticated model list.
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
- Helm revision 7 deployed four application services; DB bootstrap completed.
  Original three services use tag 0.2.0 and Actions uses 0.2.3.
- Cloud task creation returned 201, retrieval succeeded and another report's
  filtered list was empty. The record is explicitly labelled a technical deployment check, not a real operational assignment.
- actions_user connects to actions_db and receives 1044 on the three old DBs.
- The initial chat credential returned HTTP 401. The authorized private Word
  credential passed the official model-list request; deepseek-chat was absent.
  Available IDs were deepseek-flash and deepseek-v4-pro. deepseek-flash was selected.
- Cloud generation returned HTTP 200, did not save a task, and a separate
  explicit demo submission returned HTTP 201 and was retrieved by report ID.
  See evidence/actions-provider-success.json. No real manager approval or
  completed visit is claimed by this technical demo.

Historical screenshots from 29 November show the three-service baseline.
They are not evidence of the fourth service or successful external AI calls.
The original model's weak AUC and retrospective limitations remain unchanged.

## Integration failures and fixes

1. Copying a local .venv, SQLite files or temporary shell variables would not
   provide Kubernetes services, database ownership or cloud credentials. Only
   reviewed source files were integrated; a fourth Deployment/Service/image,
   routing rule, DB user and logical database were added. Existing MySQL PVC
   and three account passwords were retained.
2. The initial opaque key returned 401 at the official endpoint. It was never
   sent to guessed providers. A subsequently authorized private document
   supplied a valid DeepSeek key, configured only through the Actions Secret.
3. The local implementation defaulted to deepseek-chat. The authenticated
   /models response did not offer that ID. The configured model and fresh-install
   default were changed to deepseek-flash.
4. Current model documentation states thinking is enabled by default. Short
   JSON drafts now explicitly disable thinking, retain JSON-object output,
   1,200 output tokens, strict response validation and a 20-second read timeout.
5. A real completed response contained a 959-character description, exceeding
   the 800-character limit. It was rejected rather than silently truncated.
   The prompt now targets much shorter fields while retaining the hard limits.
   Fresh local and cloud requests passed validation.
6. A PowerShell-to-bash pipeline appended a carriage return to a final timeout
   argument. Helm had already completed; a separate clean rollout-status
   command verified readiness. Later deployments used a single remote command.
7. Git HTTPS push failed due to connection resets/timeouts. The reviewed Git
   objects were published through the GitHub API with tree-SHA verification
   and a non-forced branch update, then anonymously verified. No credential
   entered command output or published source.

Provider references (checked 30 November 2026):
- https://api-docs.deepseek.com/guides/thinking_mode/
- https://api-docs.deepseek.com/guides/json_mode/

## Demonstration

Open a saved report, scroll to Corrective Actions, and select Generate
suggestions. Review the draft, select Use suggestion, edit the fields and
enter a demonstration assignee/date. Create task saves it; refresh retrieves
it under the same report. Use clearly marked demo records during assessment.
Generation and selecting a draft alone do not create a task. Do not claim a
real inspection, human managerial approval or proven business impact.
