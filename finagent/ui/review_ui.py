import tkinter as tk
from tkinter import ttk,messagebox
import json
from finagent.verification.review import apply,history

def open_review(app):
    if app.busy or not app.current:return
    doc_id=app.current
    from finagent.processing.engine import get_document
    d=get_document(app.db,doc_id);a=json.loads(d['analysis'])
    rows={}
    for r in ([] if a.get('normalized_tables') else a.get('indicators',[])):rows[(str(r['code']),str(r['period']))]=(r['name'],r['value'])
    for g in a.get('normalized_tables',[]):
        for r in g.get('items',[]):
            for p,v in r['periods'].items():rows[(str(r['code']),str(p))]=(r['name'],v)
    if a.get('normalized_tables') and any((str(r['code']),str(r['period'])) not in rows for r in a.get('indicators',[])):
        messagebox.showwarning('Периоды','Обнаружены несовместимые периоды. Повторите анализ документа перед сверкой.');return
    win=tk.Toplevel(app);win.title('Ручная сверка — '+d['filename']);win.geometry('850x620')
    ttk.Label(win,text='Выберите показатель, сверьте оригинал и подтвердите значение.',wraplength=800).pack(pady=8)
    ttk.Button(win,text='Оригинал в основном окне',command=lambda:app.tabs.select(app.preview_tab)).pack()
    keys=list(rows);labels=[f'{c} · {p} · {rows[c,p][0]}' for c,p in keys]
    combo=ttk.Combobox(win,values=labels,state='readonly');combo.pack(fill='x',padx=12,pady=8)
    val=tk.StringVar();note=tk.StringVar();old=tk.StringVar()
    ttk.Label(win,textvariable=old).pack()
    ttk.Label(win,text='Подтверждённое число').pack();ttk.Entry(win,textvariable=val).pack(fill='x',padx=12)
    ttk.Label(win,text='Основание / комментарий').pack();ttk.Entry(win,textvariable=note).pack(fill='x',padx=12)
    def select(event=None):
        if combo.current()<0:return
        v=rows[keys[combo.current()]][1];old.set('Текущее значение: '+str(v));val.set('' if v is None else str(v))
    combo.bind('<<ComboboxSelected>>',select)
    if keys:combo.current(0);select()
    tree=ttk.Treeview(win,columns=('date','code','period','before','after','note'),show='headings')
    for k,t,w in [('date','Дата',145),('code','Код',65),('period','Период',85),('before','Было',90),('after','Стало',90),('note','Комментарий',230)]:tree.heading(k,text=t);tree.column(k,width=w)
    def reload():
        tree.delete(*tree.get_children())
        for r in history(app.db,doc_id):tree.insert('','end',values=tuple(r[k] for k in ('created_at','code','period','before_value','after_value','note')))
    def save():
        if app.busy or combo.current()<0:return
        if not messagebox.askyesno('Сверка','Вы проверили число по оригиналу?',parent=win):return
        key=keys[combo.current()]
        try:
            v=apply(app.db,doc_id,*key,val.get(),note.get());rows[key]=(rows[key][0],v);select();note.set('');reload();app.refresh();app.show()
        except Exception as e:messagebox.showerror('Ошибка',str(e),parent=win)
    ttk.Button(win,text='Подтвердить / исправить',command=save).pack(pady=10)
    ttk.Label(win,text='История сверки (не подтверждает подлинность документа)').pack()
    tree.pack(fill='both',expand=True,padx=12,pady=8);reload()
