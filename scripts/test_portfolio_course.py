import json
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runtime'))
import product
import portfolio


class PortfolioTests(unittest.TestCase):
    def args(self,strategy,*extra):
        return product.parser().parse_args(['run','alphagbm-option-strategies','--ticker','AAPL','--expiry','2099-01-15','--portfolio-strategy',strategy,'--strike','100','--contracts','1','--multiplier','100','--fees-total','0','--cash','12000','--shares','100','--cost-basis','95',*extra])
    def receipt(self):
        return {'contractVersion':'dataset-query.v1','usage':{'units':1},'data':{'symbol':'AAPL','expiry':'2099-01-15','items':[{'right':'PUT','strike':100,'bid':3,'ask':3.2},{'right':'PUT','strike':90,'bid':.8,'ask':1},{'right':'CALL','strike':100,'bid':4,'ask':4.2}]}}
    def test_four_independent_payoff_outcomes(self):
        expected={'cash_secured_put':(300,9700,97),'covered_call':(900,9100,91),'put_credit_spread':(200,800,98),'collar':(800,200,92)}
        for strategy,(profit,loss,be) in expected.items():
            with self.subTest(strategy=strategy):
                args=self.args(strategy,'--protective-strike','90')
                out=portfolio.evaluate(args,self.receipt(),portfolio.inputs(args))
                self.assertEqual((out['maxProfit'],out['maxLoss'],out['breakEven']),(profit,loss,be))
                self.assertEqual(out['scenarios'][0]['profitLoss'],-loss)
                doc=product.render(out,'en','Position')
                self.assertIn('<svg',doc);self.assertNotIn('净权利金',doc)
    def test_insufficient_holdings_and_cash_stop_before_fetch(self):
        for args in [self.args('covered_call','--shares','99'),self.args('cash_secured_put','--cash','9999'),self.args('collar','--protective-strike','101')]:
            with patch.object(product.workflow,'fetch_json') as fetch:
                with self.assertRaises(product.workflow.WorkflowError):product.run(args)
                fetch.assert_not_called()
    def test_one_request_exact_strikes_and_partial_keeps_receipt(self):
        args=self.args('put_credit_spread','--protective-strike','90','--confirm-usage','--request-id','portfolio-request-1')
        receipt=self.receipt();receipt['data']['items'][1]['ask']=None
        with patch.object(product.workflow,'fetch_json',return_value=receipt) as fetch:
            out=product.run(args)
            fetch.assert_called_once();self.assertEqual(fetch.call_args.kwargs['body']['query']['strikes'],'90.0,100.0')
            self.assertEqual(out['status'],'incomplete');self.assertEqual(out['receipt'],receipt)
            self.assertNotIn('maxProfit',out)
    def test_collar_debit_coverage_and_fees(self):
        args=self.args('collar','--protective-strike','90','--cash','0','--fees-total','400')
        out=portfolio.evaluate(args,self.receipt(),portfolio.inputs(args))
        self.assertEqual(out['requiredCash'],100);self.assertEqual(out['status'],'insufficient_cash')


class CourseTests(unittest.TestCase):
    def test_real_curriculum_and_free_reading_no_network(self):
        with patch.object(product.workflow,'fetch_json') as fetch:
            result=product.run(product.parser().parse_args(['run','alphagbm-stocks-course','--lang','en']))
            self.assertEqual(len(result['chapters']),21);fetch.assert_not_called()
            self.assertNotIn('股票',json.dumps(result,ensure_ascii=False))
            result=product.run(product.parser().parse_args(['run','alphagbm-options-course','--chapter','preface','--lang','zh']))
            self.assertIn('publicChapterText',result['chapters'][0]);self.assertEqual(result['usage']['units'],0)
    def test_protected_chapter_never_exposes_text(self):
        result=product.run(product.parser().parse_args(['run','alphagbm-options-course','--chapter','advanced-strategies','--lang','zh']))
        self.assertEqual(result['chapters'][0]['access'],'membership')
        self.assertNotIn('publicChapterText',result['chapters'][0])
