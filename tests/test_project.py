import unittest, tempfile, os, json, hashlib
from pathlib import Path
from unittest.mock import patch, Mock
import pandas as pd
from app.analytics import validate, analyze
from app.server import create_app
from app.store import Store

class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df=pd.read_csv('data/chicago_restaurants_2023_2025.csv',dtype=str,keep_default_na=False)
        cls.result=analyze(cls.df.to_dict('records'))
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{'DATA_DIR':self.tmp.name,'DB_ENGINE':'sqlite','INTERNAL_TOKEN':'test-token'})
        self.env.start()
    def tearDown(self):
        self.env.stop();self.tmp.cleanup()
    def test_snapshot_integrity_and_counts(self):
        meta=json.loads(Path('data/provenance.json').read_text(encoding='utf-8'))
        self.assertEqual(hashlib.sha256(Path('data/chicago_restaurants_2023_2025.csv').read_bytes()).hexdigest(),meta['sha256'])
        self.assertEqual(len(self.df),meta['rows'])
        self.assertEqual(self.result['quality']['usable_rows'],17000)
    def test_validation_rejects_wrong_schema(self):
        with self.assertRaisesRegex(ValueError,'Missing columns'):validate(pd.DataFrame({'x':[1]}))
    def test_deduplicates_and_filters_outcomes(self):
        clean,q=validate(pd.concat([self.df,self.df.iloc[:3]],ignore_index=True))
        self.assertEqual(len(clean),17000)
        self.assertEqual(q['input_rows'],19869)
    def test_current_and_future_outcomes_not_predictors(self):
        changed=self.df.copy()
        # Alter only final date outcomes; prior-date features and scores must not change.
        final=changed.inspection_date.max()
        mask=changed.inspection_date.eq(final)&changed.results.isin(['Pass','Fail','Pass w/ Conditions'])
        changed.loc[mask,'results']=changed.loc[mask,'results'].map(lambda x:'Pass' if x=='Fail' else 'Fail')
        changed['violations']='999. Artificial text used only in test'
        r=analyze(changed.to_dict('records'))
        self.assertEqual([(x['inspection_id'],x['probability']) for x in r['ranking']],[(x['inspection_id'],x['probability']) for x in self.result['ranking']])
        self.assertEqual(r['metrics']['threshold_selected_on_2024'],self.result['metrics']['threshold_selected_on_2024'])
    def test_profile_persistence_and_database_isolation(self):
        client=create_app('profile').test_client()
        self.assertEqual(client.put('/api/profile',json={'name':'Case operator','organization':'Demo','role':'Analyst'}).status_code,200)
        self.assertEqual(create_app('profile').test_client().get('/api/profile').json['name'],'Case operator')
        self.assertIsNone(Store('dataset').get('operator'))
        self.assertEqual(client.put('/api/profile',json={'name':''}).status_code,400)
    def test_real_dataset_to_analysis_contract(self):
        import io
        dataset=create_app('dataset').test_client(); analysis=create_app('analysis').test_client()
        upload=dataset.post('/api/datasets',data={'file':(io.BytesIO(Path('data/chicago_restaurants_2023_2025.csv').read_bytes()),'official.csv','text/csv')})
        self.assertEqual(upload.status_code,201)
        key=upload.json['id']
        self.assertEqual(dataset.get(f'/api/datasets/{key}/rows').status_code,403)
        content=dataset.get(f'/api/datasets/{key}/rows',headers={'X-Internal-Token':'test-token'})
        self.assertEqual(content.status_code,200)
        response=Mock();response.status_code=200;response.json.return_value=content.json
        with patch('app.server.requests.get',return_value=response) as call:
            result=analysis.post('/api/analyses',json={'dataset_id':key,'budget_percent':20})
            self.assertEqual(result.status_code,201)
            self.assertEqual(call.call_args.kwargs['headers']['X-Internal-Token'],'test-token')
        self.assertEqual(result.json['result']['metrics']['test_rows'],5961)
        self.assertEqual(analysis.get('/api/analyses/'+result.json['id']).status_code,200)
        self.assertNotIn('result',analysis.get('/api/analyses').json[0])
        self.assertEqual(analysis.post('/api/analyses',json={'dataset_id':key,'budget_percent':True}).status_code,400)
        self.assertEqual(dataset.post('/api/datasets',data={}).status_code,400)
    def test_liveness_and_readiness(self):
        client=create_app('profile').test_client()
        self.assertEqual(client.get('/live').status_code,200)
        self.assertEqual(client.get('/health').status_code,200)

if __name__=='__main__':unittest.main(verbosity=2)

