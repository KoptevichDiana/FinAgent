import json,queue,threading,tkinter as tk
from pathlib import Path
from tkinter import ttk,filedialog,messagebox
from finagent.processing.engine import SUPPORTED,db_connect,migrate_v3,extract_text,analyze_v3,save_v3,search_v3,get_document,delete_document,report_text

HOME=Path.home()/'.finagent_desktop';HOME.mkdir(exist_ok=True)
DB=HOME/'documents.sqlite3'
class App(tk.Tk):
 def __init__(self):
  super().__init__();self.title('FinAgent — Документы и финансовые данные');self.geometry('1440x880');self.minsize(1050,680)
  self.db=db_connect(DB);migrate_v3(self.db);
  from finagent.verification.review import migrate
  migrate(self.db);self.current=None;self.messages=queue.Queue()
  self.query=tk.StringVar();self.use_llm=tk.BooleanVar(value=False);self.model=tk.StringVar(value='qwen2.5:7b');self.status=tk.StringVar(value='Готово • '+str(DB))
  self.busy=False;self.filters=[tk.StringVar() for _ in range(4)]
  self.build();self.refresh();self.after(150,self.poll);self.protocol('WM_DELETE_WINDOW',self.close)
 def build(self):
  from finagent.ui.office_ui import setup, dashboard, apply_theme, nav_button
  self.theme_dark=False
  setup(self)
  shell=ttk.Frame(self);shell.pack(fill='both',expand=True)
  self.sidebar=tk.Frame(shell,bg='#172b46',width=190);self.sidebar.pack(side='left',fill='y');self.sidebar.pack_propagate(False)
  tk.Label(self.sidebar,text='FinAgent',font=('Helvetica',23,'bold'),bg='#172b46',fg='white').pack(anchor='w',padx=18,pady=(24,0))
  tk.Label(self.sidebar,text='OFFICE EDITION',font=('Helvetica',9),bg='#172b46',fg='#b4c9e2').pack(anchor='w',padx=18,pady=(3,24))
  self.workspace=ttk.Frame(shell,padding=14);self.workspace.pack(side='left',fill='both',expand=True)
  self.home=ttk.Frame(self.workspace);self.archive=ttk.Frame(self.workspace);self.document=ttk.Frame(self.workspace)
  self.nav_buttons={}
  for name,cmd in [('Главная',lambda:self.navigate('home')),('Документы',lambda:self.navigate('archive')),('Аналитика',self.analytics),('ИИ-ассистент',self.assistant),('Мониторинг системы',self.monitor),('Связанные документы',self.reconciliation)]:
   btn=nav_button(self.sidebar,name,cmd);btn.pack(fill='x',padx=8,pady=2);self.nav_buttons[name]=btn
  nav_button(self.sidebar,'Светлая / тёмная',self.toggle_theme).pack(side='bottom',fill='x',padx=10,pady=15)
  dashboard(self)
  top=ttk.Frame(self.archive);top.pack(fill='x',pady=(0,12));ttk.Label(top,text='Архив документов',style='Title.TLabel').pack(side='left')
  ttk.Button(top,text='+ Добавить документы',command=self.add,style='Accent.TButton').pack(side='right')
  bar=ttk.Frame(self.archive);bar.pack(fill='x',pady=(0,8));ttk.Label(bar,text='Поиск по архиву').pack(side='left');entry=ttk.Entry(bar,textvariable=self.query);entry.pack(side='left',fill='x',expand=True,padx=8);entry.bind('<KeyRelease>',lambda e:self.refresh())
  ttk.Button(bar,text='Очистить',command=lambda:(self.query.set(''),self.refresh())).pack(side='left')
  filters=ttk.Frame(self.archive);filters.pack(fill='x',pady=(0,8))
  self.filter_boxes=[]
  for i,(label,var) in enumerate(zip(('Тип документа','Организация','Дата загрузки (ГГГГ-ММ)','Статус'),self.filters)):
   f=ttk.Frame(filters);f.grid(row=0,column=i,sticky='ew',padx=(0,6));filters.columnconfigure(i,weight=1);ttk.Label(f,text=label).pack(anchor='w')
   e=ttk.Combobox(f,textvariable=var,width=12,state='readonly') if i in (0,3) else ttk.Entry(f,textvariable=var,width=12)
   e.pack(fill='x');self.filter_boxes.append(e)
   if i in (0,3):e.bind('<<ComboboxSelected>>',lambda e:self.refresh())
   else:e.bind('<Return>',lambda e:self.refresh())
  ttk.Button(filters,text='Найти',command=self.refresh).grid(row=0,column=4,sticky='s');ttk.Button(filters,text='Сброс',command=self.reset_filters).grid(row=0,column=5,sticky='s')
  tools=ttk.Frame(self.archive);tools.pack(fill='x',pady=(0,8))
  for label,cmd in [('Повторить анализ',self.reanalyze),('Экспорт отчёта',self.export),('Excel',self.office_export),('Сохранить оригинал',self.save_original)]:ttk.Button(tools,text=label,command=cmd).pack(side='left',padx=(0,4))
  ttk.Button(tools,text='Настройки ИИ',command=self.ai_settings).pack(side='left',padx=8)
  self.progress=ttk.Progressbar(self.archive,mode='determinate');self.progress.pack(fill='x',pady=(0,8))
  left=ttk.Frame(self.archive);left.pack(fill='both',expand=True);right=self.document
  header=ttk.Frame(right);header.pack(fill='x',pady=(0,8));ttk.Button(header,text='← В архив',command=lambda:self.navigate('archive')).pack(side='left')
  for label,cmd in [('Экспорт',self.export),('Excel',self.office_export),('Сохранить оригинал',self.save_original),('Повторить анализ',self.reanalyze)]:ttk.Button(header,text=label,command=cmd).pack(side='right',padx=2)
  self.archive_count=tk.StringVar(value='Документы');ttk.Label(left,textvariable=self.archive_count,style='Section.TLabel').pack(anchor='w',pady=5)
  lf=ttk.Frame(left);lf.pack(fill='both',expand=True)
  self.list=ttk.Treeview(lf,columns=('name','date','status'),show='headings',selectmode='browse')
  for k,t,w in [('name','Документ',490),('date','Загружен',125),('status','Проверка',270)]:self.list.heading(k,text=t);self.list.column(k,width=w,stretch=k=='name',minwidth=75)
  lv=ttk.Scrollbar(lf,orient='vertical',command=self.list.yview);lh=ttk.Scrollbar(lf,orient='horizontal',command=self.list.xview);self.list.configure(yscrollcommand=lv.set,xscrollcommand=lh.set);lf.rowconfigure(0,weight=1);lf.columnconfigure(0,weight=1);self.list.grid(row=0,column=0,sticky='nsew');lv.grid(row=0,column=1,sticky='ns');lh.grid(row=1,column=0,sticky='ew');self.list.bind('<<TreeviewSelect>>',self.show);self.list.bind('<Double-1>',self.open_selected);self.list.bind('<Return>',self.open_selected)
  ttk.Button(left,text='Открыть документ',command=self.open_selected,style='Accent.TButton').pack(fill='x',pady=(8,2))
  ttk.Button(left,text='Связанные документы',command=self.reconciliation).pack(fill='x',pady=(8,2));ttk.Button(left,text='Удалить документ',command=self.delete).pack(fill='x',pady=2)
  ttk.Button(header,text='Журнал агентов',command=lambda:self.agent_center(True)).pack(side='left',padx=8)
  self.tabs=ttk.Notebook(right);self.tabs.pack(fill='both',expand=True)

  card=ttk.Frame(self.tabs,padding=14);self.tabs.add(card,text='Документ')
  self.card_title=tk.StringVar(value='Выберите документ слева')
  ttk.Label(card,textvariable=self.card_title,style='Title.TLabel',wraplength=900).pack(anchor='w',pady=(0,6))
  self.card_meta=tk.StringVar(value='')
  ttk.Label(card,textvariable=self.card_meta,wraplength=900).pack(anchor='w',pady=(0,12))
  self.metric_strip=ttk.Frame(card);self.metric_strip.pack(fill='x',pady=(0,12))
  self.card_section=tk.StringVar(value='Данные документа')
  ttk.Label(card,textvariable=self.card_section,style='Section.TLabel').pack(anchor='w',pady=(0,7))
  from finagent.ui.split_ui import SplitPreview
  self.card_pane=ttk.Panedwindow(card,orient='horizontal');self.card_pane.pack(fill='both',expand=True)
  self.split_preview=SplitPreview(self.card_pane,self)
  card_frame=ttk.Frame(self.card_pane);self.card_pane.add(card_frame,weight=3)
  self.split_visible=False
  self.split_label=tk.StringVar(value='Оригинал рядом')
  self.card_table=ttk.Treeview(card_frame,show='headings',selectmode='browse')
  card_v=ttk.Scrollbar(card_frame,orient='vertical',command=self.card_table.yview)
  card_h=ttk.Scrollbar(card_frame,orient='horizontal',command=self.card_table.xview)
  self.card_table.configure(yscrollcommand=card_v.set,xscrollcommand=card_h.set)
  card_frame.columnconfigure(0,weight=1);card_frame.rowconfigure(0,weight=1)
  self.card_table.grid(row=0,column=0,sticky='nsew');card_v.grid(row=0,column=1,sticky='ns');card_h.grid(row=1,column=0,sticky='ew')
  self.card_table.bind('<Double-1>',self.card_detail)
  self.card_notice=tk.StringVar(value='Значения OCR не проверены. Двойной щелчок — источник строки.')
  ttk.Label(card,textvariable=self.card_notice,wraplength=900).pack(anchor='w',pady=8)
  actions=ttk.Frame(card);actions.pack(fill='x')
  ttk.Button(actions,width=16,textvariable=self.split_label,command=self.toggle_split).pack(side='left',padx=(0,8))
  ttk.Button(actions,text='Оригинал',width=10,command=lambda:self.tabs.select(self.preview_tab)).pack(side='left',padx=(0,8))
  ttk.Button(actions,text='Проверки',width=10,command=lambda:self.tabs.select(self.checks_tab)).pack(side='left')
  ttk.Button(actions,text='Ручная сверка',width=15,command=self.review).pack(side='left',padx=8)
  overview=ttk.Frame(self.tabs,padding=14);self.tabs.add(overview,text='Сводка');self.summary=tk.Text(overview,wrap='word',font=('Helvetica',12),height=13);self.summary.pack(fill='both',expand=True)
  structured=ttk.Frame(self.tabs,padding=10);self.tabs.add(structured,text='Таблица')
  ttk.Label(structured,text='Финансовая отчётность — строки по кодам и годам',style='Section.TLabel').pack(anchor='w',pady=(0,8))
  self.structured_hint=tk.StringVar(value='Выберите документ. Значения из OCR требуют проверки.')
  ttk.Label(structured,textvariable=self.structured_hint,wraplength=950).pack(anchor='w',pady=(0,8))
  sf=ttk.Frame(structured);sf.pack(fill='both',expand=True)
  self.structured_tree=ttk.Treeview(sf,show='headings',selectmode='browse')
  sv=ttk.Scrollbar(sf,orient='vertical',command=self.structured_tree.yview)
  sh=ttk.Scrollbar(sf,orient='horizontal',command=self.structured_tree.xview)
  self.structured_tree.configure(yscrollcommand=sv.set,xscrollcommand=sh.set)
  sf.columnconfigure(0,weight=1);sf.rowconfigure(0,weight=1)
  self.structured_tree.grid(row=0,column=0,sticky='nsew');sv.grid(row=0,column=1,sticky='ns');sh.grid(row=1,column=0,sticky='ew')
  self.structured_tree.bind('<Double-1>',self.structured_detail)
  ttk.Label(structured,text='Двойной щелчок по строке — исходные ячейки и источник. Прочерки не заменяются нулями.').pack(anchor='w',pady=7)
  preview=ttk.Frame(self.tabs,padding=10);self.tabs.add(preview,text='Оригинал');self.preview_tab=preview
  toolbar=ttk.Frame(preview);toolbar.pack(fill='x',pady=(0,6))
  ttk.Label(toolbar,text='Оригинал • прокрутка').pack(side='left')
  ttk.Button(toolbar,text='Увеличить +',command=lambda:self.preview_zoom(1.25)).pack(side='right',padx=3)
  ttk.Button(toolbar,text='Уменьшить −',command=lambda:self.preview_zoom(.8)).pack(side='right',padx=3)
  self.preview_canvas=tk.Canvas(preview,background='#e8ebef',highlightthickness=0)
  pv=ttk.Scrollbar(preview,orient='vertical',command=self.preview_canvas.yview)
  ph=ttk.Scrollbar(preview,orient='horizontal',command=self.preview_canvas.xview)
  self.preview_canvas.configure(yscrollcommand=pv.set,xscrollcommand=ph.set)
  ph.pack(side='bottom',fill='x')
  pv.pack(side='right',fill='y')
  self.preview_canvas.pack(side='left',fill='both',expand=True)

  self.preview_canvas.bind('<Shift-MouseWheel>',lambda e:self.preview_canvas.xview_scroll(-1 if e.delta>0 else 1,'units'))
  self.preview_canvas.bind('<MouseWheel>',lambda e:self.preview_canvas.yview_scroll(-1 if e.delta>0 else 1,'units'))
  self.preview_canvas.bind('<Button-4>',lambda e:self.preview_canvas.yview_scroll(-3,'units'))
  self.preview_canvas.bind('<Button-5>',lambda e:self.preview_canvas.yview_scroll(3,'units'))
  self.preview_images=[];self.preview_pages=[];self.preview_scale=1.0
  self.preview_canvas.create_text(250,90,text='Выберите документ',tags='placeholder')
  self.tabs.bind('<<NotebookTabChanged>>',self.on_tab_changed,add='+')
  self.preview_canvas.bind('<Configure>',self.on_preview_resize,add='+')
  self._preview_redraw_job=None
  tab=ttk.Frame(self.tabs,padding=8);self.tabs.add(tab,text='OCR-показатели');self.tabs.hide(tab)
  self.indicators=ttk.Treeview(tab,columns=('code','name','period','value','source'),show='headings')
  for k,t,w in [('code','Код',65),('name','Показатель',280),('period','Период',90),('value','Значение',110),('source','Источник',95)]:self.indicators.heading(k,text=t);self.indicators.column(k,width=w,stretch=k=='name')
  self.indicators.pack(fill='both',expand=True)
  ttk.Label(tab,text='Значения из OCR требуют сверки с оригиналом. Пустые строки не подменяются выдуманными числами.').pack(anchor='w',pady=6)
  ttab=ttk.Frame(self.tabs,padding=8);self.tabs.add(ttab,text='Исходные OCR-таблицы');self.tabs.hide(ttab)
  self.table_tree=ttk.Treeview(ttab,columns=('page','source','rows'),show='headings',height=6)
  for k,t in [('page','Страница'),('source','Источник'),('rows','Строк')]:self.table_tree.heading(k,text=t)
  self.table_tree.pack(fill='x');self.table_tree.bind('<<TreeviewSelect>>',self.show_table)
  controls=ttk.Frame(ttab);controls.pack(fill='x',pady=(8,5))
  ttk.Label(controls,text='Ячейки выбранной таблицы • двойной щелчок — подробности').pack(side='left')
  ttk.Button(controls,text='Экспорт таблицы CSV',command=self.export_table).pack(side='right')
  table_frame=ttk.Frame(ttab);table_frame.pack(fill='both',expand=True)
  self.table_grid=ttk.Treeview(table_frame,show='headings',selectmode='browse')
  vscroll=ttk.Scrollbar(table_frame,orient='vertical',command=self.table_grid.yview)
  hscroll=ttk.Scrollbar(table_frame,orient='horizontal',command=self.table_grid.xview)
  self.table_grid.configure(yscrollcommand=vscroll.set,xscrollcommand=hscroll.set)
  table_frame.rowconfigure(0,weight=1);table_frame.columnconfigure(0,weight=1)
  self.table_grid.grid(row=0,column=0,sticky='nsew');vscroll.grid(row=0,column=1,sticky='ns');hscroll.grid(row=1,column=0,sticky='ew')
  self.table_grid.bind('<Double-1>',self.show_cell_detail)
  self.table_info=tk.StringVar(value='Выберите таблицу выше. Значения OCR необходимо сверять с оригиналом.')
  ttk.Label(ttab,textvariable=self.table_info,wraplength=900).pack(fill='x',pady=(6,0))
  detail=ttk.Frame(self.tabs,padding=10);self.tabs.add(detail,text='Реквизиты')
  self.detail_text=tk.Text(detail,wrap='word',font=('Menlo',11));self.detail_text.pack(fill='both',expand=True)
  obligations_tab=ttk.Frame(self.tabs,padding=10);self.tabs.add(obligations_tab,text='Обязательства')
  self.obligations_text=tk.Text(obligations_tab,wrap='word',font=('Helvetica',12));self.obligations_text.pack(fill='both',expand=True)
  checks=ttk.Frame(self.tabs,padding=10);self.tabs.add(checks,text='Проверки');self.checks_tab=checks;self.check_text=tk.Text(checks,wrap='word',font=('Helvetica',12));self.check_text.pack(fill='both',expand=True)
  raw=ttk.Frame(self.tabs,padding=10);self.tabs.add(raw,text='Текст');self.raw=tk.Text(raw,wrap='word',font=('Menlo',10));self.raw.pack(fill='both',expand=True)
  ttk.Label(self.workspace,textvariable=self.status,anchor='w',padding=7).pack(side='bottom',fill='x')
  self.preview_error=''
  apply_theme(self)
  self.navigate('home')
 def ai_settings(self):
  win=tk.Toplevel(self);win.title('Настройки ИИ');win.transient(self)
  f=ttk.Frame(win,padding=20);f.pack(fill='both',expand=True)
  ttk.Checkbutton(f,text='Использовать локальную модель Ollama',variable=self.use_llm).pack(anchor='w')
  ttk.Label(f,text='Название установленной модели').pack(anchor='w',pady=(12,4))
  ttk.Entry(f,textvariable=self.model,width=32).pack(fill='x')
  ttk.Button(f,text='Готово',command=win.destroy).pack(anchor='e',pady=(12,0))
 def toggle_split(self):
  if self.split_visible:
   self.card_pane.forget(self.split_preview);self.split_visible=False;self.split_label.set('Оригинал рядом')
  else:
   self.card_pane.insert(0,self.split_preview,weight=2);self.split_visible=True;self.split_label.set('Скрыть оригинал');self.update_idletasks();self.card_pane.sashpos(0,int(self.card_pane.winfo_width()*.43));self.split_preview.schedule()
 def navigate(self,page):
  self.home.pack_forget();self.archive.pack_forget();self.document.pack_forget()
  self.sidebar.pack_forget()
  if page!='document':self.sidebar.pack(side='left',fill='y',before=self.workspace)
  self.page=page
  ({'home':self.home,'archive':self.archive,'document':self.document}[page]).pack(fill='both',expand=True,before=self.workspace.winfo_children()[-1])
  for name in ('Главная','Документы'):self.nav_buttons[name].configure(style='NavSelected.TButton' if name==('Главная' if page=='home' else 'Документы') else 'Nav.TButton')
  if page=='home':
   from finagent.ui.office_ui import update_dashboard
   update_dashboard(self)
 def open_selected(self,event=None):
  if not self.list.selection():return
  self.show()
  if self.split_visible:self.toggle_split()
  self.navigate('document');self.tabs.select(0)
 def toggle_theme(self):
  from finagent.ui.office_ui import apply_theme
  self.theme_dark=not self.theme_dark;apply_theme(self)
  from finagent.ui.office_ui import update_dashboard
  update_dashboard(self)
 def open_recent(self,event=None):
  sel=self.recent.selection()
  if not sel:return
  self.query.set('');self.reset_filters();self.navigate('archive')
  if self.list.exists(sel[0]):self.list.selection_set(sel[0]);self.list.see(sel[0]);self.open_selected()
 def add_from_home(self):
  self.navigate('archive');self.add()
 def put(self,w,s):w.configure(state='normal');w.delete('1.0','end');w.insert('1.0',s);w.configure(state='disabled')
 def refresh(self):
  for item in self.list.get_children():self.list.delete(item)
  from finagent.services.office import info,filter_rows
  self.visible_rows=filter_rows(search_v3(self.db,self.query.get()),*(v.get().strip() for v in self.filters))
  from finagent.ui.professional_ui import sort_tree
  for k in ('name','date','status'):self.list.heading(k,command=lambda k=k:sort_tree(self.list,k))
  for r in self.visible_rows:
   a,kind,org,status=info(r);self.list.insert('','end',iid=str(r['id']),values=(kind+' — '+org if org else r['filename'],r['created_at'][:10],status),tags=({'Есть расхождения':'issue','Требует сверки':'review'}.get(status,'passed'),))
  from finagent.ui.office_ui import update_dashboard
  self.archive_count.set(f'Документы • {len(self.visible_rows)}');update_dashboard(self)
  if self.current and self.list.exists(str(self.current)):self.list.selection_set(str(self.current))
  else:
   from finagent.ui.professional_ui import render
   render(self,[])
   self.current=None;self.card_title.set('Выберите документ в архиве');self.card_meta.set('');self.card_notice.set('');self.structured_hint.set('Выберите документ')
   for tree in (self.card_table,self.structured_tree,self.indicators,self.table_tree):tree.delete(*tree.get_children())
   self.clear_table_grid();self.tables=[];self.card_records=[];self.structured_records=[]
   for widget in (self.summary,self.check_text,self.detail_text,self.obligations_text,self.raw):self.put(widget,'')
   self.preview_pages=[];self.preview_images=[];self.preview_error='';self.preview_canvas.delete('all');self.split_preview.reset()
 def reset_filters(self):
  for v in self.filters:v.set('')
  self.refresh()
 def review(self):
  from finagent.ui.review_ui import open_review
  open_review(self)
 def reconciliation(self):
  from finagent.ui.reconciliation_ui import open_reconciliation
  open_reconciliation(self)
 def agent_center(self, document=False):
  from finagent.ui.monitor_ui import open_monitor
  open_monitor(self,DB,self.current if document else None, initial="agents")
 def monitor(self):
  from finagent.ui.monitor_ui import open_monitor
  open_monitor(self,DB)
 def assistant(self):
  from finagent.ui.assistant_ui import open_assistant
  open_assistant(self,DB)
 def analytics(self):
  from finagent.services.office import statistics
  rows=search_v3(self.db,'');types,statuses=statistics(rows)
  win=tk.Toplevel(self);win.title('Аналитика архива');win.geometry('650x500')
  ttk.Label(win,text=f'Документов в базе: {len(rows)}',style='Title.TLabel').pack(pady=12)
  for title,counts in [('Типы документов',types),('Результаты автоматических проверок',statuses)]:
   ttk.Label(win,text=title,style='Section.TLabel').pack(anchor='w',padx=15,pady=8)
   for name,count in counts.most_common():
    line=ttk.Frame(win);line.pack(fill='x',padx=15,pady=3)
    ttk.Label(line,text=f'{name}: {count}',width=42).pack(side='left')
    ttk.Progressbar(line,maximum=max(1,len(rows)),value=count).pack(side='left',fill='x',expand=True)
  ttk.Label(win,text='Автоматические проверки не подтверждают подлинность.',wraplength=600).pack(pady=12)
 def office_export(self):
  from finagent.services.office import export_xlsx
  p=filedialog.asksaveasfilename(defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')])
  if p:
   try:export_xlsx(p,self.visible_rows);messagebox.showinfo('Экспорт','Сохранены документы текущей выборки.')
   except Exception as e:messagebox.showerror('Экспорт',str(e))
 def show(self,event=None):
  sel=self.list.selection()
  if not sel:return
  self.current=int(sel[0]);d=get_document(self.db,self.current);a=json.loads(d['analysis']);self.active_text=d['extracted_text']
  facts='\n'.join(f'{k}: {", ".join(map(str,v))}' for k,v in a.get('facts',{}).items())
  self.put(self.summary,f'ДОКУМЕНТ: {d["filename"]}\nТИП: {a.get("type","Не определён")}\nСТАТУС: {a.get("status","")}\n\nРЕКВИЗИТЫ\n{facts or "Не обнаружены"}\n\nНАЙДЕНО: {len(a.get("indicators",[]))} финансовых значений; {len(a.get("tables",[]))} таблиц; {len(a.get("findings",[]))} замечаний\n\nЗАКЛЮЧЕНИЕ LLM\n{a.get("llm") or "Отключено"}')
  for i in self.indicators.get_children():self.indicators.delete(i)
  for r in sorted(a.get('indicators',[]),key=lambda x:(x['code'],x['period'])):self.indicators.insert('','end',values=(r['code'],r['name'],r['period'],r['value'],r.get('source','')))
  for i in self.table_tree.get_children():self.table_tree.delete(i)
  self.tables=a.get('tables',[])
  for i,t in enumerate(self.tables):self.table_tree.insert('','end',iid=str(i),values=(t.get('page'),t.get('source'),len(t.get('rows',[]))))
  self.clear_table_grid()
  self.populate_structured(a)
  self.populate_card(d,a)
  self.populate_preview(d)
  self.split_preview.reset()
  checklines=[f'{"✓" if c["ok"] else "⚠"} {c["name"]}, {c["period"]}: ожидалось {c["expected"]}, получено {c["actual"]}' for c in a.get('checks',[])]
  checklines += [f'{f["severity"]}: {f["message"]}' for f in a.get('findings',[])]
  self.put(self.check_text,'\n\n'.join(checklines) if checklines else 'Проверяемые соотношения не найдены. Это НЕ означает, что документ достоверен.')
  field_lines=['РЕКВИЗИТЫ И ИЗВЛЕЧЁННЫЕ ПОЛЯ (проверяйте оригинал)']
  field_lines += [f"{f['field']}: {f['value']}\n  Источник: {f.get('evidence','')}" for f in a.get('fields',[])]
  field_lines += ['\nТОВАРЫ И УСЛУГИ']
  field_lines += [f"{i.get('name','')} | Кол-во: {i['quantity']} | Цена: {i['price']} | Сумма: {i['amount']} | Таблица {i['table']+1}, строка {i['row']}" for i in a.get('line_items',[])]
  self.put(self.detail_text,'\n\n'.join(field_lines))
  self.put(self.obligations_text,'\n\n'.join(f"{n+1}. {o['text']}\nДаты: {', '.join(o.get('dates',[]))} | Суммы-кандидаты: {', '.join(o.get('amounts',[]))}" for n,o in enumerate(a.get('obligations',[]))) or 'Кандидаты обязательств не найдены. Это не юридическое заключение.')
  self.put(self.raw,d['extracted_text'])
 def resolve_periods(self,periods,text,analysis):
  return periods
 def populate_card(self,d,a):
  import re
  from collections import defaultdict
  from finagent.processing.document_layout import CODES
  self.card_table.delete(*self.card_table.get_children())
  self.card_records=[]
  from finagent.ui.professional_ui import metrics,render,sort_tree
  facts=a.get('facts',{})
  org=next((str(v[0]) for k,v in facts.items() if 'организац' in k.lower() and isinstance(v,list) and v), '')
  kind=a.get('type','Документ')
  self.card_title.set((kind+' — '+org) if org else kind)
  self.card_section.set('Финансовые показатели' if kind in ('Бухгалтерский баланс','Отчёт о финансовых результатах','Отчет о финансовых результатах') else 'Реквизиты и содержание')
  if kind not in ('Бухгалтерский баланс','Отчёт о финансовых результатах','Отчет о финансовых результатах'):
   from finagent.ui.card_data import document_rows
   render(self,metrics(a))
   rows=document_rows(a)
   self.card_table.configure(columns=('section','field','value'))
   for key,label,width in [('section','Раздел',100),('field','Поле',145),('value','Значение',220)]:
    self.card_table.heading(key,text=label);self.card_table.column(key,width=width,minwidth=160 if key=='value' else 90,stretch=key=='value',anchor='w')
   for i,(section,name,value,evidence) in enumerate(rows):
    self.card_records.append({'name':name,'display_value':value,'evidence':evidence})
    self.card_table.insert('','end',iid=str(i),values=(section,name,value),tags=('stripe',) if i%2 else ())
   self.card_meta.set(f'Файл: {d["filename"]} • Позиций: {len(a.get("line_items",[]))}')
   self.card_notice.set('Двойной щелчок — полное значение. Сверьте с оригиналом.' if rows else 'Данные не извлечены. Проверьте оригинал и исходный текст.')
   return
  periods=[];by_code={};conflicts=[]
  for group in a.get('normalized_tables',[]):
   for period in group.get('periods',[]):
    if period not in periods:periods.append(period)
   for r in group.get('items',[]):
    code=r.get('code','');entry=by_code.setdefault(code,{'row':r,'values':{}})
    for period,val in r.get('periods',{}).items():
     if val is None:continue
     if period in entry['values'] and entry['values'][period]!=val:
      conflicts.append((code,period))
     else:entry['values'][period]=val

  if not by_code:
   for r in a.get('indicators',[]):
    code=str(r.get('code',''));period=str(r.get('period',''))
    entry=by_code.setdefault(code,{'row':{'code':code,'name':r.get('name',CODES.get(code,code)),'raw_cells':[], 'page':'?', 'source':r.get('source','')},'values':{}})
    if period not in periods:periods.append(period)
    entry['values'].setdefault(period,r.get('value'))
  resolved=self.resolve_periods(periods,d['extracted_text'],a)
  if resolved!=periods:
   for entry in by_code.values():
    entry['values']={resolved[periods.index(k)] if k in periods else k:v for k,v in entry['values'].items()}
  periods=resolved
  render(self,metrics(a,periods,{k:v['values'] for k,v in by_code.items()}))
  columns=['code','name']+[f'p{i}' for i in range(len(periods))]
  self.card_table.configure(columns=columns)
  for key,title,width in [('code','Код',75),('name','Наименование показателя',430)]+[(f'p{i}',p,135) for i,p in enumerate(periods)]:
   self.card_table.heading(key,text=title,command=lambda k=key:sort_tree(self.card_table,k,k.startswith('p')))
   self.card_table.column(key,width=width,minwidth=250 if key=='name' else 70,stretch=key=='name',anchor='e' if key.startswith('p') else 'w')
  for code,entry in by_code.items():
   r=entry['row']; vals=[code,r.get('name',CODES.get(code,code))]+[self.display_number(entry['values'].get(p)) for p in periods]
   idx=len(self.card_records);self.card_records.append(r)
   self.card_table.insert('','end',iid=str(idx),values=vals,tags=(('stripe',) if idx%2 else ())+ (('total',) if code in ('1600','1700','2100','2200','2300','2400') else ()))
  self.card_table.tag_configure('stripe',background='#26374b' if self.theme_dark else '#eef3f8')
  self.card_meta.set(f'Файл: {d["filename"]}   •   Показателей: {len(by_code)}   •   Периоды: {", ".join(periods) or "не определены"}')
  notices=[]
  if conflicts:notices.append(f'Обнаружено {len(conflicts)} противоречий между OCR-источниками; требуется сверка.')
  if any(p.startswith('Период') for p in periods):notices.append('Годы не определены надёжно — сверяйте с оригиналом.')
  if not by_code:notices.append('Финансовая таблица не восстановлена. Откройте оригинал и OCR.')
  self.card_notice.set(' '.join(notices) or 'Значения получены автоматически и требуют сверки с оригиналом. Двойной щелчок — подробности.')
 def card_detail(self,event=None):
  selected=self.card_table.selection()
  if not selected:return
  r=self.card_records[int(selected[0])]
  if 'display_value' in r:
   messagebox.showinfo(r['name'],r['display_value']+'\n\n'+r['evidence']);return
  messagebox.showinfo('Происхождение данных',f"{r.get('name','')} ({r.get('code','')})\nСтраница: {r.get('page','?')}\nИсточник: {r.get('source','OCR')}\nИсходные ячейки: "+' | '.join(map(str,r.get('raw_cells',[])))+'\n\nСверьте значения с оригиналом.')
 def populate_structured(self,a):
  self.structured_tree.delete(*self.structured_tree.get_children())
  self.structured_records=[]
  groups=a.get('normalized_tables',[])
  if not groups:
   self.structured_hint.set('Не удалось восстановить структуру автоматически. Откройте «Документ» или «Оригинал» для сверки.')
   self.structured_tree.configure(columns=())
   return
  periods=[]
  for g in groups:
   for y in g['periods']:
    if y not in periods:periods.append(y)
  resolved=self.resolve_periods(periods,self.active_text,a)
  if resolved!=periods:
   for g in groups:
    for r in g['items']:
     r['periods']={resolved[periods.index(k)] if k in periods else k:v for k,v in r['periods'].items()}
  periods=resolved
  cols=['section','code','name']+[f'y{i}' for i in range(len(periods))]
  self.structured_tree.configure(columns=cols)
  headings=['Раздел','Код','Показатель']+periods
  for key,label in zip(cols,headings):
   self.structured_tree.heading(key,text=label)
   self.structured_tree.column(key,width=95 if key=='section' else 65 if key=='code' else 390 if key=='name' else 120,
                               minwidth=60,stretch=key=='name',anchor='e' if key.startswith('y') else 'w')
  seen=set()
  for g in groups:
   for r in g['items']:
    if r['code'] in seen:continue
    seen.add(r['code']);self.structured_records.append(r)
    vals=[r['section'],r['code'],r['name']]+[self.display_number(r['periods'].get(y)) for y in periods]
    self.structured_tree.insert('','end',iid=str(len(self.structured_records)-1),values=vals)
  self.structured_hint.set(f'Найдено строк: {len(self.structured_records)}. Периоды: {", ".join(periods)}. Источник: OCR / таблица; данные не подтверждены.')
 def display_number(self,v):
  if v is None:return '—'
  try:
   from decimal import Decimal
   d=Decimal(str(v));return f'{int(d):,}'.replace(',',' ') if d==int(d) else str(d)
  except Exception:return str(v)
 def structured_detail(self,event=None):
  sel=self.structured_tree.selection()
  if not sel:return
  r=self.structured_records[int(sel[0])]
  messagebox.showinfo('Источник значения',f"{r['name']} ({r['code']})\nСтраница: {r['page']}\nТаблица: {r['table_index']+1}, строка: {r['row_index']+1}\n\nИсходные OCR-ячейки:\n"+' | '.join(r['raw_cells'])+'\n\nЗначения требуют сверки с оригиналом.')
 def on_tab_changed(self,event=None):
  if self.tabs.select()==str(self.preview_tab):
   self.schedule_preview_redraw()
 def on_preview_resize(self,event=None):
  if self.tabs.select()==str(self.preview_tab):
   self.schedule_preview_redraw()
 def schedule_preview_redraw(self):
  if self._preview_redraw_job is not None:
   self.after_cancel(self._preview_redraw_job)
  self._preview_redraw_job=self.after(100,self.render_preview)
 def preview_zoom(self,factor):
  self.preview_scale=max(.25,min(3.0,self.preview_scale*factor))
  self.schedule_preview_redraw()
 def render_preview(self):
  self._preview_redraw_job=None
  canvas=self.preview_canvas
  canvas.delete('all')
  self.preview_images=[]
  if self.preview_error:
   canvas.create_text(20,20,anchor='nw',width=max(200,canvas.winfo_width()-40),
                      text='Не удалось открыть оригинал: '+self.preview_error,fill='#a02c2c')
   return
  if not self.preview_pages:
   canvas.create_text(20,20,anchor='nw',text='Предпросмотр для этого формата недоступен.')
   return


  if canvas.winfo_width()<100:
   if self.tabs.select()==str(self.preview_tab):
    self._preview_redraw_job=self.after(200,self.render_preview)
   return
  from PIL import ImageTk,Image
  y=12
  max_width=0
  try:
   for idx,img in enumerate(self.preview_pages):
    width=max(1,int(img.width*self.preview_scale))
    height=max(1,int(img.height*self.preview_scale))
    if width>2400:
     ratio=2400/width;width=2400;height=max(1,int(height*ratio))
    resized=img.resize((width,height),Image.Resampling.LANCZOS)
    photo=ImageTk.PhotoImage(resized,master=self)
    self.preview_images.append(photo)
    canvas.create_image(12,y,anchor='nw',image=photo)
    canvas.create_text(16,y+height+10,anchor='nw',text=f'Страница {idx+1}')
    y+=height+40
    max_width=max(max_width,width)
   canvas.configure(scrollregion=(0,0,max_width+35,y+20))
  except Exception as e:
   self.preview_error=str(e)
   canvas.delete('all')
   canvas.create_text(20,20,anchor='nw',text='Ошибка отображения: '+self.preview_error,fill='#a02c2c')
 def populate_preview(self,d):
  self.preview_pages=[]
  self.preview_images=[]
  self.preview_error=''
  self.preview_scale=1.0
  ext=Path(d['filename']).suffix.lower()
  try:
   from PIL import Image,ImageOps,ImageSequence
   import io
   original=bytes(d['original'] or b'')
   if not original:
    raise ValueError('Файл отсутствует в базе данных (пустой оригинал)')
   if ext in ('.png','.jpg','.jpeg','.bmp','.tif','.tiff','.webp'):
    with Image.open(io.BytesIO(original)) as im:
     self.preview_pages=[ImageOps.exif_transpose(frame.copy()).convert('RGB') for frame in ImageSequence.Iterator(im)]
   elif ext=='.pdf':
    import fitz
    pdf=fitz.open(stream=original,filetype='pdf')
    try:
     for page in pdf:
      pix=page.get_pixmap(matrix=fitz.Matrix(1.3,1.3),alpha=False)
      self.preview_pages.append(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
    finally:
     pdf.close()
   else:
    self.preview_error='Формат '+ext+' не поддерживает визуальный просмотр.'
   if self.preview_pages:
    self.preview_scale=min(1.0, max(250,self.preview_canvas.winfo_width()-36)/max(im.width for im in self.preview_pages))
  except Exception as e:
   self.preview_error=str(e)
  self.schedule_preview_redraw()
 def clear_table_grid(self):
  self.table_grid.delete(*self.table_grid.get_children())
  self.table_grid.configure(columns=())
  self.table_info.set('Выберите таблицу выше. Значения OCR необходимо сверять с оригиналом.')
 def show_table(self,event=None):
  sel=self.table_tree.selection()
  if not sel:return
  t=self.tables[int(sel[0])]
  rows=t.get('rows',[])
  self.table_grid.delete(*self.table_grid.get_children())
  count=max((len(r) for r in rows),default=0)
  if not count:self.clear_table_grid();self.table_info.set('Таблица пуста.');return
  columns=[f'c{i}' for i in range(count)]
  self.table_grid.configure(columns=columns)


  for i,key in enumerate(columns):
   self.table_grid.heading(key,text=f'Столбец {i+1}')
   self.table_grid.column(key,width=290 if i==0 else 145,minwidth=95,stretch=False,anchor='w' if i==0 else 'e')
  for i,row in enumerate(rows):
   values=[str(v) if v is not None else '' for v in row]
   values+=['']*(count-len(values))
   self.table_grid.insert('','end',iid=str(i),values=values,tags=('alternate',) if i%2 else ())
  self.table_grid.tag_configure('alternate',background='#26374b' if self.theme_dark else '#eef3f8')
  self.table_info.set(f'Страница: {t.get("page","?")} • строк: {len(rows)} • столбцов: {count} • источник: {t.get("source","?")}. Данные не исправлены автоматически.')
 def show_cell_detail(self,event=None):
  sel=self.table_grid.selection()
  if not sel:return
  table_sel=self.table_tree.selection()
  if not table_sel:return
  row=self.tables[int(table_sel[0])].get('rows',[])[int(sel[0])]
  messagebox.showinfo('Распознанная строка', '\n'.join(f'Столбец {i+1}: {value}' for i,value in enumerate(row)))
 def export_table(self):
  import csv
  sel=self.table_tree.selection()
  if not sel:messagebox.showinfo('Экспорт','Сначала выберите таблицу.');return
  rows=self.tables[int(sel[0])].get('rows',[])
  path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
  if not path:return
  with open(path,'w',newline='',encoding='utf-8-sig') as f:
   writer=csv.writer(f,delimiter=';');writer.writerows(rows)
 def add(self):
  pats=' '.join('*'+x for x in sorted(SUPPORTED));files=filedialog.askopenfilenames(filetypes=[('Финансовые документы',pats),('Все файлы','*.*')]);
  if files:self.run([(Path(p).name,Path(p)) for p in files])
 def run(self,items,force=False):
  if self.busy:return
  self.busy=True;self.progress.configure(maximum=len(items),value=0)
  self.status.set('Обработка документов...');use=self.use_llm.get();model=self.model.get()
  def worker():
   from finagent.services.office import duplicate
   from finagent.services.monitoring import active,stage,record
   import time
   results=[];errors=[];skipped=0
   for index,(name,src) in enumerate(items,1):
    trace=[];token=active.set(trace);started=time.perf_counter();outcome="error";docid=None
    try:
     data=src.read_bytes() if isinstance(src,Path) else src
     if not force:
      db=db_connect(DB)
      try:exists=duplicate(db,data)
      finally:db.close()
      if exists:skipped+=1;outcome="duplicate";continue
     with stage("Извлечение текста / OCR"): text=extract_text(name,data)
     a=analyze_v3(name,data,text,use_llm=use,model=model)
     db=db_connect(DB)
     try:
      with stage("Сохранение"): docid,_=save_v3(db,name,data,text,a)
     finally:db.close()
     results.append(docid);outcome="ok"
    except Exception as e:errors.append(f'{name}: {e}')
    finally:
     active.reset(token)
     try:record(DB,name,outcome,trace,time.perf_counter()-started,docid)
     except Exception as e:errors.append(f'Журнал {name}: {e}')
     self.messages.put(('progress',index,len(items)))
   self.messages.put(('done',results,errors,skipped))
  threading.Thread(target=worker,daemon=True).start()
 def poll(self):
  try:
   while True:
    msg=self.messages.get_nowait()
    if msg[0]=='progress':
     self.progress.configure(value=msg[1]);self.status.set(f'Обработано {msg[1]} из {msg[2]}');continue
    _,results,errors,skipped=msg;self.busy=False;self.refresh()
    if results and self.list.exists(str(results[-1])):self.list.selection_set(str(results[-1]));self.show()
    self.status.set(f'Обработано: {len(results)} • ошибок: {len(errors)} • дубликатов: {skipped}')
    if errors:messagebox.showwarning('Ошибка обработки','\n'.join(errors[:8]))
  except queue.Empty:pass
  self.after(150,self.poll)
 def reanalyze(self):
  if not self.current or self.busy:return
  from finagent.verification.review import history
  doc_id=self.current
  filename=get_document(self.db,doc_id)['filename']
  win=tk.Toplevel(self);win.title('Повторный анализ');win.geometry('560x300')
  ttk.Label(win,text='Выберите действие. Ручные исправления сохраняются.',wraplength=520).pack(pady=12)
  def launch(use_model):
   if self.busy:return
   model=self.model.get().strip() if use_model else None
   if use_model and not model:messagebox.showwarning('Ollama','Укажите модель.');return
   win.destroy();self.busy=True;self.status.set('Обновление анализа...')
   def worker():
    from finagent.verification.refresh_review import refresh
    from finagent.services.monitoring import active,stage,record
    import time
    trace=[];token=active.set(trace);started=time.perf_counter()
    errors=[];results=[]
    try:
     db=db_connect(DB)
     try:
      with stage("Обновление заключения" if model else "Повторная проверка",model=model):refresh(db,doc_id,model)
     finally:db.close()
     results.append(doc_id)
    except Exception as e:errors.append(str(e))
    finally:
     active.reset(token)
     try:record(DB,filename,'error' if errors else 'ok',trace,time.perf_counter()-started,doc_id)
     except Exception as e:errors.append(str(e))
    self.messages.put(('done',results,errors,0))
   threading.Thread(target=worker,daemon=True).start()
  ttk.Button(win,text='Обновить заключение ИИ (Ollama)',command=lambda:launch(True)).pack(fill='x',padx=20,pady=5)
  ttk.Button(win,text='Повторить финансовую проверку',command=lambda:launch(False)).pack(fill='x',padx=20,pady=5)
  def recognize():
   if self.busy:return
   if history(self.db,doc_id):
    messagebox.showinfo('Защита данных','Повторное OCR пока заблокировано для сверенных документов. Используйте обновление заключения или проверку.',parent=win);return
   d=get_document(self.db,doc_id);win.destroy();self.run([(d['filename'],bytes(d['original']))],force=True)
  ttk.Button(win,text='Повторить распознавание оригинала',command=recognize).pack(fill='x',padx=20,pady=5)
  def conclusions():
   w=tk.Toplevel(win);w.title('История заключений ИИ');w.geometry('750x500')
   t=tk.Text(w,wrap='word');t.pack(fill='both',expand=True)
   rows=self.db.execute('SELECT * FROM llm_history WHERE document_id=? ORDER BY id DESC',(doc_id,)).fetchall()
   t.insert('1.0','\n\n'.join(r['created_at']+' · '+r['model']+'\n'+r['conclusion'] for r in rows) or 'Предыдущих заключений нет.');t.configure(state='disabled')
  ttk.Button(win,text='История заключений ИИ',command=conclusions).pack(fill='x',padx=20,pady=5)
 def export(self):
  if not self.current:return
  d=get_document(self.db,self.current);p=filedialog.asksaveasfilename(defaultextension='.txt',filetypes=[('TXT','*.txt')])
  if p:Path(p).write_text(report_text(d),encoding='utf-8')
 def save_original(self):
  if not self.current:return
  d=get_document(self.db,self.current);p=filedialog.asksaveasfilename(initialfile=d['filename'])
  if p:Path(p).write_bytes(d['original'])
 def delete(self):
  if not self.busy and self.current and messagebox.askyesno('Удаление','Удалить документ и все связанные данные?'):
   delete_document(self.db,self.current);self.current=None;self.refresh()
 def close(self):
  if self.busy:messagebox.showinfo('Обработка','Дождитесь окончания обработки.');return
  self.db.close();self.destroy()
if __name__=='__main__':App().mainloop()
