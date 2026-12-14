import unittest,tempfile
from pathlib import Path
from finagent.services.monitoring import active,stage,record,rows
from tools.benchmark import score
class MonitoringTests(unittest.TestCase):
 def test_trace(self):
  trace=[];token=active.set(trace)
  try:
   with stage('ok'):pass
   with self.assertRaises(ValueError):
    with stage('bad'):raise ValueError()
  finally:active.reset(token)
  self.assertEqual([x['status'] for x in trace],['ok','error'])
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'db';self.assertEqual(rows(p),[]);record(p,'a','ok',trace,1);self.assertEqual(rows(p)[0][1:3],('a','ok'))
 def test_score(self):
  self.assertEqual(score({'2110':{'2024':100}},[{'code':'2110','period':'2025','value':'100'}]),(1,1,0))
  self.assertEqual(score({'2110':{'2024':100}},[{'code':'2110','period':'2024','value':'100'}]),(1,1,1))
