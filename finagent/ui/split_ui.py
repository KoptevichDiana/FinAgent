import tkinter as tk
from tkinter import ttk

class SplitPreview(ttk.Frame):
    def __init__(self,parent,app):
        super().__init__(parent,padding=(0,0,8,0));self.app=app;self.scale=1.;self.fit=True;self.photos=[];self.job=None;self.page=0
        bar=ttk.Frame(self);bar.pack(fill='x')
        ttk.Label(bar,text='Оригинал',style='Section.TLabel').pack(side='left')
        for label,cmd in [('−',lambda:self.zoom(.8)),('+',lambda:self.zoom(1.25)),('По ширине',self.fit_width)]:ttk.Button(bar,text=label,width=10 if label=='По ширине' else 3,command=cmd).pack(side='right')
        nav=ttk.Frame(self);nav.pack(fill='x',pady=4)
        ttk.Button(nav,text='‹',width=3,command=lambda:self.move(-1)).pack(side='left');ttk.Button(nav,text='›',width=3,command=lambda:self.move(1)).pack(side='right')
        self.label=tk.StringVar(value='Нет документа');ttk.Label(nav,textvariable=self.label).pack()
        body=ttk.Frame(self);body.pack(fill='both',expand=True);body.rowconfigure(0,weight=1);body.columnconfigure(0,weight=1)
        self.canvas=tk.Canvas(body,bg='#e8ebef',highlightthickness=0);self.canvas.grid(row=0,column=0,sticky='nsew')
        v=ttk.Scrollbar(body,orient='vertical',command=self.canvas.yview);v.grid(row=0,column=1,sticky='ns');h=ttk.Scrollbar(body,orient='horizontal',command=self.canvas.xview);h.grid(row=1,column=0,sticky='ew');self.canvas.configure(yscrollcommand=v.set,xscrollcommand=h.set)
        self.canvas.bind('<Configure>',lambda e:self.schedule());self.bind('<Map>',lambda e:self.schedule())
        self.canvas.bind('<MouseWheel>',lambda e:self.canvas.yview_scroll(-1 if e.delta>0 else 1,'units'));self.canvas.bind('<Shift-MouseWheel>',lambda e:self.canvas.xview_scroll(-1 if e.delta>0 else 1,'units'))
        self.canvas.bind('<Button-4>',lambda e:self.canvas.yview_scroll(-3,'units'));self.canvas.bind('<Button-5>',lambda e:self.canvas.yview_scroll(3,'units'))
    def reset(self):
        self.page=0;self.fit=True;self.canvas.xview_moveto(0);self.canvas.yview_moveto(0);self.schedule()
    def schedule(self):
        if self.job is not None:self.after_cancel(self.job)
        self.job=self.after(100,self.render)
    def fit_width(self):self.fit=True;self.schedule()
    def zoom(self,factor):self.fit=False;self.scale=max(.1,min(3,self.scale*factor));self.schedule()
    def move(self,delta):
        self.page=max(0,min(len(self.app.preview_pages)-1,self.page+delta));self.canvas.yview_moveto(0);self.canvas.xview_moveto(0);self.schedule()
    def render(self):
        self.job=None;c=self.canvas;c.delete('all');self.photos=[];c.configure(scrollregion=(0,0,0,0))
        pages=self.app.preview_pages
        if not pages:
            self.label.set('Нет изображения');c.create_text(12,12,anchor='nw',width=max(100,c.winfo_width()-24),text=self.app.preview_error or 'Выберите документ');return
        if not c.winfo_ismapped() or c.winfo_width()<40:return
        from PIL import Image,ImageTk
        self.page=min(self.page,len(pages)-1);img=pages[self.page]
        if self.fit:self.scale=min(1.,max(.05,(c.winfo_width()-24)/img.width))
        w=max(1,int(img.width*self.scale));h=max(1,int(img.height*self.scale))
        try:
            photo=ImageTk.PhotoImage(img.resize((w,h),Image.Resampling.LANCZOS),master=c);self.photos=[photo];c.create_image(12,12,anchor='nw',image=photo);c.configure(scrollregion=(0,0,w+24,h+24));self.label.set(f'{self.page+1} / {len(pages)} • {self.scale:.0%}')
        except Exception as e:c.create_text(12,12,anchor='nw',width=max(100,c.winfo_width()-24),text=str(e))
