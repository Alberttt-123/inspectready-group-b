# InspectReady architecture

Browser -> Ingress (or local Python gateway) -> Profile / Dataset / Analysis.

* Profile owns `profile_db`, serves the static frontend, and exposes GET/PUT /api/profile.
* Dataset owns `dataset_db`, exposes GET/POST /api/datasets. It validates and stores immutable uploaded records.
* Analysis owns `analysis_db`, exposes GET/POST /api/analyses and GET /api/analyses/{id}.
* Analysis retrieves datasets through HTTP, using an internal token. It never connects to the Dataset database.
* GET /api/datasets/{id}/rows is protected by an internal token. The endpoint rejects requests without the internal token; the local gateway additionally blocks it.
* Each app image has service-specific default SERVICE metadata and a separate image tag, Deployment and ClusterIP Service. Shared source files do not merge deployment lifecycle.
* One MySQL StatefulSet with a persistent volume owns three logical databases and three service accounts. This is a shared failure point.
* Helm installs both database and application resources. Ingress uses an existing Traefik controller by default. ECS values enable a separate namespace-scoped Traefik controller with a ClusterIP Service; host Nginx forwards only the project's hostname to that internal Service.
* Local SQLite files and Python gateway are development facilities, not evidence of Kubernetes/Helm completion.

Single shared classroom operator; no authentication or tenant isolation is claimed. Use temporary demonstration data and profile information. Do not expose this demo as a production multi-user system.

Data flow: CSV upload -> schema validation / filtering / deduplication -> Dataset storage -> authenticated internal HTTP -> historical feature computation -> temporal ML evaluation -> Analysis storage -> dashboard / report.

Analysis is synchronous, one worker, limited to 50,000 input records / 25 MiB. Dataset reads are authenticated but not encrypted within the cluster. Ingress requires TLS configuration or an SSH tunnel before credentials or sensitive information should be entered. Do not upload confidential data.

Readiness probes check database access; liveness probes check the process only, avoiding restarts solely due to database unavailability. Pod recreation can be demonstrated on a single node, but node failure is not tolerated. MySQL, ingress, server, persistent disk and external registry remain failure points. HPA and DNS are optional manifests/steps, not completed evidence.
