import unittest,json
from finagent.processing.engine import db_connect,save_v3,get_document,search_v3
from finagent.verification.review import migrate,apply,history
class ReviewTests(unittest.TestCase):
 def setUp(self):
  self.db=db_connect(':memory:');migrate(self.db)
  self.id,_=save_v3(self.db,'a.csv',b'original','raw',{'indicators':[{'code':'2110','name':'Выручка','period':'2023','value':'100'}],'normalized_tables':[{'items':[{'code':'2110','name':'Выручка','periods':{'2023':'100'}}]}]})
 def tearDown(self):self.db.close()
 def test_edit(self):
  apply(self.db,self.id,'2110','2023','200','Сверено');d=get_document(self.db,self.id);a=json.loads(d['analysis']);self.assertEqual(d['original'],b'original');self.assertEqual(a['normalized_tables'][0]['items'][0]['periods']['2023'],'200');self.assertEqual(len(search_v3(self.db,'2110 > 150')),1);self.assertEqual(history(self.db,self.id)[0]['before_value'],'100')
 def test_invalid(self):
  with self.assertRaises(ValueError):apply(self.db,self.id,'2110','2023','abc','test')
  self.assertFalse(history(self.db,self.id))
 def test_confirm(self):
  apply(self.db,self.id,'2110','2023','100','Сверено');self.assertEqual(json.loads(get_document(self.db,self.id)['analysis'])['indicators'][0]['confidence'],'human_confirmed')
 def test_missing(self):
  with self.assertRaises(ValueError):apply(self.db,self.id,'2110','2024','200','test')
  self.assertFalse(history(self.db,self.id))
