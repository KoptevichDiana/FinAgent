import unittest,tempfile,sqlite3,json
from pathlib import Path
from finagent.intelligence.assistant import retrieve,answer,interpret
class AssistantTests(unittest.TestCase):
 def test_retrieval(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'db';db=sqlite3.connect(p);db.execute('create table documents(id,filename,analysis,extracted_text)');db.executemany('insert into documents values(?,?,?,?)',[(1,'Альфа',json.dumps({'facts':{'Организация':['Альфа'] }},ensure_ascii=False),'Выручка 12345'),(2,'Бета','{}','Договор')]);db.commit();db.close()
   self.assertEqual(retrieve(p,'выручка')[0][1],1)
   self.assertTrue(all(x[1]==2 for x in retrieve(p,'выручка',2)))
   text,refs=answer(p,'выручка','mock',generate=lambda m,prompt: '12345 [D1]');self.assertEqual(refs,[(1,'Альфа')]);self.assertIn('12345',text)
   self.assertEqual(answer(p,'несуществующее','mock')[1],[])
 def test_interpret(self):
  self.assertEqual(interpret('выручка больше 10','mock',lambda m,p:'{"query":"2110 > 10"}'),'2110 > 10')
  with self.assertRaises(ValueError):interpret('x','mock',lambda m,p:'{"query":123}')
