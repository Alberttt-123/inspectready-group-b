"""First-time Actions DB credential; does not rotate any existing MySQL user."""
import json, secrets
from pathlib import Path
p=Path('secrets/actions.json');p.parent.mkdir(exist_ok=True)
if p.exists():raise SystemExit('Reuse the existing Actions secret; do not rotate by regeneration.')
p.write_text(json.dumps({'apiVersion':'v1','kind':'Secret','metadata':{'name':'inspectready-actions-secrets','namespace':'inspectready'},'type':'Opaque','stringData':{'actions-password':secrets.token_hex(24)}},indent=2),encoding='utf-8')
p.chmod(0o600)
print('Created ignored secrets/actions.json; provider credentials must be configured privately.')
