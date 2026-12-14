import tempfile
import unittest
from pathlib import Path
from finagent.processing.engine import (analyze, arithmetic_agent, db_connect, delete_document,
                    extract_text, get_document, report_text, save_document, search_documents)


class EngineTests(unittest.TestCase):
    def test_csv_error_detection(self):
        data = 'Товар;Количество;Цена;Сумма\nТест;3;200;500\n'.encode()
        self.assertIn('600.00', arithmetic_agent('test.csv', data)[0]['message'])
        result = analyze('test.csv', data, extract_text('test.csv', data))
        self.assertEqual(result['status'], 'Требует проверки')

    def test_storage_search_export_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = db_connect(Path(tmp) / 'test.db')
            original = 'Счёт № 5 от 12.01.2026, ИНН 7707083893'.encode()
            result = analyze('счет.txt', original, extract_text('счет.txt', original))
            doc_id, created = save_document(conn, 'счет.txt', original, original.decode(), result)
            self.assertTrue(created)
            self.assertEqual(bytes(get_document(conn, doc_id)['original']), original)
            self.assertEqual(len(search_documents(conn, '7707083893')), 1)
            self.assertIn('Документ:', report_text(get_document(conn, doc_id)))
            same_id, created = save_document(conn, 'счет.txt', original, original.decode(), result)
            self.assertEqual(same_id, doc_id)
            self.assertFalse(created)
            delete_document(conn, doc_id)
            self.assertFalse(search_documents(conn))
            conn.close()

    def test_text_extraction(self):
        self.assertEqual(extract_text('a.txt', b'hello'), 'hello')
        self.assertIn('1 | 2', extract_text('a.csv', b'first;second\n1;2'))


if __name__ == '__main__':
    unittest.main()

class FinancialTests(unittest.TestCase):
    def test_financial_table_extraction_and_checks(self):
        from finagent.processing.engine import financial_agent, financial_checks
        sample = 'Отчет за 2023 2022\nВыручка | 2110 | 85 962 | 101 732\nСебестоимость | 2120 | 72 014 | 71 165\nВаловая прибыль | 2100 | 13 948 | 30 567'
        rows = financial_agent(sample)
        self.assertEqual(len(rows), 6)
        self.assertEqual(financial_checks(rows), [])

    def test_index_search_by_code_and_amount(self):
        from finagent.processing.engine import db_connect, save_document, search_documents
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            conn=db_connect(Path(d)/'test.db')
            a={'indicators':[{'code':'2110','name':'Выручка','period':'2023','value':'85962','unit':'тыс. руб.'}]}
            save_document(conn,'test.txt',b'hello','hello',a)
            self.assertEqual(len(search_documents(conn,'2110')),1)
            self.assertEqual(len(search_documents(conn,'85962')),1)
            conn.close()
