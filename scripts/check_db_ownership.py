"""Run inside each deployed application pod. Never print passwords."""
import os,json,MySQLdb
svc=os.environ['SERVICE'];own=os.environ['DB_NAME']
args=dict(host=os.environ['DB_HOST'],user=os.environ['DB_USER'],passwd=os.environ['DB_PASSWORD'],charset='utf8mb4')
c=MySQLdb.connect(db=own,**args);c.close()
checks=[]
for other in ['profile_db','dataset_db','analysis_db','actions_db']:
 if other==own:continue
 try:
  c=MySQLdb.connect(db=other,**args);c.close()
  raise AssertionError('Unexpected cross-service database access')
 except MySQLdb.OperationalError as e:
  assert e.args[0]==1044,e.args[0]
  checks.append({'database':other,'access_denied':True})
print(json.dumps({'service':svc,'owned_database':own,'own_access':True,'other_databases':checks}))
