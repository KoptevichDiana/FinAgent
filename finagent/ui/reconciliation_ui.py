import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import csv
from finagent.verification.reconciliation import candidates

def open_reconciliation(app):
    if not app.current:return messagebox.showinfo('Сверка','Выберите документ в архиве.')
    doc_id=app.current
    win=tk.Toplevel(app);win.title('Связанные документы');win.geometry('1000x650')
    ttk.Label(win,text='Сверка документов по реквизитам',font=('Helvetica',16,'bold')).pack(pady=10)
    ttk.Label(win,text='Кандидаты на связь, а не подтверждённые сделки. Совпадение ИНН не доказывает связь.',wraplength=900).pack(pady=5)
    frame=ttk.Frame(win);frame.pack(fill='both',expand=True,padx=12)
    tree=ttk.Treeview(frame,columns=('name','kind','reason'),show='headings',selectmode='browse')
    for k,t,w in [('name','Документ',280),('kind','Тип',150),('reason','Основание связи',450)]:tree.heading(k,text=t);tree.column(k,width=w)
    scroll=ttk.Scrollbar(frame,command=tree.yview);tree.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');tree.pack(fill='both',expand=True)
    detail=tk.Text(win,height=15,wrap='word');detail.pack(fill='both',expand=True,padx=12,pady=8)
    data={}
    def show_text(s):detail.configure(state='normal');detail.delete('1.0','end');detail.insert('1.0',s);detail.configure(state='disabled')
    def refresh():
        tree.delete(*tree.get_children());data.clear()
        for r in candidates(app.db,doc_id):
            data[str(r['id'])]=r;tree.insert('','end',iid=str(r['id']),values=(r['name'],r['kind'],'; '.join(r['reasons'])))
        show_text('Выберите документ для сравнения.' if data else 'Связанные документы не найдены. Проверьте извлечённые реквизиты. Поддерживаются договоры, счета, накладные, УПД, акты и чеки.')
    def select(event=None):
        if tree.selection():
            r=data[tree.selection()[0]];show_text('\n\n'.join(r['reasons']+r['notes']))
    tree.bind('<<TreeviewSelect>>',select)
    def open_doc():
        if not tree.selection():return
        i=tree.selection()[0];app.query.set('');app.reset_filters()
        if app.list.exists(i):app.list.selection_set(i);app.list.see(i);app.open_selected();app.lift()
        else:messagebox.showinfo('Сверка','Документ больше не доступен.',parent=win)
    def export():
        p=filedialog.asksaveasfilename(parent=win,defaultextension='.csv')
        if not p:return
        try:
            with open(p,'w',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f);w.writerow(['Исходный ID','Связанный ID','Документ','Тип','Основание','Сравнение'])
                for r in data.values():w.writerow([doc_id,r['id'],r['name'],r['kind'],'; '.join(r['reasons']),'\n'.join(r['notes'])])
        except OSError as e:messagebox.showerror('Экспорт',str(e),parent=win)
    bar=ttk.Frame(win);bar.pack(fill='x',pady=8)
    for t,fn in [('Обновить',refresh),('Открыть документ',open_doc),('Экспорт CSV',export)]:ttk.Button(bar,text=t,command=fn).pack(side='left',padx=8)
    refresh()
