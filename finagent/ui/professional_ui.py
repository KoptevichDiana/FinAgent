from tkinter import ttk
from decimal import Decimal, InvalidOperation

def metrics(a, periods=(), values=None):
    kind=a.get('type',''); values=values or {}
    if kind in ('Бухгалтерский баланс','Отчёт о финансовых результатах','Отчет о финансовых результатах'):
        codes=[('1600','Активы'),('1300','Капитал и резервы'),('1520','Кредиторская задолженность')] if kind=='Бухгалтерский баланс' else [('2110','Выручка'),('2100','Валовая прибыль'),('2400','Чистая прибыль')]
        p=periods[0] if periods else 'Период не определён'
        return [(label,values.get(code,{}).get(p),p) for code,label in codes]
    fields={}
    for f in a.get('fields',[]):
        if f.get('value') not in (None,''):fields.setdefault(f.get('field'),set()).add(str(f['value']))
    def one(k):
        vs=fields.get(k,set());return next(iter(vs)) if len(vs)==1 else 'Требует сверки' if vs else None
    if kind=='Договор':return [(k,one(k),'Из документа') for k in ('Итого','Аванс','Срок оплаты')]
    if kind in ('Счёт','Накладная','УПД','Кассовый чек','Акт'):return [('Итого',one('Итого'),'Из документа'),('НДС',one('НДС'),'Из документа'),('Позиций',len(a.get('line_items',[])),'Извлечено')]
    return [('Реквизитов',len(a.get('fields',[])),'Извлечено'),('Таблиц',len(a.get('tables',[])),'Извлечено')]

def render(app, items):
    for w in app.metric_strip.winfo_children():w.destroy()
    for i,(label,value,detail) in enumerate(items):
        app.metric_strip.columnconfigure(i,weight=1,uniform='docmetric')
        f=ttk.Frame(app.metric_strip,style='Metric.TFrame',padding=10);f.grid(row=0,column=i,sticky='nsew',padx=(0,8))
        ttk.Label(f,text=label,style='MetricCaption.TLabel',wraplength=230).pack(anchor='w')
        ttk.Label(f,text=app.display_number(value) if value is not None else 'Не извлечено',style='DocMetric.TLabel',wraplength=230).pack(anchor='w',pady=3)
        ttk.Label(f,text=detail,style='MetricCaption.TLabel').pack(anchor='w')

def sort_tree(tree,key,numeric=False,reverse=False):
    def order(i):
        v=tree.set(i,key)
        if numeric:
            try:return (0,Decimal(v.replace(' ', '').replace(',','.')))
            except InvalidOperation:return (1,v)
        return (0,v.casefold())
    for n,i in enumerate(sorted(tree.get_children(),key=order,reverse=reverse)):tree.move(i,'',n)
    tree.heading(key,command=lambda:sort_tree(tree,key,numeric,not reverse))
