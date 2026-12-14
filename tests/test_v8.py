import unittest
from finagent.processing.periods import detect_periods
from finagent.processing.engine import db_connect,migrate_v3,save_v3,search_v3
class NewFeatures(unittest.TestCase):
 def test_year_from_report_title(self):
  self.assertEqual(detect_periods('Отчет о финансовых результатах за год, 20 23 г.','Отчёт о финансовых результатах',2),['2023','2022'])
 def test_avoid_decree_dates(self):
  self.assertEqual(detect_periods('Приказ 06.08.2015 и 19.04.2019. Отчет за 2023 год','Отчёт о финансовых результатах',2),['2023','2022'])
 def test_table_header_years(self):
  self.assertEqual(detect_periods('', 'Бухгалтерский баланс',3,[['Код','20 22','20 21','20 20']]),['2022','2021','2020'])
 def test_search_structured_and_fields(self):
  db=db_connect(':memory:');migrate_v3(db)
  a={'type':'Счёт','status':'Проверено','facts':{},'indicators':[], 'fields':[{'field':'ИНН','value':'1234567890'}], 'normalized_tables':[], 'tables':[], 'line_items':[], 'obligations':[], 'checks':[], 'findings':[]}
  save_v3(db,'invoice.txt',b'hello','Документ',a)
  self.assertEqual(len(search_v3(db,'1234567890')),1)
  self.assertEqual(len(search_v3(db,'Счёт 1234567890')),1)
  self.assertEqual(len(search_v3(db,'несуществующее')),0)
  db.close()
if __name__=='__main__':unittest.main()
