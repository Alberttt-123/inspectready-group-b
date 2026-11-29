import os, tempfile, unittest
from unittest.mock import patch, Mock
from app.server import create_app
from app.deepseek_suggestions import _parse_suggestions, _report_summary, generate_suggestions
from werkzeug.exceptions import BadGateway

ID='a'*32
REPORT={'id':ID,'dataset_name':'official.csv','result':{'metrics':{'budget_percent':20,'model_fail_capture':.21,'risk_baseline_fail_capture':.187,'roc_auc':.522},'rows':['must not leave server']}}
class ActionsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{'DB_ENGINE':'sqlite','DATA_DIR':self.temp.name,'DEEPSEEK_API_KEY':''})
        self.env.start();self.client=create_app('actions').test_client()
    def tearDown(self):self.env.stop();self.temp.cleanup()
    def test_manual_review_task_persistence_and_report_filter(self):
        response=Mock();response.status_code=200;response.json.return_value=REPORT
        body={'analysis_id':ID,'title':'Arrange a supervised pilot','description':'Review current records first','assignee':'Demo supervisor','due_date':'2026-12-03','completion_criteria':'Approved checklists retained'}
        with patch('app.server.requests.get',return_value=response):
            saved=self.client.post('/api/actions',json=body);self.assertEqual(saved.status_code,201)
        other=create_app('actions').test_client()
        self.assertEqual(len(other.get('/api/actions?analysis_id='+ID).json),1)
        self.assertEqual(other.get('/api/actions?analysis_id='+'b'*32).json,[])
        body['due_date']='2026-02-30'
        self.assertEqual(self.client.post('/api/actions',json=body).status_code,400)
    def test_missing_provider_key_is_visible_failure(self):
        response=Mock();response.status_code=200;response.json.return_value=REPORT
        with patch('app.server.requests.get',return_value=response):
            r=self.client.post('/api/actions/suggestions',json={'analysis_id':ID})
        self.assertEqual(r.status_code,503)
        self.assertEqual(self.client.get('/api/actions').json,[])
    def test_summary_contains_only_four_finite_aggregate_metrics(self):
        self.assertEqual(set(_report_summary(REPORT)),{'budget_percent','model_fail_capture','risk_baseline_fail_capture','roc_auc'})
        bad={'result':{'metrics':{**REPORT['result']['metrics'],'roc_auc':float('nan')}}}
        with self.assertRaises(BadGateway):_report_summary(bad)
        reply=Mock(status_code=200)
        reply.json.return_value={'choices':[{'finish_reason':'stop','message':{'content':'{"suggestions":[{"title":"Review","description":"Check current records","completion_criteria":"Approved scope"}]}'}}]}
        with patch.dict(os.environ,{'DEEPSEEK_API_KEY':'test-placeholder','DEEPSEEK_MODEL':'deepseek-flash'}), patch('app.deepseek_suggestions.requests.post',return_value=reply) as post:
            generate_suggestions(REPORT)
        payload=post.call_args.kwargs['json']
        self.assertNotIn('must not leave server',str(payload))
        self.assertEqual(payload['thinking'],{'type':'disabled'})
        self.assertFalse(post.call_args.kwargs['allow_redirects'])
    def test_provider_response_validation(self):
        r=Mock();r.json.return_value={'choices':[{'finish_reason':'stop','message':{'content':'{"suggestions":[{"title":"Review","description":"Inspect current records","completion_criteria":"Approved review"}]}'}}]}
        self.assertEqual(len(_parse_suggestions(r)),1)
        r.json.return_value['choices'][0]['finish_reason']='length'
        with self.assertRaises(BadGateway):_parse_suggestions(r)
    def test_provider_attempt_limit_persists_and_is_not_a_task(self):
        response=Mock();response.status_code=200;response.json.return_value=REPORT
        draft=[{'title':'Review','description':'Human approval required','completion_criteria':'Approved checklist'}]
        with patch.dict(os.environ,{'AI_DAILY_REQUEST_LIMIT':'1'}), patch('app.server.requests.get',return_value=response), patch('app.deepseek_suggestions.generate_suggestions',return_value=draft):
            self.assertEqual(self.client.post('/api/actions/suggestions',json={'analysis_id':ID}).status_code,200)
            fresh=create_app('actions').test_client()
            self.assertEqual(fresh.post('/api/actions/suggestions',json={'analysis_id':ID}).status_code,429)
            self.assertEqual(fresh.get('/api/actions').json,[])
