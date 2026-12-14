import json,unittest
from unittest.mock import patch
from finagent.processing.engine import db_connect,save_v3,get_document
from finagent.verification.review import migrate,apply,history
from finagent.verification.refresh_review import refresh
class RefreshTests(unittest.TestCase):
 def setUp(self):
  self.db=db_connect(':memory:');migrate(self.db)
  self.id,_=save_v3(self.db,'a.csv',b'original','raw',{'llm':'old conclusion','indicators':[{'code':'2110','name':'Выручка','period':'2023','value':'100'}]})
  apply(self.db,self.id,'2110','2023','200','Сверено')
 def tearDown(self):self.db.close()
 def test_refresh(self):
  with patch('finagent.processing.engine.llm_agent',return_value='new conclusion') as llm:
   refresh(self.db,self.id,'model');self.assertIn('200',llm.call_args.args[0])
  d=get_document(self.db,self.id);a=json.loads(d['analysis']);self.assertEqual(a['llm'],'new conclusion');self.assertEqual(a['indicators'][0]['value'],'200');self.assertEqual(d['original'],b'original');self.assertEqual(len(history(self.db,self.id)),1);self.assertEqual(self.db.execute('SELECT conclusion FROM llm_history').fetchone()[0],'old conclusion')
 def test_failure(self):
  before=get_document(self.db,self.id)['analysis']
  with patch('finagent.processing.engine.llm_agent',side_effect=RuntimeError('offline')):
   with self.assertRaises(RuntimeError):refresh(self.db,self.id,'model')
  self.assertEqual(get_document(self.db,self.id)['analysis'],before)
 def test_checks_only(self):
  with patch('finagent.processing.engine.llm_agent') as llm:refresh(self.db,self.id);llm.assert_not_called()
  self.assertTrue(json.loads(get_document(self.db,self.id)['analysis'])['llm_stale'])
