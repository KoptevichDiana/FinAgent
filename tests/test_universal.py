import unittest, tempfile, sqlite3
from pathlib import Path
from finagent.processing.universal import extract_entities,extract_line_items,obligations,universal_analysis
from finagent.processing.engine import db_connect,save_v3,search_v3
class UniversalTests(unittest.TestCase):
 def test_invoice(self):
  t='Счет на оплату № 44\nПоставщик: ООО «Альфа»\nПокупатель: ООО «Бета»\nИНН 1234567890\nИтого: 600,00\nНДС: 100,00'
  f=extract_entities(t)
  self.assertIn(('Итого','600.00'),[(x['field'],x['value']) for x in f])
  self.assertIn(('Поставщик','ООО «Альфа»'),[(x['field'],x['value']) for x in f])
 def test_items_and_verification(self):
  tables=[{'rows':[['Наименование','Количество','Цена','Сумма'],['Товар','3','200','500']],'source':'native_csv'}]
  result=universal_analysis('Счет на оплату',tables,'Счёт')
  self.assertEqual(len(result['line_items']),1)
  self.assertTrue(result['findings'])
 def test_contract(self):
  result=obligations('Покупатель обязуется оплатить 50000 руб. до 01.12.2026.\nПоставщик обязуется поставить товар.','Договор')
  self.assertEqual(len(result),2)
 def test_database_search(self):
  with tempfile.TemporaryDirectory() as d:
   db=db_connect(Path(d)/'test.db')
   a={'type':'Счёт','facts':{},'indicators':[],'tables':[],'fields':[{'field':'Поставщик','value':'ООО Альфа'}], 'line_items':[{'name':'Товар','quantity':'2','price':'100','amount':'200','source':'table'}],'obligations':[],'findings':[]}
   save_v3(db,'test.txt',b'test data','test',a)
   self.assertEqual(len(search_v3(db,'Альфа')),1)
   self.assertEqual(len(search_v3(db,'Товар')),1)
   db.close()
if __name__=='__main__':unittest.main()
