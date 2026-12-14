import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import csv,json
from collections import defaultdict
from finagent.ui.agent_ui import history, AGENTS, STATUS

def open_monitor(parent,path,doc_id=None,initial='overview'):
    win=tk.Toplevel(parent);win.title('Мониторинг системы');win.geometry('1050x720');win.minsize(760,500)
    root=ttk.Frame(win,padding=16);root.pack(fill='both',expand=True)
    ttk.Label(root,text='Мониторинг системы',style='Title.TLabel').pack(anchor='w')
    ttk.Label(root,text='Выбранный документ' if doc_id is not None else 'Весь архив • фактические измерения',style='Muted.TLabel').pack(anchor='w',pady=6)
    tabs=ttk.Notebook(root);tabs.pack(fill='both',expand=True)
    pages={k:ttk.Frame(tabs,padding=10) for k in ('overview','agents','history')}
    for k,label in [('overview','Обзор'),('agents','Работа агентов'),('history','История обработки')]:tabs.add(pages[k],text=label)
    def table(frame,cols,height=8):
        box=ttk.Frame(frame);box.pack(fill='both',expand=True,pady=5)
        t=ttk.Treeview(box,columns=[c[0] for c in cols],show='headings',height=height,selectmode='browse')
        for k,label,w in cols:t.heading(k,text=label);t.column(k,width=w,minwidth=60,stretch=k in ('file','stage','agent'))
        sb=ttk.Scrollbar(box,command=t.yview);t.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');t.pack(fill='both',expand=True)
        t.tag_configure('error',foreground='#c94b4b');t.tag_configure('ok',foreground='#25865b');return t
    summary=tk.StringVar();ttk.Label(pages['overview'],textvariable=summary,style='Section.TLabel',wraplength=700).pack(anchor='w',pady=10)
    ttk.Label(pages['overview'],text='Среднее время этапов (все записанные выполнения)').pack(anchor='w')
    averages=table(pages['overview'],[('agent','Агент / этап',250),('count','Выполнений',100),('time','Среднее, с',120)])
    ttk.Label(pages['overview'],text='Успешная обработка не подтверждает точность распознавания',wraplength=700).pack(anchor='w')
    cols=[('date','Дата',155),('file','Документ',340),('status','Результат',110),('time','Время, с',85)]
    runs=table(pages['history'],cols)
    chosen=tk.StringVar();ttk.Label(pages['agents'],text='Выберите запуск:').pack(anchor='w')
    picker=ttk.Combobox(pages['agents'],textvariable=chosen,state='readonly');picker.pack(fill='x',pady=6)
    stages=table(pages['agents'],[('agent','Агент',140),('stage','Операция',220),('status','Результат',100),('time','Время, с',80),('model','Модель',120)])
    detail=tk.StringVar();ttk.Label(pages['agents'],textvariable=detail,wraplength=700).pack(anchor='w',pady=6)
    data=[];events=[]
    def select(event=None):
        stages.delete(*stages.get_children());events.clear();detail.set('')
        i=picker.current()
        if i<0:return
        events.extend(json.loads(data[i][4]))
        for j,s in enumerate(events):stages.insert('','end',iid=str(j),values=(AGENTS.get(s['stage'],'Этап'),s['stage'],STATUS.get(s['status'],s['status']),f"{s['seconds']:.3f}",s.get('model') or '—'),tags=(s['status'],))
        if not events:detail.set('Этапы не выполнялись или не были записаны.')
    def show_detail(event=None):
        sel=stages.selection()
        if sel:
            s=events[int(sel[0])];detail.set(s.get('error') or s.get('reason') or 'Этап завершён; это не подтверждает точность данных.')
    def open_run(event=None):
        sel=runs.selection()
        if sel:picker.current(int(sel[0]));select();tabs.select(pages['agents'])
    def refresh():
        data[:]=history(path,doc_id);ok=[r for r in data if r[2]=='ok']
        summary.set(f'Запусков: {len(data)}  •  Успешно: {len(ok)}  •  Ошибок: {sum(r[2]=="error" for r in data)}  •  Дубликатов: {sum(r[2]=="duplicate" for r in data)}\nСреднее время успешной обработки: '+(f'{sum(r[3] for r in ok)/len(ok):.2f} с' if ok else 'нет измерений'))
        runs.delete(*runs.get_children());averages.delete(*averages.get_children());groups=defaultdict(list)
        for i,r in enumerate(data):
            runs.insert('','end',iid=str(i),values=(*r[:2],STATUS.get(r[2],r[2]),f'{r[3]:.3f}'),tags=(r[2],))
            for s in json.loads(r[4]):
                if s['status']!='skipped':groups[s['stage']].append(s['seconds'])
        for k,v in groups.items():averages.insert('','end',values=(k,len(v),f'{sum(v)/len(v):.3f}'))
        picker['values']=[f'{i+1}. {r[0]} | {r[1]} | {STATUS.get(r[2],r[2])}' for i,r in enumerate(data)]
        if data:picker.current(0);runs.selection_set('0')
        else:chosen.set('');detail.set('Нет связанных запусков.')
        select()
        if not data:detail.set('Нет связанных запусков. Старые записи доступны в общем мониторинге.')
    def export():
        p=filedialog.asksaveasfilename(parent=win,defaultextension='.csv')
        if p:
            try:
                with open(p,'w',encoding='utf-8-sig',newline='') as f:
                    w=csv.writer(f);w.writerow(['date','filename','status','seconds','stage','stage_seconds','stage_status'])
                    for r in data:
                        for s in json.loads(r[4]) or [{}]:w.writerow([*r[:4],s.get('stage'),s.get('seconds'),s.get('status')])
            except OSError as e:messagebox.showerror('Экспорт',str(e),parent=win)
    picker.bind('<<ComboboxSelected>>',select);stages.bind('<<TreeviewSelect>>',show_detail);runs.bind('<Double-1>',open_run);runs.bind('<Return>',open_run)
    ttk.Button(pages['history'],text='Открыть этапы запуска',command=open_run).pack(anchor='e')
    bar=ttk.Frame(root);bar.pack(fill='x',pady=8)
    ttk.Button(bar,text='Обновить',command=refresh).pack(side='left');ttk.Button(bar,text='Экспорт измерений CSV',command=export).pack(side='right')
    refresh();tabs.select(pages[initial]);return win
