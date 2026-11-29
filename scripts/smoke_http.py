"""Run against scripts/run_local.py or a deployed base URL. Saves genuine HTTP evidence."""
from pathlib import Path
import requests, json, sys
base=sys.argv[1].rstrip('/') if len(sys.argv)>1 else 'http://127.0.0.1:8080'
s=requests.Session()
checks=[]
def checked(label,r,status=200):
    assert r.status_code==status,(label,r.status_code,r.text[:200])
    checks.append({'check':label,'status':r.status_code})
    return r
checked('frontend',s.get(base+'/',timeout=10))
checked('profile save',s.put(base+'/api/profile',json={'name':'Demo analyst','organization':'Inspection preparation case study','role':'Operations'},timeout=10))
with open('data/chicago_restaurants_2023_2025.csv','rb') as f:
    d=checked('CSV upload',s.post(base+'/api/datasets',files={'file':('official.csv',f,'text/csv')},timeout=60),201).json()
r=checked('analysis',s.post(base+'/api/analyses',json={'dataset_id':d['id'],'budget_percent':20},timeout=180),201).json()
checked('saved report',s.get(base+'/api/analyses/'+r['id'],timeout=20))
checked('internal rows protected',s.get(base+'/api/datasets/'+d['id']+'/rows',timeout=10),403)
Path('evidence/http_smoke.json').write_text(json.dumps({'base_url':base,'checks':checks,'analysis_id':r['id'],'metrics':r['result']['metrics']},indent=2),encoding='utf-8')
print(json.dumps(checks,indent=2))
