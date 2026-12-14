import tkinter as tk
from tkinter import ttk
from finagent.processing.engine import search_v3
from finagent.services.office import info, statistics

def setup(app):
    ttk.Style(app).theme_use('clam')

def nav_button(parent, text, command):
    return ttk.Button(parent,text=text,command=command,style='Nav.TButton')

def apply_theme(app):
    dark=app.theme_dark
    bg, surface, fg, muted, border = ('#182331','#202e40','#edf3fa','#b5c5d8','#394c61') if dark else ('#f2f5f9','#ffffff','#20334c','#526780','#d6e0eb')
    style=ttk.Style(app)
    app.configure(bg=bg)
    style.configure('.',background=bg,foreground=fg,font=('Helvetica',12),bordercolor=border,fieldbackground=surface)
    style.configure('Nav.TButton',background='#172b46',foreground='#ffffff',anchor='w',padding=(12,12),borderwidth=0,relief='flat',lightcolor='#172b46',darkcolor='#172b46')
    style.map('Nav.TButton',background=[('pressed','#345779'),('active','#294565')],foreground=[('active','#ffffff')])
    style.configure('NavSelected.TButton',background='#345779',foreground='#ffffff',anchor='w',padding=(12,12),borderwidth=0,relief='flat',lightcolor='#345779',darkcolor='#345779')
    style.map('NavSelected.TButton',background=[('active','#42658a')],foreground=[('active','#ffffff')])
    style.configure('TFrame',background=bg)
    style.configure('TLabel',background=bg,foreground=fg)
    style.configure('Title.TLabel',font=('Helvetica',22,'bold'))
    style.configure('Section.TLabel',font=('Helvetica',13,'bold'))
    style.configure('Muted.TLabel',foreground=muted)
    style.configure('Metric.TLabel',font=('Helvetica',29,'bold'),background=surface,foreground=fg)
    for i,c in enumerate(('#a9cfff','#80d8ae','#ffd18a','#ffaaaa') if dark else ('#20334c','#18734b','#925b12','#b43c42')):
        style.configure(f'Metric{i}.TLabel',font=('Helvetica',30,'bold'),background=surface,foreground=c)
    style.configure('DocMetric.TLabel',font=('Helvetica',19,'bold'),background=surface,foreground=fg)
    style.configure('MetricCaption.TLabel',background=surface,foreground=muted)
    style.configure('Metric.TFrame',background=surface,relief='solid',borderwidth=1)
    style.configure('TButton',padding=(9,7),background=surface,foreground=fg)
    style.map('TButton',background=[('active',border)])
    style.configure('Accent.TButton',background='#2863a5',foreground='white')
    style.map('Accent.TButton',background=[('active','#1d4e88')])
    style.configure('Treeview',background=surface,fieldbackground=surface,foreground=fg,rowheight=30,borderwidth=0)
    style.configure('Treeview.Heading',background=border,foreground=fg,font=('Helvetica',11,'bold'),padding=6)
    style.map('Treeview',background=[('selected','#2863a5')],foreground=[('selected','white')])
    style.configure('TNotebook',background=bg,borderwidth=0)
    style.configure('TNotebook.Tab',padding=(10,8),background=bg,foreground=muted)
    style.map('TNotebook.Tab',background=[('selected',surface)],foreground=[('selected',fg)])
    style.configure('TEntry',fieldbackground=surface,foreground=fg,insertcolor=fg)
    style.configure('TCombobox',fieldbackground=surface,foreground=fg,selectbackground=surface,selectforeground=fg)
    style.map('TCombobox',fieldbackground=[('readonly',surface)],foreground=[('readonly',fg)])
    app.option_add('*Text.background',surface);app.option_add('*Text.foreground',fg)
    def walk(w):
        if isinstance(w,tk.Text):w.configure(background=surface,foreground=fg,insertbackground=fg,relief='flat',padx=12,pady=10)
        if isinstance(w,ttk.Treeview):
            w.tag_configure('total',font=('Helvetica',12,'bold'))
            for tag,c in zip(('passed','review','issue'),('#80d8ae','#ffd18a','#ffaaaa') if dark else ('#18734b','#925b12','#b43c42')):w.tag_configure(tag,foreground=c)
            for tag in ('stripe','alternate'):w.tag_configure(tag,background='#26374b' if dark else '#eef3f8',foreground=fg)
        for child in w.winfo_children():walk(child)
    walk(app)

