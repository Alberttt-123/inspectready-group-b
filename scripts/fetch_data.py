"""Reproduce official export; refuses to silently truncate at the API limit."""
from pathlib import Path
import urllib.request, json, csv, io, hashlib
p=Path('data/provenance.json'); meta=json.loads(p.read_text(encoding='utf-8'))
raw=urllib.request.urlopen(meta['url'],timeout=120).read()
rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
if len(rows)>=50000: raise SystemExit('API limit reached; pagination required.')
# Preserve original snapshot for repeatable results. Live portal may have revisions.
out=Path('data/chicago_refetched.csv'); out.write_bytes(raw)
print(json.dumps({'path':str(out),'rows':len(rows),'sha256':hashlib.sha256(raw).hexdigest(),'matches_bundled_snapshot':hashlib.sha256(raw).hexdigest()==meta['sha256']},indent=2))
