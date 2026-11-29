from pathlib import Path
import sys, hashlib, json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import pandas as pd
from app.analytics import analyze
p=Path('data/chicago_restaurants_2023_2025.csv')
meta=json.loads(Path('data/provenance.json').read_text(encoding='utf-8'))
assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256'], 'Snapshot hash mismatch'
r=analyze(pd.read_csv(p,dtype=str,keep_default_na=False).to_dict('records'))
Path('evidence').mkdir(exist_ok=True)
Path('evidence/verified_analysis.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
print(json.dumps({'quality':r['quality'],'metrics':r['metrics']},indent=2))
