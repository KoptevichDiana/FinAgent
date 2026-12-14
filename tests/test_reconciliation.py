import unittest,json,sqlite3
from finagent.verification.reconciliation import profile,compare,candidates

def row(i,kind,fields,text=''):
    return dict(id=i,filename=f'{i}.pdf',extracted_text=text,analysis=json.dumps({'type':kind,'fields':[{'field':k,'value':v} for k,v in fields]}))
class ReconciliationTests(unittest.TestCase):
    def test_reference(self):
        a=profile(row(1,'Договор',[('Номер документа','А-1'),('Итого','100')]))
        b=profile(row(2,'Счёт',[('Итого','90')],'По договору № А-1'))
        r=compare(a,b);self.assertEqual(r['rank'],3);self.assertTrue(any('разница 10' in n for n in r['notes']))
    def test_no_link(self):
        a=profile(row(1,'Договор',[('Итого','100')]))
        b=profile(row(2,'Счёт',[('Итого','100')]))
        self.assertIsNone(compare(a,b));self.assertIsNone(compare(a,a))
    def test_shared_inn(self):
        a=profile(row(1,'Счёт',[('ИНН','1234567890')]))
        b=profile(row(2,'Накладная',[('ИНН','1234567890')]))
        self.assertEqual(compare(a,b)['rank'],2)
    def test_read_only(self):
        c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row
        c.execute('create table documents(id,filename,analysis,extracted_text)')
        for r in [row(1,'Счёт',[('Организация','Лотос')]),row(2,'Акт',[('Организация','Лотос')])]:c.execute('insert into documents values(:id,:filename,:analysis,:extracted_text)',r)
        before=c.total_changes;self.assertEqual(len(candidates(c,1)),1);self.assertEqual(c.total_changes,before)
