import unittest
from unittest.mock import patch
from finagent.processing.engine import analyze_v3
from finagent.processing.periods import detect_periods
class PeriodConsistency(unittest.TestCase):
 def test_date_not_period(self):
  text='Отчёт о финансовых результатах\nДокумент от 15.01.2025\n2024\n2023'
  tables=[{'source':'native_pdf','rows':[['Код','Показатель','2024','2023'],['2110','Выручка','52080','40028'],['2100','Валовая прибыль','17295','2118']]}]
  with patch('finagent.processing.structured.extract_tables',return_value=tables),patch('finagent.processing.engine.arithmetic_agent',return_value=[]):
   a=analyze_v3('test.pdf',b'',text)
  self.assertEqual({r['period'] for r in a['indicators']},{'2024','2023'})
  self.assertEqual(a['normalized_tables'][0]['periods'],['2024','2023'])
 def test_amount_not_year(self):
  self.assertEqual(detect_periods('', '',2,[['Код','Показатель'],['2110','Выручка','2025','2024']]),['Период 1','Период 2'])
