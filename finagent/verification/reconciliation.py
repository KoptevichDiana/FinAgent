import json,re
from decimal import Decimal, InvalidOperation
from collections import defaultdict
KINDS={'Договор','Счёт','Накладная','УПД','Акт','Кассовый чек'}
def norm(s): return ' '.join(str(s).casefold().replace('ё','е').split())
def money(s):
    try:
        d=Decimal(str(s).replace(' ','').replace('\u00a0','').replace(',','.'))
        return d if d.is_finite() else None
    except InvalidOperation: return None

def profile(row):
    a=json.loads(row['analysis']); f=defaultdict(set)
    for x in a.get('fields',[]): f[x['field']].add(norm(x['value']))
    for k,v in a.get('facts',{}).items():
        if isinstance(v,list): f[k].update(norm(x) for x in v)

    refs=set(re.findall(r'(?im)(?:по договору|основание:\s*договор|договор от[^\n]{0,30}?)\s*№\s*([\w/-]+)',row['extracted_text']))
    return dict(id=row['id'],name=row['filename'],kind=a.get('type'),fields=f,refs={norm(x) for x in refs},items=a.get('line_items',[]))

def compare(a,b):
    if a['id']==b['id'] or a['kind'] not in KINDS or b['kind'] not in KINDS:return None
    x,y=a['fields'],b['fields']; reasons=[]; notes=[]
    explicit=(a['kind']=='Договор' and bool(x['Номер документа'] & b['refs'])) or (b['kind']=='Договор' and bool(y['Номер документа'] & a['refs'])) or bool(a['refs'] & b['refs'])
    shared=x['ИНН'] & y['ИНН']; org=x['Организация'] & y['Организация']
    if explicit: reasons.append('Совпадает ссылка на договор')
    if shared: reasons.append('Общий ИНН: '+', '.join(sorted(shared)))
    if org: reasons.append('Общая организация: '+', '.join(sorted(org)))
    if not reasons:return None
    if x['ИНН'] and y['ИНН'] and not shared:notes.append('ИНН не совпадают; проверьте стороны сделки')
    for k in ('Поставщик','Покупатель','КПП','Валюта'):
        if x[k] and y[k] and not x[k]&y[k]:notes.append(k+': значения различаются; проверьте оригиналы')
    totals=[{money(v) for v in z['Итого']} - {None} for z in (x,y)]
    if len(totals[0])==len(totals[1])==1:
        p,q=map(lambda s:next(iter(s)),totals)
        notes.append(f'Итого: {p} / {q}; разница {abs(p-q)}. Возможны частичные поставки, НДС или разные валюты.' if p!=q else f'Числовые итоги совпадают: {p}; проверьте валюту и назначение платежа.')
    else:notes.append('Недостаточно однозначных итоговых сумм для сравнения')
    for k in ('Дата','Номер документа','ИНН','Итого','Валюта','Срок оплаты','Срок поставки'):
        notes.append(k+': '+(', '.join(sorted(x[k])) or 'не найдено')+' / '+(', '.join(sorted(y[k])) or 'не найдено'))
    def items(p):
        out=defaultdict(list)
        for i in p['items']:
            if i.get('name'):out[norm(i['name'])].append(i)
        return out
    u,v=items(a),items(b)
    for name in sorted(u.keys() & v.keys()):
        if len(u[name])!=1 or len(v[name])!=1:continue
        for k,label in [('quantity','Количество'),('price','Цена'),('amount','Сумма')]:
            p,q=money(u[name][0].get(k)),money(v[name][0].get(k))
            if p is not None and q is not None and p!=q:notes.append(f'{name}: {label} {p} / {q}')
    return {'id':b['id'],'name':b['name'],'kind':b['kind'],'rank':3 if explicit else 2 if shared else 1,'reasons':reasons,'notes':notes}

def candidates(conn,doc_id):
    rows=conn.execute('SELECT id,filename,analysis,extracted_text FROM documents').fetchall()
    profiles=[profile(r) for r in rows]; a=next((p for p in profiles if p['id']==doc_id),None)
    if not a:return []
    return sorted((r for b in profiles if (r:=compare(a,b))),key=lambda r:(-r['rank'],r['id']))
