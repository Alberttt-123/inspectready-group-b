#!/usr/bin/env bash
set -eu
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
mkdir -p /opt/inspectready/evidence
cd /opt/inspectready/evidence
date -u > captured-at.txt
kubectl get nodes -o wide > nodes.txt
kubectl -n inspectready get deployments,services,pods,pvc,ingress -o wide > resources.txt
kubectl -n inspectready get deployments -o json > deployments.json
kubectl -n inspectready get ingress -o yaml > ingress.yaml
kubectl -n inspectready get events --sort-by=.lastTimestamp > events.txt
/opt/inspectready/bin/helm list -n inspectready > helm-releases.txt
docker images --digests --format '{{.Repository}}:{{.Tag}} {{.Digest}} {{.ID}}' > images.txt
free -h > memory.txt
ss -lnt > listeners.txt
curl -s -o /dev/null -w '%{http_code}\n' http://47.111.227.58/ > existing-site-status.txt
docker ps --format '{{.Names}} {{.Status}}' > existing-containers.txt
# Deliberately do not export Secrets, kubeconfig, environment variables or private files.
