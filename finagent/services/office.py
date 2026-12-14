import json, hashlib
from collections import Counter

def info(row):
    a=json.loads(row['analysis']); facts=a.get('facts',{})
    org='; '.join(str(v) for k,vs in facts.items() if 'организац' in k.casefold() for v in vs)
    kind=a.get('type') or 'Не определён'
    status='Есть расхождения' if any(not c.get('ok') for c in a.get('checks',[])) else 'Требует сверки' if a.get('findings') or not a.get('checks') else 'Проверки пройдены (автоматически)'
    return a,kind,org,status

def filter_rows(rows,kind='',org='',date='',status=''):
    return [r for r in rows if (lambda x: (not kind or x[1]==kind) and org.casefold() in x[2].casefold() and r['created_at'].startswith(date) and (not status or x[3]==status))(info(r))]

def statistics(rows):
    types=Counter(); statuses=Counter()
    for r in rows:
        _,kind,_,status=info(r);types[kind]+=1;statuses[status]+=1
    return types,statuses

def duplicate(db,data):
    return db.execute('SELECT id FROM documents WHERE sha256=?',(hashlib.sha256(data).hexdigest(),)).fetchone()

def export_xlsx(path,rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    w=Workbook(); s=w.active;s.title='Документы';s.append(['ID','Файл','Тип','Организация','Дата загрузки','Статус'])
    f=w.create_sheet('Показатели');f.append(['ID','Код','Показатель','Период','Значение','Источник'])
    d=w.create_sheet('Реквизиты');d.append(['ID','Поле','Значение'])
    t=w.create_sheet('Позиции');t.append(['ID','Название','Количество','Цена','Сумма'])
    o=w.create_sheet('Обязательства');o.append(['ID','Текст'])
    for r in rows:
        a,kind,org,status=info(r);i=r['id'];s.append([i,r['filename'],kind,org,r['created_at'],status])
        groups=a.get('normalized_tables',[]);seen=set()
        for g in groups:
            for item in g.get('items',[]):
                for p,v in item.get('periods',{}).items():
                    key=(item.get('code'),p,str(v))
                    if key not in seen:f.append([i,item.get('code'),item.get('name'),p,v,next((r.get('source') for r in a.get('indicators',[]) if r.get('code')==item.get('code') and r.get('period')==p and r.get('source')=='manual_review'),'Структурированное извлечение')]);seen.add(key)
        if not groups:
            for item in a.get('indicators',[]):f.append([i,item.get('code'),item.get('name'),item.get('period'),item.get('value'),item.get('source')])
        for k,vs in a.get('facts',{}).items():
            for v in vs:d.append([i,k,str(v)])
        for item in a.get('fields',[]):d.append([i,item.get('field'),item.get('value')])
        for item in a.get('line_items',[]):t.append([i,item.get('name'),item.get('quantity'),item.get('price'),item.get('amount')])
        for item in a.get('obligations',[]):o.append([i,item.get('text')])
    for sheet in w:
        sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
        for cell in sheet[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='24476A')
        for col in sheet.columns:
            sheet.column_dimensions[get_column_letter(col[0].column)].width=min(65,max(14,max(len(str(c.value or '')) for c in col)+2))
            for c in col:
                if c.data_type=='f':c.data_type='s'
    w.save(path)
