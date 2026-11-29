#!/usr/bin/env bash
# READ ONLY: run manually via SSH before deciding to install anything.
set -eu
date -u
uname -a
free -h
df -h /
ss -lnt
if command -v docker >/dev/null; then docker ps --format 'table {{.Names}}\t{{.Ports}}\t{{.Status}}'; fi
if command -v kubectl >/dev/null; then kubectl get nodes; kubectl get pods -A; fi
