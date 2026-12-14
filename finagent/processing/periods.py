import re

def detect_periods(text, kind, count=2, rows=None):
    text=text or ''

    header_rows=[]
    for r in (rows or []):
        if any(re.fullmatch(r'[12][0-9]{3}',str(c).strip()) and not re.fullmatch(r'20[0123][0-9]',str(c).strip()) for c in r):break
        header_rows.append(r)
        if len(header_rows)>=7:break
    header='\n'.join(' '.join(map(str,r)) for r in header_rows)
    def years(s):
        return [int(re.sub(r'\s+','',x)) for x in re.findall(r'(?<!\d)20\s*[0123]\s*\d(?!\d)',s)]
    found=years(header)
    unique=[]
    for y in found:
        if 2000<=y<=2039 and y not in unique:unique.append(y)
    if len(unique)>=count:return [str(y) for y in unique[:count]]

    patterns=[r'(?:за\s+(?:отч[её]тный\s+)?(?:год\s*)?)(20\s*[0123]\s*\d)\s*(?:г\.?|год)',
              r'(?:на\s+31\s+декабря\s*)(20\s*[0123]\s*\d)',
              r'(?:за\s+год\s*,?\s*)(20\s*[0123]\s*\d)']
    for pattern in patterns:
        match=re.search(pattern,text,re.I)
        if match:
            year=int(re.sub(r'\s+','',match.group(1)))
            return [str(year-i) for i in range(count)]

    if unique:return [str(unique[0]-i) for i in range(count)]
    return [f'Период {i+1}' for i in range(count)]
