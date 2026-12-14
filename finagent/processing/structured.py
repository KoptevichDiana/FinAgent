import io, re, json
from pathlib import Path
from decimal import Decimal, InvalidOperation

FORM2 = {'2110':'Выручка','2111':'Выручка от продажи продукции','2112':'Выручка от продажи покупных товаров','2120':'Себестоимость продаж','2121':'Себестоимость проданной продукции','2122':'Себестоимость проданных товаров','2100':'Валовая прибыль (убыток)','2210':'Коммерческие расходы','2220':'Управленческие расходы','2200':'Прибыль (убыток) от продаж','2310':'Доходы от участия в других организациях','2320':'Проценты к получению','2330':'Проценты к уплате','2340':'Прочие доходы','2350':'Прочие расходы','2300':'Прибыль (убыток) до налогообложения','2410':'Налог на прибыль','2411':'Текущий налог на прибыль','2412':'Отложенный налог на прибыль','2460':'Прочее','2400':'Чистая прибыль (убыток)'}
BALANCE = {'1100':'Внеоборотные активы','1200':'Оборотные активы','1600':'Баланс (актив)','1300':'Капитал и резервы','1400':'Долгосрочные обязательства','1500':'Краткосрочные обязательства','1700':'Баланс (пассив)'}

def classify(text):
    t=text.lower()
    if '0710002' in t or 'отчет о финансовых результатах' in t or 'отчёт о финансовых результатах' in t: return 'Отчёт о финансовых результатах'
    if '0710001' in t or 'бухгалтерский баланс' in t: return 'Бухгалтерский баланс'
    if 'универсальный передаточный' in t or re.search(r'\bупд\b',t): return 'УПД'
    if 'товарная накладная' in t or 'торг-12' in t: return 'Накладная'
    if 'кассовый чек' in t or ('фн:' in t and 'фд:' in t): return 'Кассовый чек'
    if 'счет на оплату' in t or 'счёт на оплату' in t: return 'Счёт'
    if 'договор' in t: return 'Договор'
    if 'акт выполненных' in t or 'акт оказанных' in t: return 'Акт'
    return 'Другой финансовый документ'

def metadata(text):
    out={}
    pats={'ИНН':r'(?<!\d)\d{10}(?:\d{2})?(?!\d)', 'КПП':r'(?<!\d)\d{9}(?!\d)', 'ОГРН':r'(?<!\d)\d{13}(?:\d{2})?(?!\d)', 'Дата':r'(?<!\d)\d{2}[./-]\d{2}[./-]\d{4}(?!\d)', 'БИК':r'(?i)\bбик\s*[:№]?\s*(\d{9})', 'ОКПО':r'(?i)\bокпо\s*[:№]?\s*(\d{8,10})'}
    for key,pat in pats.items():
        vals=list(dict.fromkeys(re.findall(pat,text)))
        if vals:out[key]=vals[:100]
    for pat in [r'(?i)(?:общество с ограниченной ответственностью|ооо)\s*[«"]([^»"\n]{2,100})[»"]',r'(?i)организация\s*[:\-]?\s*([^\n]{3,120})']:
        m=re.search(pat,text)
        if m:
            out['Организация']=[m.group(1).strip()];break
    return out

def parse_number(value):
    s=str(value).strip().replace('\u00a0','').replace(' ','').replace('−','-').replace('–','-')
    if not s or s in ('—','-','x','X'):return None
    neg=s.startswith('(') and s.endswith(')')
    s=s.strip('()').replace(',','.')
    if not re.fullmatch(r'-?\d+(?:\.\d+)?',s):return None
    try:return str(-abs(Decimal(s)) if neg else Decimal(s))
    except InvalidOperation:return None

def years_from_text(text):
    yrs=re.findall(r'(?<!\d)20\d{2}(?!\d)',text)
    counts={x:yrs.count(x) for x in set(yrs)}
    ranked=sorted(counts,key=lambda x:(-counts[x],-int(x)))
    if len(ranked)>=2:return sorted(ranked[:2],reverse=True)
    if ranked:return [ranked[0],str(int(ranked[0])-1)]
    return ['текущий','предыдущий']

def structured_rows(text, tables=None):
    years=years_from_text(text)
    records=[]
    names={**FORM2,**BALANCE}
    for table in tables or []:
        for row in table.get('rows',[]):
            cells=[str(c).strip() for c in row]
            matches=[(i,re.search(r'(?<!\d)('+'|'.join(names)+r')(?!\d)',c)) for i,c in enumerate(cells)]
            matches=[(i,m) for i,m in matches if m]
            if not matches:continue
            i,m=matches[0];code=m.group(1)
            values=[parse_number(c) for c in cells[i+1:]]
            values=[v for v in values if v is not None]
            if len(values)<2:continue
            for yr,v in zip(years,values[:2]):records.append({'code':code,'name':names[code],'period':yr,'value':v,'unit':'по документу','source':'table','confidence':'requires_review'})
    for line in text.splitlines():
        m=re.search(r'(?<!\d)('+'|'.join(names)+r')(?!\d)',line)
        if not m:continue
        code=m.group(1)
        tokens=re.findall(r'\(?-?\d[\d\s\u00a0]*(?:[.,]\d+)?\)?',line[m.end():])
        vals=[parse_number(v) for v in tokens];vals=[v for v in vals if v is not None]
        if len(vals)>=2:
            for yr,v in zip(years,vals[:2]):records.append({'code':code,'name':names[code],'period':yr,'value':v,'unit':'по документу','source':'text','confidence':'requires_review'})
    unique={}
    for r in records:
        key=(r['code'],r['period'])
        if key not in unique or (unique[key]['source']=='text' and r['source']=='table'):unique[key]=r
    return list(unique.values())

