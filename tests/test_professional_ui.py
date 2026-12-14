import unittest
from finagent.ui.professional_ui import metrics
class MetricsTests(unittest.TestCase):
 def test_report(self):
  m=metrics({'type':'Отчёт о финансовых результатах'},['2024','2023'],{'2110':{'2024':0,'2023':99}})
  self.assertEqual(m[0],('Выручка',0,'2024'));self.assertIsNone(m[1][1])
 def test_conflict(self):
  a={'type':'Счёт','fields':[{'field':'Итого','value':'10'},{'field':'Итого','value':'20'}]}
  self.assertEqual(metrics(a)[0][1],'Требует сверки')
 def test_contract(self):
  self.assertEqual(metrics({'type':'Договор','fields':[{'field':'Срок оплаты','value':'10 дней'}]})[2][1],'10 дней')
