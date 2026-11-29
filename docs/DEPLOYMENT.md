# Deployment runbook

## Before making server changes

Run `bash scripts/verify_server.sh` manually on ECS. This script is read-only. Review free RAM, disk, existing Docker ports and existing Kubernetes resources. Do not reinstall an existing cluster, stop other applications, reset firewall rules or bind to an occupied port.

The existing ECS was upgraded from 2 vCPU / 2 GiB to 2 vCPU / 8 GiB after memory and I/O pressure. The final deployment passed on the upgraded shared host. Requests are not proof of capacity; observe actual memory and OOM events. Do not solve resource problems by removing probes or hiding failures. See ECS_DEPLOYMENT.md for the deployment history and final verified state.

## Required decisions

The guideline names ACR without explicitly specifying Azure. This deployment uses Alibaba Cloud Container Registry (also abbreviated ACR), accurately documented as that provider. Registry hosting and Kubernetes hosting are independent. A fully local Docker run without the push/pull/deployment chain does not satisfy Task 2.

Prerequisites: Docker engine for builds, kubectl, Helm 3, and a functioning Kubernetes cluster with a default dynamic StorageClass (e.g. K3s local-path). This project installed K3s v1.33.6+k3s1 with built-in Traefik and ServiceLB disabled, then used its own namespace-scoped controller behind existing Nginx. Default K3s installations can claim ports 80/443, so decide port coexistence first. Azure CLI is needed only for the optional Azure publishing route; the executed deployment uses Alibaba ACR.

## Build and publish (Bash / WSL)

```bash
export REGISTRY=YOUR_ALIBABA_REGISTRY_HOST
export IMAGE_NAMESPACE=YOUR_NAMESPACE
export TAG=0.1.0
# Log in to your registry privately first; do not record credentials.
bash scripts/build_push.sh
```

ACR must already exist. The three tags identify independent deployments. The common Dockerfile shares dependencies while APP_SERVICE sets a different default service for each image. Each process only registers its own API. Capture actual build and push output, removing credentials. For the optional Azure route, run az login and set ACR_NAME instead of REGISTRY/IMAGE_NAMESPACE.

## Cluster setup

Use a dedicated namespace; do not deploy into namespaces used by other projects.

```bash
kubectl create namespace inspectready
python scripts/create_secrets.py
kubectl apply -f secrets/inspectready.json
```

The secret file is ignored and contains real generated credentials. Keep it private; exclude from submission. Initialization creates three databases/users; do not regenerate secrets for an initialized MySQL volume. Rotation requires actual ALTER USER changes, not just a Secret update.

Create a namespace-scoped `acr-pull` image pull secret using a short-lived, pull-only registry credential or configured identity. Never paste credential values into README, evidence or chat. Set all three image paths in a local values override. Example sanitized override:

```yaml
images:
  profile: YOUR_REGISTRY_HOST/YOUR_NAMESPACE/inspectready-profile:0.1.0
  dataset: YOUR_REGISTRY_HOST/YOUR_NAMESPACE/inspectready-dataset:0.1.0
  analysis: YOUR_REGISTRY_HOST/YOUR_NAMESPACE/inspectready-analysis:0.1.0
imagePullSecret: acr-pull
ingress:
  enabled: true
  className: traefik
  host: ""
```

```bash
helm lint deploy
helm template inspectready deploy -n inspectready -f YOUR_LOCAL_VALUES.yaml > evidence/rendered-kubernetes.yaml
helm upgrade --install inspectready deploy -n inspectready -f YOUR_LOCAL_VALUES.yaml --wait --timeout 10m
kubectl -n inspectready get deployments,services,pods,pvc,ingress
kubectl -n inspectready top pods
```

Helm owns MySQL and application resources, satisfying the deployment mechanism for the database. Official MySQL container initialization scripts create service-specific logical databases and accounts. Tables are initialized by each service: `records(id VARCHAR(64) PRIMARY KEY, body LONGTEXT NOT NULL)`. Large dataset JSON is one document; suitable for this bounded classroom snapshot, not a scalable relational analytics design.