def extract_tables(filename,data):
    ext=Path(filename).suffix.lower();tables=[]
    if ext=='.csv':
        import csv
        sample=data.decode('utf-8-sig',errors='replace'); 
        try:dialect=csv.Sniffer().sniff(sample[:2048],delimiters=',;\t|')
        except csv.Error:dialect=csv.excel
        tables.append({'page':1,'rows':list(csv.reader(io.StringIO(sample),dialect)),'source':'native_csv'})
    elif ext=='.xlsx':
        from openpyxl import load_workbook
        wb=load_workbook(io.BytesIO(data),read_only=True,data_only=True)
        try:
            for sheet in wb:
                tables.append({'page':sheet.title,'rows':[['' if v is None else str(v) for v in row] for row in sheet.iter_rows(values_only=True)],'source':'native_xlsx'})
        finally:wb.close()
    elif ext=='.docx':
        from docx import Document
        doc=Document(io.BytesIO(data))
        for i,table in enumerate(doc.tables):tables.append({'page':i+1,'rows':[[c.text for c in row.cells] for row in table.rows],'source':'native_docx'})
    elif ext=='.pdf':
        import fitz
        pdf=fitz.open(stream=data,filetype='pdf')
        try:
            for i,page in enumerate(pdf):
                try:
                    for tab in page.find_tables().tables:
                        tables.append({'page':i+1,'rows':tab.extract(),'source':'native_pdf'})
                except Exception:pass
        finally:pdf.close()
    if ext in {'.png','.jpg','.jpeg','.tif','.tiff','.bmp','.pdf'}:
        tables.extend(ocr_grid_tables(filename,data))
    return tables

def ocr_grid_tables(filename,data):
    try:import cv2, numpy as np, pytesseract
    except ImportError:return []
    from PIL import Image,ImageOps
    images=[]
    if Path(filename).suffix.lower()=='.pdf':
        import fitz
        pdf=fitz.open(stream=data,filetype='pdf')
        try:
            for page in pdf:
                pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
                images.append(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
        finally:pdf.close()
    else:images=[ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB')]
    tables=[]
    for page_idx,pil in enumerate(images,1):
        w,h=pil.size
        if w<1400:pil=pil.resize((int(w*1400/w),int(h*1400/w)))
        gray=np.array(pil.convert('L')); bw=cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,31,12)
        horiz=cv2.morphologyEx(bw,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(max(30,gray.shape[1]//24),1)))
        vert=cv2.morphologyEx(bw,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(1,max(20,gray.shape[0]//35))))
        mask=cv2.add(horiz,vert)
        contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        regions=[]
        for c in contours:
            x,y,ww,hh=cv2.boundingRect(c)
            if ww>gray.shape[1]*.35 and hh>gray.shape[0]*.12:regions.append((x,y,ww,hh))
        for x,y,ww,hh in sorted(regions,key=lambda z:z[1])[:8]:
            hm=horiz[y:y+hh,x:x+ww];vm=vert[y:y+hh,x:x+ww]
            ys=np.where((hm>0).sum(axis=1)>ww*.4)[0];xs=np.where((vm>0).sum(axis=0)>hh*.4)[0]
            def groups(arr):
                result=[]
                for v in arr:
                    if not result or v-result[-1][-1]>3:result.append([int(v)])
                    else:result[-1].append(int(v))
                return [int(sum(g)/len(g)) for g in result]
            ys=groups(ys);xs=groups(xs)
            if len(ys)<3 or len(xs)<3 or len(ys)>250 or len(xs)>30:continue
            rows=[]
            for j in range(len(ys)-1):
                if ys[j+1]-ys[j]<12:continue
                row=[]
                for k in range(len(xs)-1):
                    if xs[k+1]-xs[k]<14:row.append('');continue
                    crop=gray[y+ys[j]+3:y+ys[j+1]-3,x+xs[k]+3:x+xs[k+1]-3]
                    if crop.size==0:row.append('');continue
                    mode='--psm 7' if k else '--psm 6'
                    if k >= 3:

                        enlarged=cv2.resize(crop,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
                        val=pytesseract.image_to_string(enlarged,lang='eng',config='--psm 7 -c tessedit_char_whitelist=0123456789(),.- ').strip()
                    else:
                        val=pytesseract.image_to_string(crop,lang='rus+eng',config=mode).strip()
                    row.append(val)
                if any(row):rows.append(row)
            if rows:tables.append({'page':page_idx,'rows':rows,'source':'ocr_grid'})
    return tables

def verify(indicators, doc_type):
    by={(r['code'],r['period']):Decimal(r['value']) for r in indicators}
    findings=[];checks=[]
    equations=[('2100','2110','2120','Валовая прибыль'),('2200','2100','2210','Прибыль от продаж')]
    for yr in set(r['period'] for r in indicators):
        for result,a,b,name in equations:
            if not all((c,yr) in by for c in (result,a,b)):continue
            expected=by[a,yr]-abs(by[b,yr]); actual=by[result,yr]
            ok=abs(expected-actual)<=Decimal('1')
            checks.append({'name':name,'period':yr,'expected':str(expected),'actual':str(actual),'ok':ok})
            if not ok:findings.append({'severity':'Предупреждение','message':f'{name}, {yr}: ожидалось {expected}, извлечено {actual}. Сверьте OCR с оригиналом.'})
        if ('1600',yr) in by and ('1700',yr) in by:
            ok=by['1600',yr]==by['1700',yr]
            checks.append({'name':'Равенство баланса','period':yr,'expected':str(by['1600',yr]),'actual':str(by['1700',yr]),'ok':ok})
            if not ok:findings.append({'severity':'Предупреждение','message':f'Баланс {yr}: актив не равен пассиву; проверьте исходные значения.'})
    return checks,findings
