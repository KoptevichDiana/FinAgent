import json
from datetime import datetime
from finagent.processing.structured import verify
from finagent.processing.document_layout import balance_checks

def migrate(db):
    db.execute('CREATE TABLE IF NOT EXISTS llm_history(id INTEGER PRIMARY KEY, document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE, created_at TEXT, model TEXT, conclusion TEXT)')
    db.commit()

def archive(db, doc_id, a):
    if a.get('llm') and not a.get('llm_stale') and not a['llm'].startswith(('Предыдущее заключение устарело','LLM недоступна')):
        db.execute('INSERT INTO llm_history(document_id,created_at,model,conclusion) VALUES(?,?,?,?)',(doc_id,datetime.now().isoformat(timespec='seconds'),a.get('llm_model','Не указана'),a['llm']))

def recalculate(a, previous=None):
    _,old=verify(previous if previous is not None else a.get('indicators',[]),a.get('type',''))
    checks,issues=verify(a.get('indicators',[]),a.get('type',''))
    if a.get('type')=='Бухгалтерский баланс':checks.extend(balance_checks(a.get('indicators',[])))
    a['checks']=checks
    a['findings']=[f for f in a.get('findings',[]) if f not in old]+issues
    a['status']='Требует проверки' if a['findings'] or any(not c['ok'] for c in checks) else 'Автоматическая проверка завершена'

def refresh(db, doc_id, model=None):
    from finagent.processing.engine import llm_agent
    migrate(db)
    row=db.execute('SELECT analysis FROM documents WHERE id=?',(doc_id,)).fetchone()
    if not row:raise ValueError('Документ не найден')
    snapshot=row[0];a=json.loads(snapshot);recalculate(a)
    if model is not None:
        payload={k:a.get(k) for k in ('type','facts','indicators','fields','line_items','obligations','checks','findings')}
        text='Актуальные структурированные данные. Ручные подтверждения имеют приоритет. Не утверждай подлинность.\n'+json.dumps(payload,ensure_ascii=False)
        if len(text)>14000:raise ValueError('Данные превышают лимит текущего LLM-агента; используйте ИИ-ассистент для отдельных вопросов.')
        answer=llm_agent(text,model=model)
        if not answer:raise ValueError('Пустой ответ Ollama')
    with db:
        db.execute('BEGIN IMMEDIATE')
        current=db.execute('SELECT analysis FROM documents WHERE id=?',(doc_id,)).fetchone()
        if not current or current[0]!=snapshot:raise ValueError('Документ изменился во время анализа. Повторите операцию.')
        if model is not None:
            archive(db,doc_id,a);a.update(llm=answer,llm_model=model,llm_stale=False)
        db.execute('UPDATE documents SET analysis=?,updated_at=? WHERE id=?',(json.dumps(a,ensure_ascii=False),datetime.now().isoformat(timespec='seconds'),doc_id))
