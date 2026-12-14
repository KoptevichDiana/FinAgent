import re
from finagent.processing.structured import FORM2, parse_number

BALANCE_NAMES={
'1150':'Материальные внеоборотные активы','1170':'Нематериальные, финансовые и другие внеоборотные активы',
'1210':'Запасы','1250':'Денежные средства и денежные эквиваленты','1230':'Финансовые и другие оборотные активы',
'1600':'БАЛАНС — актив','1300':'Капитал и резервы','1410':'Долгосрочные заёмные средства',
'1450':'Другие долгосрочные обязательства','1510':'Краткосрочные заёмные средства',
'1520':'Кредиторская задолженность','1550':'Другие краткосрочные обязательства',
'1700':'БАЛАНС — пассив','1100':'Внеоборотные активы','1200':'Оборотные активы',
'1400':'Долгосрочные обязательства','1500':'Краткосрочные обязательства'}
CODES={**FORM2,**BALANCE_NAMES}
CODE_RE=re.compile(r'(?<!\d)('+ '|'.join(sorted(CODES,key=len,reverse=True)) +r')(?!\d)')

def infer_periods(text, rows, kind):
    from finagent.processing.periods import detect_periods
    return detect_periods(text, kind, 3 if kind=='Бухгалтерский баланс' else 2, rows)

def normalize_tables(tables,text,kind):
    if kind not in ('Бухгалтерский баланс','Отчёт о финансовых результатах'):
        return [],[]
    result=[]; indicators=[]
    for tid,table in enumerate(tables):
        raw=table.get('rows',[])
        if not raw:continue
        periods=infer_periods(text,raw,kind)
        items=[]; section=''
        for rid,row in enumerate(raw):
            cells=[str(c or '').strip() for c in row]
            combined=' '.join(cells)
            if re.search(r'\bАКТИВ\b',combined,re.I):section='АКТИВ'
            elif re.search(r'\bПАССИВ\b',combined,re.I):section='ПАССИВ'
            found=[]
            for ci,cell in enumerate(cells):
                for match in CODE_RE.finditer(cell):found.append((ci,match))
            if not found:continue
            ci,match=found[0];code=match.group(1)

            trailing=cells[ci+1:]
            embedded=cells[ci][match.end():].strip()
            if embedded:trailing.insert(0,embedded)
            values=[]
            for c in trailing:
                if not c or c in ('—','–','-'):
                    values.append(None)
                else:
                    val=parse_number(c)
                    if val is not None:values.append(val)
                    elif re.fullmatch(r'[\d\s.,()−-]+',c):values.append(None)

            values=(values+[None]*len(periods))[:len(periods)]
            item={'code':code,'name':CODES[code],'section':section,'periods':dict(zip(periods,values)),
                  'page':table.get('page',1),'source':table.get('source',''), 'table_index':tid,
                  'row_index':rid,'raw_cells':cells,'review':True}
            items.append(item)
            for period,value in item['periods'].items():
                if value is not None:
                    indicators.append({'code':code,'name':CODES[code],'period':period,'value':value,
                                       'unit':'по документу','source':'structured_ocr','confidence':'requires_review'})
        if items:
            result.append({'table_index':tid,'page':table.get('page',1),'periods':periods,'items':items,'source':table.get('source','')})

    unique={}
    for rec in indicators:unique.setdefault((rec['code'],rec['period']),rec)
    return result,list(unique.values())

def balance_checks(records):
    by={(r['code'],r['period']):float(r['value']) for r in records}
    periods={p for _,p in by};checks=[]
    for p in sorted(periods):
        if ('1600',p) in by and ('1700',p) in by:
            a=by['1600',p];b=by['1700',p]
            checks.append({'name':'Равенство актива и пассива','period':p,'expected':a,'actual':b,'ok':abs(a-b)<0.001})
    return checks
