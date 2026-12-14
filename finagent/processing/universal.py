import re
from decimal import Decimal, InvalidOperation

MONEY = r'(?P<amount>\(?\s*\d[\d\s\u00a0]*(?:[,.]\d{1,2})?\s*\)?)'
DATE = r'\b\d{2}[./-]\d{2}[./-]\d{4}\b'

def decimal_value(s):
    s=str(s).strip().replace('\u00a0','').replace(' ','').replace('₽','').replace('−','-')
    negative=s.startswith('(') and s.endswith(')')
    s=s.strip('()')
    if ',' in s and '.' in s:
        s=s.replace('.','').replace(',','.') if s.rfind(',')>s.rfind('.') else s.replace(',','')
    elif ',' in s:s=s.replace(',','.')
    try:return str(-abs(Decimal(s)) if negative else Decimal(s))
    except InvalidOperation:return None

def _record(fields, key, value, snippet, source='text', confidence='requires_review'):
    value=re.sub(r'\s+',' ',str(value)).strip(' :;,.')
    if not value:return
    entry={'field':key,'value':value,'source':source,'evidence':snippet[:250].strip(),'confidence':confidence}
    if not any(x['field']==key and x['value']==value for x in fields):fields.append(entry)

def extract_entities(text):
    fields=[]
    patterns={
        'ИНН':r'(?i)\bИНН\s*[:№]?\s*(\d{10}|\d{12})\b',
        'КПП':r'(?i)\bКПП\s*[:№]?\s*(\d{9})\b',
        'ОГРН':r'(?i)\bОГРН\s*[:№]?\s*(\d{13}|\d{15})\b',
        'БИК':r'(?i)\bБИК\s*[:№]?\s*(\d{9})\b',
        'Расчётный счёт':r'(?i)\b(?:р/с|расч[её]тный сч[её]т)\s*[:№]?\s*(\d{20})\b',
        'Корреспондентский счёт':r'(?i)\b(?:к/с|корреспондентский сч[её]т)\s*[:№]?\s*(\d{20})\b',
        'Номер документа':r'(?im)^\s*(?:сч[её]т(?:\s+на\s+оплату)?|договор|акт|накладная|упд|универсальный передаточный документ)\s*(?:№|номер|N)\s*([\wА-Яа-я/-]{1,40})',
        'Дата':r'(?<!\d)('+DATE+r')(?!\d)',
        'Организация':r'(?i)\b(?:ООО|АО|ПАО|ИП)\s*[«"]([^»"\n]{2,110})[»"]',
        'Номер ФН':r'(?i)\bФН\s*[:№]?\s*(\d{10,20})\b',
        'Номер ФД':r'(?i)\bФД\s*[:№]?\s*(\d{1,15})\b',
        'ФП':r'(?i)\b(?:ФП|ФПД)\s*[:№]?\s*(\d{5,15})\b',
    }
    for name,pat in patterns.items():
        for m in re.finditer(pat,text):_record(fields,name,m.group(1),text[max(0,m.start()-30):m.end()+45])
    for line in text.splitlines():
        line=line.strip()
        if not line:continue
        for key,pat in [
            ('Поставщик',r'(?i)^(?:поставщик|продавец|исполнитель)\s*[:\-]\s*(.{3,180})$'),
            ('Покупатель',r'(?i)^(?:покупатель|заказчик|клиент|грузополучатель)\s*[:\-]\s*(.{3,180})$'),
            ('Предмет договора',r'(?i)^(?:предмет договора|предмет)\s*[:\-]\s*(.{5,220})$'),
            ('Срок оплаты',r'(?i)^(?:срок оплаты|оплатить до|срок платежа)\s*[:\-]?\s*(.{4,150})$'),
            ('Срок поставки',r'(?i)^(?:срок поставки|срок выполнения работ)\s*[:\-]?\s*(.{4,150})$'),
            ('Валюта',r'(?i)^(?:валюта)\s*[:\-]\s*(.{3,35})$'),
        ]:
            m=re.search(pat,line)
            if m:_record(fields,key,m.group(1),line)
        for key,pat in [
            ('Итого',r'(?i)(?:итого\s*(?:к\s*оплате)?|всего\s*к\s*оплате|сумма\s*договора|стоимость\s*договора|total)\s*[:=]?\s*'+MONEY),
            ('НДС',r'(?i)\bНДС\s*(?:\d{1,2}\s*%)?\s*[:=]?\s*'+MONEY),
            ('Аванс',r'(?i)\b(?:аванс|предоплата)\s*[:=]?\s*'+MONEY),
            ('Неустойка',r'(?i)\b(?:неустойка|штраф|пеня)\s*[:=]?\s*'+MONEY),
        ]:
            m=re.search(pat,line)
            if m:
                val=decimal_value(m.group('amount'))
                if val is not None:_record(fields,key,val,line)
    return fields

