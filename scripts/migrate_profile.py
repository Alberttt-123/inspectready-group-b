"""Copy actual local profile to destination configured by DB_* variables.
Run with DB_ENGINE=mysql. Does not invent before/after evidence.
"""
import json, sqlite3, os
from pathlib import Path
from app.store import Store
if os.getenv('DB_ENGINE')!='mysql': raise SystemExit('Set DB_ENGINE=mysql and destination DB_* variables first.')
source=Path(os.getenv('SOURCE_PROFILE_DB','runtime/profile.db'))
if not source.is_file(): raise SystemExit('Source profile database missing. Save a profile in SQLite first.')
db=sqlite3.connect(source);rows=db.execute('SELECT id,body FROM records').fetchall();db.close()
destination=Store('profile')
for key,body in rows:
    destination.put(key,json.loads(body))
    assert destination.get(key)==json.loads(body)
print(json.dumps({'source':str(source),'destination_database':os.environ['DB_NAME'],'verified_rows':len(rows)}))
