"""Write an ignored file locally. Never print or submit generated credentials."""
from pathlib import Path
import secrets, json
p=Path('secrets/inspectready.json'); p.parent.mkdir(exist_ok=True)
if p.exists(): raise SystemExit('Secret file already exists; reuse it. Rotation requires updating MySQL users too.')
keys=['mysql-root-password','profile-password','dataset-password','analysis-password','internal-token']
p.write_text(json.dumps({'apiVersion':'v1','kind':'Secret','metadata':{'name':'inspectready-secrets','namespace':'inspectready'},'type':'Opaque','stringData':{k:secrets.token_hex(24) for k in keys}},indent=2),encoding='utf-8')
try: p.chmod(0o600)
except OSError: pass
print('Wrote ignored secrets/inspectready.json. Keep private and reuse for persistent MySQL.')
