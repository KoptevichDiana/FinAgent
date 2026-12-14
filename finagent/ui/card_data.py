def document_rows(a):
    rows=[]
    def add(section,name,value,evidence=''):
        if value is not None and str(value).strip():
            rows.append((section,str(name),str(value),str(evidence)))
    for key,values in a.get('facts',{}).items():
        for value in values:add('Реквизиты',key,value)
    for f in a.get('fields',[]):
        add('Реквизиты',f.get('field',''),f.get('value'),f.get('evidence',''))
    for i,item in enumerate(a.get('line_items',[]),1):
        evidence=f"Таблица {item.get('table',0)+1}, строка {item.get('row','?')}"
        for key,label in [('name','Товар / услуга'),('quantity','Количество'),('unit','Единица'),('price','Цена'),('amount','Сумма'),('vat','НДС')]:
            add(f'Позиция {i}',label,item.get(key),evidence)
    for i,o in enumerate(a.get('obligations',[]),1):add('Обязательства',f'Условие {i}',o.get('text'),o.get('text',''))
    return list(dict.fromkeys(rows))
