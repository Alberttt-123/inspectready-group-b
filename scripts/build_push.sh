#!/usr/bin/env bash
set -euo pipefail
# Azure: set ACR_NAME and az login. Alibaba/other registry: set REGISTRY,
# IMAGE_NAMESPACE, and docker login privately before running this script.
if [ -z "${REGISTRY:-}" ]; then
  : "${ACR_NAME:?Set ACR_NAME or REGISTRY}"
  az acr login --name "$ACR_NAME"
  REGISTRY="$ACR_NAME.azurecr.io"
fi
TAG="${TAG:-0.1.0}"
prefix="$REGISTRY"
if [ -n "${IMAGE_NAMESPACE:-}" ]; then prefix="$prefix/$IMAGE_NAMESPACE"; fi
for svc in profile dataset analysis actions; do
  args=(--build-arg "APP_SERVICE=$svc")
  for variable in PYTHON_IMAGE DEBIAN_MIRROR PIP_INDEX_URL; do
    if [ -n "${!variable:-}" ]; then args+=(--build-arg "$variable=${!variable}"); fi
  done
  docker build "${args[@]}" -t "$prefix/inspectready-$svc:$TAG" .
  docker push "$prefix/inspectready-$svc:$TAG"
done
