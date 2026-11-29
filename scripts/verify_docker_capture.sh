#!/usr/bin/env bash
# Standalone Profile verification. Only creates its uniquely named loopback demo.
set -euo pipefail
name=inspectready-capture-proof
if docker container inspect "$name" >/dev/null 2>&1; then
  echo 'Proof container already exists; inspect it before retrying.' >&2
  exit 1
fi
if ss -H -lnt 'sport = :18081' | grep -q .; then
  echo 'Port 18081 is occupied; no changes made.' >&2
  exit 1
fi
date -u
docker run -d --name "$name" --label inspectready.purpose=capture-proof \
  --memory=192m --cpus=.3 -e SERVICE=profile \
  -p 127.0.0.1:18081:8000 inspectready-profile:0.1.0
ready=0
for attempt in $(seq 1 30); do
  if curl -fsS --max-time 3 http://127.0.0.1:18081/health >/tmp/inspectready-capture-proof-health.json 2>/dev/null; then
    ready=1
    break
  fi
  sleep 1
done
if [ "$ready" != 1 ]; then
  docker logs --tail 30 "$name"
  echo 'Health probe did not succeed; leave container for diagnosis.' >&2
  exit 1
fi
docker ps --filter "name=^/${name}$" --format 'name={{.Names}} image={{.Image}} status={{.Status}} ports={{.Ports}}'
curl -fsS --max-time 5 -w '\nHTTP %{http_code}\n' http://127.0.0.1:18081/health
echo 'The temporary container remains available for the genuine browser screenshot.'
