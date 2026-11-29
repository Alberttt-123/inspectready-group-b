# Demonstration and Q&A rehearsal

This is a technical preparation outline, not final slides or student-authored business interpretation.

## 15–20 minute route

1. 2 minutes: user, limited preparation resources, inspection-event scope, why generic sales analytics was not selected.
2. 2 minutes: official dataset, dates, exclusions, actual usable counts and retrospective nature.
3. 3 minutes: architecture, independent APIs/images/deployments, data ownership, ingress and MySQL sharing tradeoff.
4. 5 minutes: save Profile -> upload CSV -> show quality -> choose review budget -> analysis -> dashboard -> report. Show real cloud URL if deployed; explicitly label local fallback.
5. 3 minutes: chronological split, strictly prior-date history, baseline and actual weak results. Explain a missed-failure case.
6. 2 minutes: actual completed technical tasks, recovery evidence if executed, shared-node/database failure points and cost/cleanup.
7. 1 minute: feasible improvements and what was not validated.

Record this workflow by Dec 2. Keep local CSV, analytical JSON and a short screen recording. Avoid a live load test on the shared ECS during presentation.

## Questions everyone should understand

- Why three services? Responsibilities and data ownership differ; independent deployment is demonstrated, despite shared source and one physical DB host.
- Why Kubernetes? The guideline requires Deployment/Service and container lifecycle management; Docker alone cannot demonstrate them.
- Why no large language model? A working ML algorithm satisfies the integration requirement; results are reproducible without a paid API.
- Is this food-safety certification? No. Target is historical administrative inspection outcome for operational preparation.
- Why weak AUC? Limited predictors, selection bias, incomplete history and distribution changes; the model is not assumed useful because it runs.
- Why not feed violations into the classifier? Current violations are available after inspection and would leak the outcome.
- Is this a January 2025 forecast? No. It is sequential retrospective scoring with earlier-date history; reporting delays are not modeled.
- Does 21% capture prove savings? No. It is an offline comparison at a fixed number of inspected events, with no causal business benefit measured.
- Can one server be highly available? No. Pod recreation cannot survive failure of the only node or database volume.
- What does HPA prove? Only observed replica changes under measured load; it does not remove shared database or ingress failure points.
