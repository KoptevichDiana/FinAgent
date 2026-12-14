import sqlite3

AGENTS={'Извлечение текста / OCR':'Распознавание','Классификация':'Классификатор','Извлечение таблиц':'Извлечение','Реквизиты':'Извлечение','Финансовые показатели':'Извлечение','Нормализация таблиц':'Извлечение','Универсальное извлечение':'Извлечение','Верификация':'Верификация','LLM':'LLM-агент','Сохранение':'Координатор','Обновление заключения':'LLM / верификация','Повторная проверка':'Верификация'}
STATUS={'ok':'Выполнено','error':'Ошибка','duplicate':'Дубликат','skipped':'Пропущено'}
def history(path,doc_id=None):
    with sqlite3.connect(path) as db:
        cols=[r[1] for r in db.execute('PRAGMA table_info(telemetry)')]
        if not cols:return []
        if doc_id is not None and 'document_id' not in cols:return []
        sql='SELECT created,filename,status,seconds,stages FROM telemetry'
        return db.execute(sql+(' WHERE document_id=?' if doc_id is not None else '')+' ORDER BY id DESC', (doc_id,) if doc_id is not None else ()).fetchall()

