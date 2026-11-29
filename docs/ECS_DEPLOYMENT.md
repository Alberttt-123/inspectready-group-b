# ECS deployment decisions

Server: 47.111.227.58, Ubuntu 22.04, 2 vCPU / 2 GiB nominal (about 1.7 GiB visible), existing Nginx and other applications.

Project files are isolated in /opt/inspectready; Kubernetes namespace is inspectready. Existing port 80 Nginx is retained. K3s v1.33.6+k3s1 installed using the official Rancher CN installer with hash verification. Built-in Traefik, ServiceLB and metrics-server are disabled. A project-specific systemd drop-in initially bounded the K3s service at 700 MiB / 120% CPU; after observed pressure the soft memory limit was removed and hard limit adjusted to 900 MiB. This is a capacity safeguard, not evidence of production sizing.

The user explicitly approved the Kubernetes API private-address listener 172.22.133.230:6443 and restarting the new K3s service. The private listener is necessary for the Kubernetes Service endpoint to be reachable by pods. It does not bind the public IP, and authentication still applies. No kubeconfig/token is included in source or evidence.

Docker Hub could not be reached. Official Python/MySQL/Traefik images were downloaded from Docker's verified account at public.ecr.aws/docker/library/. Matching K3s core images were downloaded from the official Rancher regional mirror, checksum-verified and imported. Debian and PyPI regional mirrors improve build speed; exact tested Python dependency versions are pinned. Runtime installation uses only the locally built wheels.

The user approved using the existing Alibaba ACR login for new inspectready-profile/dataset/analysis repositories under albert-ba3073, and configuring a pull secret in namespace inspectready. The existing ai_learning_assistant repository is not changed. Credentials are never printed or included in ZIP. The guideline says ACR without explicitly naming Azure; this deployment uses Alibaba Cloud ACR, documented by its actual provider.

The ECS chart optionally installs its own Traefik Ingress controller, exposed only through a ClusterIP. The intended external hostname is inspectready.47.111.227.58.sslip.io, verified to resolve to the ECS. Host Nginx routing is installed only after internal application checks pass. Actual final deployment state is recorded in evidence; this document describes decisions, not a substitute for successful runtime evidence.

No HA is claimed: one node, one persistent disk, one MySQL instance and one public ingress remain failure points. HPA and node failover are not part of the basic deployment on this memory-limited host. Do not uninstall K3s or alter existing Nginx sites as project cleanup; use the dedicated Helm release and project site only.

## Observed deployment limitation

On this shared 2 GiB host, concurrent builds/cluster startup caused severe I/O and memory stalls. Stopping the new K3s service restored responsiveness and allowed all three ACR pushes to complete. A second cluster-only startup again showed severe I/O stalls during application image preparation. New deployment load is being stopped; a separate >=4 GiB host or an explicitly planned upgrade is recommended before further attempts. Do not interpret resource creation as successful application deployment.

Confirmed behavior: standalone Profile Docker API passed; an actual saved SQLite record was retained privately for migration; all three images were pushed to Alibaba ACR; MySQL Pod reached Ready and the PVC was Bound. Not yet verified: full three-service readiness, actual SQLite-to-MySQL migration, cloud user workflow, public route, recovery, HPA or DNS-to-application access. The initial Helm release can remain pending after API unavailability; inspect history and recover it before claiming a successful release.

## Final verified state after user upgrade

Nominal 2 vCPU / 8 GiB (about 7.3 GiB visible). K3s enabled and active with MemoryMax=2G and no soft memory limit. Helm revision 3 deployed. All five project components Ready. Three app repositories successfully pushed; actual SQLite migration, cross-database denial and Profile Pod recovery passed. Public workflow passed at http://inspectready.47.111.227.58.sslip.io/ . Original IP-based site returned 302 and the pre-existing assistant container is healthy.

Traefik uses disableClusterScopeResources=true and a namespace ingress-class annotation. It has no cluster-scoped Node discovery grant. The denied proposal to expand that permission was not executed; the namespace-only alternative works.
