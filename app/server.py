import io
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
import requests
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException
from app.store import Store

def create_app(service=None):
    service=service or os.getenv('SERVICE','profile')
    if service not in {'profile','dataset','analysis'}: raise ValueError('Unknown service')
    app=Flask(__name__); app.config['MAX_CONTENT_LENGTH']=25*1024*1024
    store=Store(service)
    @app.errorhandler(ValueError)
    def invalid(e): return jsonify(error=str(e)),400
    @app.errorhandler(HTTPException)
    def http_error(e): return jsonify(error=e.description),e.code
    @app.errorhandler(requests.RequestException)
    def dependency(e): return jsonify(error='Dataset service unavailable or returned an invalid response.'),502
    @app.get('/health')
    def health():
        store.get('__health__')
        return jsonify(status='ok',service=service)
    @app.get('/live')
    def live():
        return jsonify(status='ok',service=service)
    if service=='profile':
        @app.route('/api/profile',methods=['GET','PUT'])
        def profile():
            if request.method=='PUT':
                body=request.get_json() or {}
                data={k:str(body.get(k,''))[:150] for k in ['name','organization','role']}
                if not data['name'].strip(): raise ValueError('Name is required.')
                store.put('operator',data)
            return jsonify(store.get('operator') or {'name':'Demo operator','organization':'InspectReady','role':'Operations analyst'})
        @app.get('/')
        def index(): return send_from_directory(Path(__file__).resolve().parent.parent/'web','index.html')
        @app.get('/assets/<path:name>')
        def assets(name): return send_from_directory(Path(__file__).resolve().parent.parent/'web',name)
    if service=='dataset':
        @app.route('/api/datasets',methods=['GET','POST'])
        def datasets():
            if request.method=='GET': return jsonify([{k:v for k,v in d.items() if k!='rows'} for d in store.all()])
            from app.analytics import validate
            import pandas as pd
            file=request.files.get('file')
            if not file or not file.filename.lower().endswith('.csv'): raise ValueError('Choose a CSV file.')
            try: df=pd.read_csv(io.BytesIO(file.read()),dtype=str,keep_default_na=False)
            except Exception: raise ValueError('Cannot parse CSV as UTF-8.')
            df,quality=validate(df)
            key=uuid.uuid4().hex
            d={'id':key,'name':Path(file.filename).name[:150],'created_at':datetime.now(timezone.utc).isoformat(),'quality':quality,'rows':df.to_dict('records')}
            store.put(key,d)
            return jsonify({k:v for k,v in d.items() if k!='rows'}),201
        @app.get('/api/datasets/<key>/rows')
        def dataset_rows(key):
            token=os.getenv('INTERNAL_TOKEN','')
            if not token or request.headers.get('X-Internal-Token')!=token: return jsonify(error='Internal access required'),403
            d=store.get(key)
            return (jsonify(d),200) if d else (jsonify(error='Dataset not found'),404)
    if service=='analysis':
        @app.route('/api/analyses',methods=['GET','POST'])
        def analyses():
            if request.method=='GET': return jsonify(sorted([{k:v for k,v in d.items() if k not in ['result']} for d in store.all()],key=lambda d:d['created_at']))
            from app.analytics import analyze
            body=request.get_json() or {}; key=body.get('dataset_id','')
            if not isinstance(key,str) or len(key)!=32 or any(c not in '0123456789abcdef' for c in key): raise ValueError('Invalid dataset ID.')
            budget=body.get('budget_percent',20)
            if isinstance(budget,bool) or not isinstance(budget,int) or not 5<=budget<=50: raise ValueError('Review budget must be an integer from 5 to 50 percent.')
            r=requests.get(os.getenv('DATASET_URL','http://127.0.0.1:8002')+'/api/datasets/'+key+'/rows',headers={'X-Internal-Token':os.getenv('INTERNAL_TOKEN','')},timeout=30)
            if r.status_code==404: return jsonify(error='Dataset not found'),404
            r.raise_for_status(); data=r.json()
            result=analyze(data['rows'],budget)
            item={'id':uuid.uuid4().hex,'dataset_id':key,'dataset_name':data['name'],'created_at':datetime.now(timezone.utc).isoformat(),'result':result}
            store.put(item['id'],item); return jsonify(item),201
        @app.get('/api/analyses/<key>')
        def analysis(key):
            d=store.get(key)
            return (jsonify(d),200) if d else (jsonify(error='Analysis not found'),404)
    return app

if __name__=='__main__':
    create_app().run(host='127.0.0.1',port=int(os.getenv('PORT','8001')),threaded=False)