def dashboard(app):
    root=app.home
    ttk.Label(root,text='Рабочее пространство',style='Title.TLabel').pack(anchor='w',pady=(8,4))
    ttk.Label(root,text='Финансовый архив • обзор документов и результатов проверки',style='Muted.TLabel').pack(anchor='w',pady=(0,18))
    cards=ttk.Frame(root);cards.pack(fill='x');app.metrics=[]
    for i,label in enumerate(('Всего документов','Проверки пройдены','Требуют сверки','Есть расхождения')):
        cards.columnconfigure(i,weight=1,uniform='metric');f=ttk.Frame(cards,style='Metric.TFrame',padding=16);f.grid(row=0,column=i,sticky='nsew',padx=(0,8));v=tk.StringVar(value='0');app.metrics.append(v);ttk.Label(f,textvariable=v,style=f'Metric{i}.TLabel').pack(anchor='w');ttk.Label(f,text=label,style='MetricCaption.TLabel',wraplength=145).pack(anchor='w')
    actions=ttk.Frame(root);actions.pack(fill='x',pady=20)
    ttk.Button(actions,text='+ Добавить документы',command=app.add_from_home,style='Accent.TButton').pack(side='left');ttk.Button(actions,text='Открыть архив',command=lambda:app.navigate('archive')).pack(side='left',padx=8)
    ttk.Label(root,text='Последние документы',style='Section.TLabel').pack(anchor='w',pady=(0,8))
    frame=ttk.Frame(root);frame.pack(fill='both',expand=True);app.recent=ttk.Treeview(frame,columns=('name','date','status'),show='headings',selectmode='browse')
    for key,label,width in [('name','Документ',360),('date','Дата загрузки',120),('status','Результат проверки',240)]:app.recent.heading(key,text=label);app.recent.column(key,width=width,stretch=key=='name')
    sb=ttk.Scrollbar(frame,orient='vertical',command=app.recent.yview);app.recent.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');app.recent.pack(fill='both',expand=True);app.recent.bind('<Double-1>',app.open_recent);app.recent.bind('<Return>',app.open_recent)
    ttk.Label(root,text='Двойной щелчок — открыть документ. Автоматическая проверка не подтверждает подлинность.',style='Muted.TLabel',wraplength=750).pack(anchor='w',pady=10)

def update_dashboard(app):
    rows=search_v3(app.db,'');types,statuses=statistics(rows)
    for var,value in zip(app.metrics,(len(rows),statuses['Проверки пройдены (автоматически)'],statuses['Требует сверки'],statuses['Есть расхождения'])):var.set(str(value))
    app.filter_boxes[0].configure(values=['']+sorted(types));app.filter_boxes[3].configure(values=['']+sorted(statuses))
    app.recent.delete(*app.recent.get_children())
    colors=('#80d8ae','#ffd18a','#ffaaaa') if app.theme_dark else ('#18734b','#925b12','#b43c42')
    for tag,color in zip(('passed','review','issue'),colors):app.recent.tag_configure(tag,foreground=color)
    app.recent.tag_configure('stripe',background='#26374b' if app.theme_dark else '#eef3f8')
    for i,r in enumerate(sorted(rows,key=lambda r:(r['created_at'],r['id']),reverse=True)[:30]):
        _,kind,org,status=info(r);app.recent.insert('','end',iid=str(r['id']),values=(kind+' — '+org if org else r['filename'],r['created_at'][:10],status),tags=({'Проверки пройдены (автоматически)':'passed','Требует сверки':'review','Есть расхождения':'issue'}.get(status,'review'), 'stripe' if i%2 else ''))