If ingress cannot share existing ports, set `ingress.enabled=false` for installation and prepare a conflict-free ingress configuration before claiming Task 4. Port-forwarding individual services is useful debugging but is not the complete cloud ingress demonstration. Ensure 25 MiB request bodies and >=180 second analysis requests are supported by the chosen controller; configure middleware/timeouts as needed.

Use a tunnel or restricted assessment access for this shared workspace. Add TLS/authentication at the existing reverse proxy if exposing it; no application login or tenant isolation is claimed. Keep MySQL and application Service ports private. Raw dataset endpoints require the internal token; Ingress may route to them but unauthenticated calls return 403. Do not disclose that token to browsers.

## Actual Profile migration (Task 3)

1. Save a profile in the local SQLite version. Capture before-state screenshot and retain `runtime/profile.db` privately.
2. Install the Helm chart and wait for MySQL readiness.
3. Port-forward MySQL privately:

```bash
kubectl -n inspectready port-forward service/inspectready-mysql 3307:3306
```

4. In a separate terminal configure `DB_ENGINE=mysql`, `DB_HOST=127.0.0.1`, `DB_PORT=3307`, `DB_NAME=profile_db`, `DB_USER=profile_user`, and `DB_PASSWORD` securely from your private Secret. Use `SOURCE_PROFILE_DB` if needed. Do not echo these settings or save live passwords in submitted files.
5. Run from root:

```bash
python -m scripts.migrate_profile
```

6. The script copies actual records and compares values read back from MySQL. Save sanitized successful output. Open the deployed Profile UI and verify the same name, organization and role. Capture after-state screenshot. The script does not delete SQLite or wipe MySQL.

## Reproduce user flow and recovery

Upload bundled CSV to deployed URL, run analysis and save report; use `python scripts/smoke_http.py https://YOUR_SERVICE_HOST` for HTTP evidence where available. Record a short backup video and keep local results before Dec 3.

For pod recovery, first identify the exact project Pod with `kubectl -n inspectready get pods`. Delete only the selected stateless Profile pod, watch its replacement and verify Profile persistence. This temporarily interrupts this project. It demonstrates pod recovery, not node failover or high availability.

Optional HPA: inspect remaining RAM, install/verify metrics-server, then `kubectl apply -f deploy/optional-hpa.yaml`. Generate bounded traffic to the *analysis* service, observe CPU/replicas and scale-down; a static HPA YAML or Profile load does not prove Analysis scaling. Do not load-test a server shared with other projects without an agreed resource budget. DNS requires a real resolvable hostname and matching Ingress host; neither HPA nor DNS has been demonstrated here.

## Cleanup (project only)

```bash
helm uninstall inspectready -n inspectready
```

MySQL PVC persists for data protection. After intentionally backing up or deciding to discard **this project's** data, inspect `kubectl -n inspectready get pvc`, then delete only the specific `data-inspectready-mysql-0` claim. Remove namespace `inspectready` only after verifying it contains no unrelated resources. Remove only this project's registry tags/resources. Do not remove K3s, restart Docker, reset host networking, or delete unrelated cloud resources. Check Azure/Alibaba billing separately; uninstalling a chart does not stop cloud charges.

## Deployed host details and cleanup addition

See ECS_DEPLOYMENT.md for the actual 8 GiB deployment. Export KUBECONFIG=/etc/rancher/k3s/k3s.yaml when using Helm on this K3s server. The optional project Traefik uses namespace-only discovery and an annotation rather than a cluster IngressClass reference.

A separate Nginx site at /etc/nginx/sites-available/inspectready and symlink /etc/nginx/sites-enabled/inspectready publishes the project. During intentional cleanup remove only that project's symlink/config, validate with nginx -t, then gracefully reload nginx. Preserve default and furniture-studio sites. Helm uninstall alone does not remove this host-level route or stop cloud billing. Do not remove PVC or retained backups until deciding to discard project data.
