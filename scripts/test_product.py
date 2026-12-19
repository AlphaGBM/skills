import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
import product
class ProductTests(unittest.TestCase):
    def args(self,*args):return product.parser().parse_args(list(args))
    def test_ndx_status_is_free_and_authenticated(self):
        response={'contractVersion':'dataset-query.v1','usage':{'units':0},'data':{'snapshot':{'releaseId':'fixture'}}}
        with patch.object(product.workflow,'fetch_json',return_value=response) as fetch:
            result=product.run(self.args('run','alphagbm-data-ndx-history','--request-id','ndx-status-test'))
            self.assertEqual(result,response)
            self.assertEqual(fetch.call_args.kwargs['body'],{'dataset':'ndx-supplement','query':{'operation':'status'}})
            self.assertTrue(fetch.call_args.kwargs['authenticated'])
    def test_ndx_data_requires_approval_and_preserves_filters(self):
        for operation,filters,expected in [
            ('constituents',['--as-of','2026-12-14'],{'asOf':'2026-12-14'}),
            ('membership',['--ticker','AAPL'],{'symbol':'AAPL'}),
            ('changes',['--from-date','2026-01-01','--to-date','2026-12-14'],{'from':'2026-01-01','to':'2026-12-14'}),
            ('observations',['--ticker','AAPL','--field','weight','--cursor','5'],{'symbol':'AAPL','field':'weight','cursor':'5'}),
        ]:
            args=['run','alphagbm-data-ndx-history','--operation',operation,'--request-id','ndx-data-test',*filters]
            with self.subTest(operation=operation),patch.object(product.workflow,'fetch_json') as fetch:
                with self.assertRaises(product.workflow.WorkflowError) as error: product.run(self.args(*args))
                self.assertEqual(error.exception.code,'CONFIRM_USAGE');fetch.assert_not_called()
            response={'contractVersion':'dataset-query.v1','usage':{'units':1},'data':{'items':[]}}
            with patch.object(product.workflow,'fetch_json',return_value=response) as fetch:
                product.run(self.args(*args,'--confirm-usage'))
                self.assertEqual(fetch.call_count,1)
                self.assertEqual(fetch.call_args.kwargs['body']['query'],{'operation':operation,'limit':'5',**expected})
    def test_ndx_missing_snapshot_does_not_retry(self):
        with patch.object(product.workflow,'fetch_json',side_effect=product.workflow.WorkflowError('NDX_DATASET_NOT_CONFIGURED','Unavailable')) as fetch:
            with self.assertRaises(product.workflow.WorkflowError):
                product.run(self.args('run','alphagbm-data-ndx-history','--request-id','ndx-status-test'))
            self.assertEqual(fetch.call_count,1)
    def test_ndx_rejects_filters_on_free_status(self):
        with patch.object(product.workflow,'fetch_json') as fetch:
            with self.assertRaises(product.workflow.WorkflowError):
                product.run(self.args('run','alphagbm-data-ndx-history','--request-id','ndx-status-test','--ticker','AAPL'))
            fetch.assert_not_called()
    def test_pending_never_calls_network(self):
        for x in product.catalogue()['skills']:
            if x['mode']!='blocked':continue
            with self.subTest(skill=x['id']),patch.object(product.workflow,'fetch_json') as fetch:
                with self.assertRaises(product.workflow.WorkflowError) as e:product.run(self.args('run',x['id']))
                self.assertEqual(e.exception.code,'CAPABILITY_NOT_RELEASED');fetch.assert_not_called()
    def test_stock_requires_confirmation_before_network(self):
        with patch.object(product.workflow,'fetch_json') as fetch:
            with self.assertRaises(product.workflow.WorkflowError) as e:product.run(self.args('run','alphagbm-stock-research','--ticker','NVDA'))
            self.assertEqual(e.exception.code,'CONFIRM_USAGE');fetch.assert_not_called()
    def option_args(self, *extra):
        return self.args('run','alphagbm-option-analysis','--ticker','AAPL','--expiry','2027-01-15','--strike','100','--right','PUT','--strategy','sell_put',*extra)
    def test_exact_option_confirmation_and_preflight_precede_charge(self):
        with patch.object(product.workflow,'fetch_json') as fetch:
            with self.assertRaises(product.workflow.WorkflowError) as error: product.run(self.option_args())
            self.assertEqual(error.exception.code,'CONFIRM_USAGE');fetch.assert_not_called()
        with patch.object(product.workflow,'fetch_json',return_value={}) as fetch:
            with self.assertRaises(product.workflow.WorkflowError) as error: product.run(self.option_args('--confirm-usage'))
            self.assertEqual(error.exception.code,'WORKFLOW_UNAVAILABLE')
            fetch.assert_called_once();self.assertEqual(fetch.call_args.args[0],'GET')
    def test_exact_option_response_identity(self):
        instrument={'symbol':'AAPL','market':'US','currency':'USD'}
        contract={'contractVersion':'option-strategies.v1','exactContract':True,'instrument':instrument}
        row={'symbol':'AAPL','expiry':'2027-01-15','strike':100,'put_call':'PUT'}
        data={'contractVersion':'option-strategies.v1','instrument':instrument,'expiry':'2027-01-15','resultId':'sha256:'+'a'*64,'strategies':{'sell_put':[row]}}
        result={'success':True,'data':data}
        with patch.object(product.workflow,'fetch_json',side_effect=[contract,result]) as fetch:
            self.assertEqual(product.run(self.option_args('--confirm-usage')),result)
            self.assertEqual(fetch.call_args.kwargs['body']['contract'],{'strike':100,'right':'PUT'})
        for field,value in [('strike',110),('put_call','CALL'),('symbol','MSFT'),('expiry','2027-02-19')]:
            with self.subTest(field=field):
                bad=json.loads(json.dumps(result));bad['data']['strategies']['sell_put'][0][field]=value
                with patch.object(product.workflow,'fetch_json',side_effect=[contract,bad]) as fetch:
                    with self.assertRaises(product.workflow.WorkflowError) as error: product.run(self.option_args('--confirm-usage'))
                    self.assertEqual(error.exception.code,'INVALID_WORKFLOW_RESPONSE');self.assertEqual(fetch.call_count,2)
    def test_option_opportunities_preserve_identity_and_exclude_future_data(self):
        from datetime import datetime,timedelta,timezone
        now=datetime.now(timezone.utc);asof=(now-timedelta(minutes=10)).isoformat()
        row={'id':'AAPL270115P00100000','symbol':'AAPL','expiry':(now+timedelta(days=20)).date().isoformat(),'strike':100,'optionType':'put','tradingDate':now.date().isoformat(),
             'scoreState':'complete','scoreVerification':'matched_contract_session.v1','bidAskAsOf':asof}
        row['scoreQuote']={**{k:row[k] for k in ('id','symbol','expiry','strike','optionType','tradingDate')},'asOf':asof,'snapshotAt':asof}
        row['currentScore']={'method':'option-strategy-opportunity-v1','model':'SPRV','strategy':'cash_secured_put','availability':'complete','contractId':row['id'],'score':80,'snapshotId':'a'*64,'asOf':asof}
        source={'version':'scheduled-market.v1','enabled':True,'generatedAt':asof,'serverTime':asof,'validUntil':(now+timedelta(hours=1)).isoformat(),
                'groups':{'OPTIONS':{'kind':'option','state':'ready','asOf':asof,'items':[row]}}}
        args=self.args('run','alphagbm-opportunities','--asset','options')
        with patch.object(product.workflow,'fetch_json',return_value={'data':source}):
            result=product.run(args);self.assertEqual(result['items'],[row])
        source['serverTime']=(now+timedelta(hours=2)).isoformat()
        with patch.object(product.workflow,'fetch_json',return_value={'data':source}):
            result=product.run(args);self.assertEqual(result['status'],'refresh_required');self.assertEqual(result['items'],[])
    def test_market_dataset_uses_one_bounded_query(self):
        response={'contractVersion':'dataset-query.v1','usage':{'units':1},'data':{'items':[]}}
        with patch.object(product.workflow,'fetch_json',return_value=response) as fetch:
            product.run(self.args('run','alphagbm-data-options-chain','--ticker','AAPL','--expiry','2099-01-15','--limit','5','--request-id','chain-query-1','--confirm-usage'))
            fetch.assert_called_once()
            self.assertEqual(fetch.call_args.kwargs['body'],{'dataset':'options-chain','query':{'symbol':'AAPL','expiry':'2099-01-15','limit':'5'}})
            self.assertEqual(fetch.call_args.kwargs['idempotency_key'],'chain-query-1')
    def test_prediction_research_reuses_single_dataset_call(self):
        response={'contractVersion':'dataset-query.v1','usage':{'units':1},'data':{'outcomes':[]}}
        with patch.object(product.workflow,'fetch_json',return_value=response) as fetch:
            product.run(self.args('run','alphagbm-prediction-research','--slug','example-contract','--request-id','prediction-query-1','--confirm-usage'))
            fetch.assert_called_once()
            self.assertEqual(fetch.call_args.kwargs['body'],{'dataset':'prediction-market','query':{'slug':'example-contract'}})
    def test_news_public_scope(self):
        with patch.object(product.workflow,'fetch_json',return_value={'articles':[]}) as fetch:
            r=product.run(self.args('run','alphagbm-data-news','--query','AI','--lang','zh'))
            self.assertEqual(r['scope'],'published_content_only');self.assertIn('view=news',fetch.call_args.args[1]);self.assertNotIn('authenticated',fetch.call_args.kwargs)
    def test_reports_do_not_fall_back_to_free_catalogue(self):
        with patch.object(product.workflow,'fetch_json',side_effect=product.workflow.WorkflowError('INSUFFICIENT_CREDITS','No allowance')) as fetch:
            with self.assertRaises(product.workflow.WorkflowError):
                product.run(self.args('run','alphagbm-data-reports','--confirm-usage','--request-id','report-request-1'))
            fetch.assert_called_once()
            self.assertEqual(fetch.call_args.args[1],'/api/v1/datasets/query')
    def test_render_injection(self):
        r=product.render({'<script>alert(1)</script>':'<img src=x onerror=alert(1)>','url':'javascript:alert(1)'},'en')
        self.assertNotIn('<script>',r);self.assertNotIn('<img',r);self.assertIn('&lt;script&gt;',r);self.assertNotIn('href="javascript:',r);self.assertIn('default-src',r)
    def test_no_fake_prices(self):
        with patch.object(product.workflow,'fetch_json') as fetch:
            r=product.run(self.args('access'));self.assertIsNone(r['price']);self.assertIsNone(r['discount']);self.assertIsNone(r['remainingAllowance']);fetch.assert_not_called()
    def test_dataset_access_reads_real_allowance_without_spending(self):
        with patch.object(product.workflow,'fetch_json',return_value={'queryCost':1,'freeRemaining':2,'creditsRemaining':9}) as fetch:
            result=product.run(self.args('access','alphagbm-data-reports'))
            self.assertEqual(result['remainingAllowance'],{'daily':2,'credits':9})
            fetch.assert_called_once_with('GET','/api/v1/datasets/allowance',authenticated=True)
    def test_invalid_allowance_is_not_advertised(self):
        with patch.object(product.workflow,'fetch_json',return_value={'queryCost':1,'freeRemaining':True,'creditsRemaining':9}):
            with self.assertRaises(product.workflow.WorkflowError):
                product.run(self.args('access','alphagbm-data-sentiment'))
    def test_isolated_package_and_existing_output(self):
        runner=ROOT/'skills/alphagbm-guide/scripts/run.py'
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'guide.html';args=[sys.executable,str(runner),'guide','--lang','zh','--html',str(out)];env={'PATH':os.environ['PATH']}
            first=subprocess.run(args,cwd=tmp,env=env,capture_output=True,text=True);self.assertEqual(first.returncode,0,first.stderr)
            self.assertEqual(len(json.loads(first.stdout)['catalogue']['skills']),25);original=out.read_bytes()
            second=subprocess.run(args,cwd=tmp,env=env,capture_output=True,text=True);self.assertNotEqual(second.returncode,0);self.assertEqual(out.read_bytes(),original)
    def test_no_legacy_discovery(self):
        ids = {x['id'] for x in product.catalogue()['skills']}
        self.assertEqual(len(ids), 25)
        product_skills = {ROOT / 'skills' / name / 'SKILL.md' for name in ids}
        # Allow only the four packaged copies, keeping discovery checks repo-wide.
        plugin_skills = {
            ROOT / 'plugins/alphagbm-published-news/skills/alphagbm-data-news/SKILL.md',
            ROOT / 'plugins/alphagbm-research-review/skills/gbm-event-attribution/SKILL.md',
            ROOT / 'plugins/alphagbm-research-review/skills/gbm-trade/SKILL.md',
            ROOT / 'plugins/alphagbm-investing-methods/skills/investment-masters/SKILL.md',
        }
        self.assertEqual(set(ROOT.rglob('SKILL.md')), product_skills | plugin_skills)

    def test_news_page_is_forwarded(self):
        with patch.object(product.workflow,'fetch_json',return_value={'articles':[]}) as fetch:
            product.run(self.args('run','alphagbm-data-news','--page','2'))
            self.assertIn('page=2',fetch.call_args.args[1])
    def test_english_guide_does_not_render_chinese(self):
        import re
        r=product.render(product.run(self.args('guide','--lang','en')),'en')
        self.assertIsNone(re.search('[\u4e00-\u9fff]',r))
    def test_empty_news_and_safe_source_link(self):
        r=product.render({'data':{'articles':[]}},'en')
        self.assertIn('0 records',r);self.assertIn('No matching',r)
        r=product.render({'data':{'articles':[{'title':'Title','sources':[{'name':'Issuer','url':'https://example.com?a=1&b=2'}]}]}},'en')
        self.assertIn('href="https://example.com?a=1&amp;b=2"',r)
    def test_missing_output_parent_blocks_calls(self):
        import contextlib,io
        with tempfile.TemporaryDirectory() as tmp,patch.object(sys,'argv',['run.py','run','alphagbm-stock-research','--ticker','NVDA','--confirm-usage','--html',tmp+'/absent/report.html']),patch.object(product,'run') as call,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(product.main(),1);call.assert_not_called()
    def test_render_failure_preserves_result_without_retry(self):
        import contextlib,io
        stdout=io.StringIO();stderr=io.StringIO()
        with tempfile.TemporaryDirectory() as tmp,patch.object(sys,'argv',['run.py','guide','--html',tmp+'/report.html']),patch.object(product,'run',return_value={'success':True,'resultId':'original'}) as call,patch.object(product,'render',side_effect=OSError('render failed')),contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            self.assertEqual(product.main(),1);call.assert_called_once()
        self.assertEqual(json.loads(stdout.getvalue())['resultId'],'original')
        self.assertEqual(json.loads(stderr.getvalue())['error'],'OUTPUT_OR_INPUT_ERROR')

    def test_dataset_requires_consent_and_stable_id(self):
        with patch.object(product.workflow,'fetch_json') as fetch:
            for extra, code in [([], 'CONFIRM_USAGE'), (['--confirm-usage'], 'REQUEST_ID_REQUIRED')]:
                with self.assertRaises(product.workflow.WorkflowError) as e:
                    product.run(self.args('run','alphagbm-data-reports',*extra))
                self.assertEqual(e.exception.code,code)
            fetch.assert_not_called()
    def test_dataset_query_is_authenticated_and_idempotent(self):
        receipt={'contractVersion':'dataset-query.v1','data':{'items':[]},'usage':{'units':0}}
        with patch.object(product.workflow,'fetch_json',return_value=receipt) as fetch:
            value=product.run(self.args('run','alphagbm-data-reports','--confirm-usage','--request-id','research-request-1','--query','NVDA'))
            self.assertEqual(value,receipt)
            self.assertEqual(fetch.call_args.args,('POST','/api/v1/datasets/query'))
            self.assertTrue(fetch.call_args.kwargs['authenticated'])
            self.assertEqual(fetch.call_args.kwargs['idempotency_key'],'research-request-1')
            self.assertEqual(fetch.call_args.kwargs['body']['query']['query'],'NVDA')
    def test_sentiment_rejects_article_filters_before_call(self):
        with patch.object(product.workflow,'fetch_json') as fetch:
            with self.assertRaises(product.workflow.WorkflowError) as e:
                product.run(self.args('run','alphagbm-data-sentiment','--confirm-usage','--request-id','sentiment-query-1','--slug','news-item'))
            self.assertEqual(e.exception.code,'INVALID_FILTER')
            fetch.assert_not_called()
    def test_preview_discloses_five_row_limit(self):
        r=product.render({'data':{'articles':[{'title':str(i)} for i in range(7)]}},'en')
        self.assertIn('7 records',r);self.assertIn('first 5 records',r)


