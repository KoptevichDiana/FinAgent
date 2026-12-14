import unittest
from finagent.ui.card_data import document_rows
class CardTests(unittest.TestCase):
    def test_invoice(self):
        rows=document_rows({'fields':[{'field':'ИНН','value':'123','evidence':'ИНН 123'}],'line_items':[{'name':'Монитор','quantity':5,'price':4100,'amount':20500}]})
        self.assertIn(('Позиция 1','Сумма','20500','Таблица 1, строка ?'),rows)
        self.assertIn(('Реквизиты','ИНН','123','ИНН 123'),rows)
    def test_empty(self):self.assertEqual(document_rows({}),[])
    def test_contract(self):self.assertEqual(document_rows({'obligations':[{'text':'Оплатить до 1 мая'}]})[0][2],'Оплатить до 1 мая')