def extract_line_items(tables):
    result=[]
    aliases={
        'name':('наименование','товар','услуга','номенклатура','описание','item','description'),
        'qty':('количество','кол-во','колво','qty','quantity'),
        'price':('цена','цена за ед','цена за единицу','price'),
        'amount':('сумма','стоимость','всего','amount','total'),
        'vat':('ндс','сумма ндс','vat'),
        'unit':('ед. изм','единица','ед изм','unit'),
    }
    for ti,table in enumerate(tables):
        rows=table.get('rows',[])
        for hi,header in enumerate(rows[:12]):
            cells=[re.sub(r'\s+',' ',str(c or '')).strip().lower() for c in header]
            mapping={}
            for key,words in aliases.items():
                for j,c in enumerate(cells):
                    if any(c==w or c.startswith(w+' ') for w in words):mapping[key]=j;break
            if not {'qty','price','amount'}.issubset(mapping):continue
            for ri,row in enumerate(rows[hi+1:],hi+2):
                def cell(key):
                    j=mapping.get(key)
                    return str(row[j]).strip() if j is not None and j<len(row) and row[j] is not None else ''
                qty,price,amount=(decimal_value(cell(k)) for k in ('qty','price','amount'))
                if qty is None or price is None or amount is None:continue
                result.append({'table':ti,'row':ri,'name':cell('name'),'quantity':qty,'price':price,'amount':amount,
                               'vat':cell('vat'),'unit':cell('unit'),'source':table.get('source','table'),'confidence':'requires_review'})
            break
    return result

def obligations(text,doc_type):
    if doc_type!='Договор':return []
    output=[]
    triggers=r'(?i)\b(?:обязуется|обязан[аы]?|должен|должна|оплачивает|уплачивает|выплачивает|поставляет|неустойк[аи]|штраф|пен[ия]|срок оплаты|в течение \d+ (?:рабочих|календарных) дней)\b'

    for para in re.split(r'\n+|(?<=[.!?])\s+(?=[А-ЯЁ])',text):
        para=' '.join(para.split())
        if len(para)<12 or not re.search(triggers,para):continue
        if len(output)>=100:break
        amounts=[decimal_value(m.group('amount')) for m in re.finditer(MONEY,para) if len(m.group('amount').strip())>=2]
        output.append({'text':para[:900],'amounts':[a for a in amounts if a is not None][:10],
                       'dates':re.findall(DATE,para),'confidence':'requires_review','source':'text'})
    return output

def verify_universal(fields,items,doc_type):
    findings=[]
    for item in items:
        expected=Decimal(item['quantity'])*Decimal(item['price'])
        actual=Decimal(item['amount'])
        if abs(expected-actual)>Decimal('0.02'):
            findings.append({'severity':'Ошибка','message':f"Таблица {item['table']+1}, строка {item['row']}: {item['quantity']} × {item['price']} = {expected}, указано {actual}. Сверьте OCR/оригинал."})
    totals=[Decimal(f['value']) for f in fields if f['field']=='Итого' and decimal_value(f['value']) is not None]
    if totals and items:
        total=sum((Decimal(x['amount']) for x in items),Decimal(0))
        if all(abs(total-t)>Decimal('0.02') for t in totals):
            findings.append({'severity':'Предупреждение','message':f'Сумма извлечённых позиций {total} не совпадает с распознанным итогом. Возможно, не все позиции извлечены, либо есть скидка/НДС.'})
    if doc_type in ('Договор','Счёт','Накладная','УПД','Кассовый чек','Акт') and not fields and not items:
        findings.append({'severity':'Предупреждение','message':'Структурированные реквизиты не обнаружены; требуется ручная проверка OCR.'})
    return findings

def universal_analysis(text,tables,doc_type):
    fields=extract_entities(text)
    items=extract_line_items(tables)
    obligations_list=obligations(text,doc_type)
    findings=verify_universal(fields,items,doc_type)
    return {'fields':fields,'line_items':items,'obligations':obligations_list,'findings':findings}
