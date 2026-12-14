import unittest,json,tempfile
from pathlib import Path
from finagent.processing.engine import db_connect,save_v3
from finagent.services.office import filter_rows,statistics,duplicate,export_xlsx
from openpyxl import load_workbook
class OfficeTests(unittest.TestCase):
 def setUp(self):
  self.db=db_connect(':memory:');self.a={'type':'Счёт','facts':{'Организация':['Альфа']},'checks':[],'fields':[{'field':'Примечание','value':'=1+1'}]};save_v3(self.db,'a.csv',b'abc','test',self.a);self.rows=self.db.execute('select * from documents').fetchall()
 def tearDown(self):self.db.close()
 def test_filters(self):
  self.assertEqual(len(filter_rows(self.rows,'Счёт','альфа')),1);self.assertEqual(filter_rows(self.rows,'Договор'),[])
 def test_stats(self):self.assertEqual(statistics(self.rows)[1]['Требует сверки'],1)
 def test_duplicate(self):self.assertIsNotNone(duplicate(self.db,b'abc'));self.assertIsNone(duplicate(self.db,b'xyz'))
 def test_export(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.xlsx';export_xlsx(p,self.rows);w=load_workbook(p);self.assertEqual(w['Документы']['C2'].value,'Счёт');self.assertEqual(w['Реквизиты']['C3'].data_type,'s');w.close()