class SourceQueryTests(unittest.TestCase):
    def test_source_specific_arguments_have_one_receipted_request(self):
        cases=[
            ('alphagbm-data-ashare-filings',['--ticker','600519','--category','reports'],{'code':'600519','category':'reports','page':'1'}),
            ('alphagbm-data-hk-filings',['--ticker','0700.HK','--from-date','2026-11-01','--to-date','2026-11-20'],{'code':'00700','from':'2026-11-01','to':'2026-11-20'}),
            ('alphagbm-data-earnings-calendar',['--ticker','AAPL','--from-date','2027-01-01','--to-date','2027-01-20'],{'symbol':'AAPL','from':'2027-01-01','to':'2027-01-20'}),
            ('alphagbm-data-supply-chain',['--query','AAPL'],{'search':'AAPL'}),
        ]
        receipt={'contractVersion':'dataset-query.v1','usage':{'units':1},'data':{'items':[]}}
        for skill,inputs,query in cases:
            with self.subTest(skill=skill),patch.object(product.workflow,'fetch_json',return_value=receipt) as fetch:
                args=product.parser().parse_args(['run',skill,'--request-id','source-query-1','--confirm-usage',*inputs])
                self.assertEqual(product.run(args),receipt)
                fetch.assert_called_once();self.assertEqual(fetch.call_args.kwargs['body']['query'],query)
