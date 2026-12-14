import tkinter as tk
from tkinter import ttk,messagebox
import threading,queue
from finagent.intelligence.assistant import answer,interpret

def open_assistant(app,path):
    win=tk.Toplevel(app);win.title('FinAgent — ИИ-ассистент');win.geometry('850x650')
    frame=ttk.Frame(win,padding=14);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='Локальный ИИ-ассистент',style='Title.TLabel').pack(anchor='w')
    ttk.Label(frame,text='Ответы по найденным фрагментам. Сверяйте суммы с оригиналами.').pack(anchor='w',pady=6)
    scope=tk.StringVar(value='Весь архив');ttk.Combobox(frame,textvariable=scope,values=['Весь архив','Выбранный документ'],state='readonly').pack(anchor='w')
    question=tk.Text(frame,height=4,wrap='word');question.pack(fill='x',pady=8)
    buttons=ttk.Frame(frame);buttons.pack(fill='x');status=tk.StringVar(value='Готово');ttk.Label(frame,textvariable=status).pack(anchor='w')
    output=tk.Text(frame,wrap='word',state='disabled');output.pack(fill='both',expand=True,pady=8)
    sources=ttk.Treeview(frame,columns=('file',),show='headings',height=4);sources.heading('file',text='Документы-источники (двойной щелчок — открыть)');sources.pack(fill='x')
    q=queue.Queue()
    def show_source(event):
        sel=sources.selection()
        if not sel:return
        app.query.set('');app.reset_filters();i=sel[0]
        if app.list.exists(i):app.list.selection_set(i);app.list.see(i);app.show();app.lift()
        else:messagebox.showinfo('Источник','Документ больше не доступен.',parent=win)
    sources.bind('<Double-1>',show_source)
    def run(mode):
        text=question.get('1.0','end').strip();model=app.model.get().strip();doc=app.current if scope.get()=='Выбранный документ' else None
        if not text or not model:return
        if mode=='answer' and scope.get()=='Выбранный документ' and doc is None:messagebox.showinfo('Ассистент','Выберите документ в главном окне.',parent=win);return
        for b in (ask,search):b.configure(state='disabled')
        status.set('Обращение к локальной модели…')
        def worker():
            try:q.put((mode,answer(path,text,model,doc) if mode=='answer' else interpret(text,model)))
            except Exception as e:q.put(('error',str(e)))
        threading.Thread(target=worker,daemon=True).start()
        win.after(150,poll)
    def poll():
        try:mode,result=q.get_nowait()
        except queue.Empty:win.after(150,poll);return
        for b in (ask,search):b.configure(state='normal')
        status.set('Готово' if mode!='error' else 'Ошибка — проверьте Ollama и модель')
        for i in sources.get_children():sources.delete(i)
        if mode=='answer':
            text,refs=result
            for i,name in refs:sources.insert('','end',iid=str(i),values=(f'D{i} — {name}',))
        elif mode=='search':
            text='Предложенный запрос: '+result+'\nПроверьте и при необходимости измените его в главном окне.'
            app.query.set(result);app.reset_filters();app.lift()
        else:text=result
        output.configure(state='normal');output.delete('1.0','end');output.insert('1.0',text);output.configure(state='disabled')
    ask=ttk.Button(buttons,text='Задать вопрос',command=lambda:run('answer'));ask.pack(side='left')
    search=ttk.Button(buttons,text='Найти документы во всём архиве',command=lambda:run('search'));search.pack(side='left',padx=8)
