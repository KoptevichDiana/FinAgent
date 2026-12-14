import argparse,csv,json,time,zipfile
from decimal import Decimal,InvalidOperation
from pathlib import Path
from finagent.processing.engine import extract_text,analyze_v3
from finagent.services.monitoring import active

def number(v):
    try:return Decimal(str(v).replace(' ','').replace('\u00a0','').replace(',','.'))
    except InvalidOperation:return None

def score(expected,indicators):
    truth={(str(c),str(y)):number(v) for c,years in expected.items() for y,v in years.items()}
    found={}; conflicts=set()
    for r in indicators:
        k=(str(r['code']),str(r['period']));v=number(r['value'])
        if k in found and found[k]!=v:conflicts.add(k)
        found[k]=v
    correct=sum(k in found and k not in conflicts and v is not None and found[k]==v for k,v in truth.items())
    return len(truth),len(found),correct

def main():
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('--out',default='benchmark_results.csv');p.add_argument('--llm',action='store_true');p.add_argument('--model',default='qwen2.5:7b');args=p.parse_args()
    results=[]
    with zipfile.ZipFile(args.archive) as z:
        gt=next(n for n in z.namelist() if n.endswith('/ground_truth.json'));root=gt.rsplit('/',1)[0]
        for g in json.loads(z.read(gt)):
            name=g['file'];start=time.perf_counter();trace=[];token=active.set(trace);a={};error=''
            try:
                data=z.read(root+'/documents/'+name);text=extract_text(name,data);a=analyze_v3(name,data,text,args.llm,args.model)
            except Exception as e:error=str(e)
            finally:active.reset(token)
            expected=g['fields'] if g['type'] in ('balance','pnl') else {}
            n,m,c=score(expected,a.get('indicators',[])) if expected else (0,0,0)
            results.append(dict(file=name,format=g['format'],expected_type=g['type_ru'],actual_type=a.get('type',''),type_correct=int(a.get('type')==g['type_ru']),expected_cells=n,predicted_cells=m,correct_cells=c,seconds=round(time.perf_counter()-start,4),error=error,llm_error=int(any(s['stage']=='LLM' and s['status']=='error' for s in trace))))
            print(name, 'ERROR' if error else 'OK',f'{c}/{n}' if n else '',flush=True)
    with open(args.out,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    n=sum(r['expected_cells'] for r in results);m=sum(r['predicted_cells'] for r in results);c=sum(r['correct_cells'] for r in results)
    print('Classification accuracy:',sum(r['type_correct'] for r in results)/len(results));print('Financial cell recall:',c/n if n else 'N/A','precision:',c/m if m else 'N/A');print('CSV:',args.out)
if __name__=='__main__':main()
