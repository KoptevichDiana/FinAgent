import json
from datetime import datetime
from finagent.processing.structured import parse_number, verify

def migrate(db):
    db.execute('''CREATE TABLE IF NOT EXISTS manual_review(id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE, code TEXT NOT NULL, period TEXT NOT NULL, before_value TEXT, after_value TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL)''')
    from finagent.verification.refresh_review import migrate as migrate_llm
    migrate_llm(db)
    db.commit()

def history(db, doc_id):
    return db.execute('SELECT * FROM manual_review WHERE document_id=? ORDER BY id DESC',(doc_id,)).fetchall()

def apply(db, doc_id, code, period, raw, note):
    value=parse_number(raw)
    if value is None: raise ValueError('Введите корректное число, включая знак.')
    if not note.strip(): raise ValueError('Укажите основание сверки.')
    from finagent.processing.engine import _index_indicators
    with db:
        db.execute('BEGIN IMMEDIATE')
        doc=db.execute('SELECT analysis FROM documents WHERE id=?',(doc_id,)).fetchone()
        if doc is None: raise ValueError('Документ не найден')
        a=json.loads(doc[0]); records=a.setdefault('indicators',[])
        matching=[r for r in records if str(r['code'])==code and str(r['period'])==period]
        cells=[r for g in a.get('normalized_tables',[]) for r in g.get('items',[]) if str(r['code'])==code and period in r.get('periods',{})]
        if not matching and not cells: raise ValueError('Показатель или период не найден')
        before=next((r['periods'][period] for r in cells if r['periods'][period] is not None),matching[0]['value'] if matching else None)
        for r in cells:r['periods'][period]=value
        template=dict(matching[0]) if matching else {'code':code,'period':period,'name':cells[0]['name'],'unit':'по документу'}
        template.update(value=value,source='manual_review',confidence='human_confirmed')
        a['indicators']=[r for r in records if r not in matching]+[template]
        from finagent.verification.refresh_review import recalculate,archive
        recalculate(a,records)
        archive(db,doc_id,a)
        a['llm_stale']=True
        a['llm']='Предыдущее заключение устарело после ручной сверки. Нажмите «Повторить анализ» → «Обновить заключение ИИ».'
        now=datetime.now().isoformat(timespec='seconds')
        db.execute('INSERT INTO manual_review(document_id,code,period,before_value,after_value,note,created_at) VALUES(?,?,?,?,?,?,?)',(doc_id,code,period,before,value,note.strip(),now))
        db.execute('UPDATE documents SET analysis=?,updated_at=? WHERE id=?',(json.dumps(a,ensure_ascii=False),now,doc_id))
        _index_indicators(db,doc_id,a)
    return value
