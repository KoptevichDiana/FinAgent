import unittest
from finagent.processing.document_layout import normalize_tables,balance_checks
class LayoutTests(unittest.TestCase):
 def test_balance_three_periods_and_missing(self):
  t=[{'page':1,'source':'ocr_grid','rows':[['На 31 декабря 2022','На 31 декабря 2021','На 31 декабря 2020'],['АКТИВ','','','',''],['Запасы','1210','2 010','1 500','950'],['БАЛАНС','1600','5 424','5 118','2 840'],['ПАССИВ','','','',''],['Капитал','1300','3 644','3 618','2 090'],['БАЛАНС','1700','5 424','5 118','2 840']]}]
  groups,records=normalize_tables(t,'Бухгалтерский баланс на 31 декабря 2022 года','Бухгалтерский баланс')
  self.assertEqual(groups[0]['periods'],['2022','2021','2020'])
  self.assertEqual(next(r for r in records if r['code']=='1210' and r['period']=='2022')['value'],'2010')
  self.assertEqual(len(balance_checks(records)),3)
 def test_no_fabricated_numbers(self):
  t=[{'page':1,'rows':[['Запасы','1210','—','100','']]}]
  g,r=normalize_tables(t,'','Бухгалтерский баланс')
  self.assertEqual(len(r),1)
  self.assertIsNone(g[0]['items'][0]['periods']['Период 1'])
if __name__=='__main__':unittest.main()
