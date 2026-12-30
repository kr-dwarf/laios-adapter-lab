"""Deterministic local transformations of supplied fixture payload, not OS files."""
import hashlib, csv, io, json, re, difflib
from .contract import result, ContractError, object_only
def outline(i):
    return result(i,{'headings':[{'line':n,'level':len(m[1]),'text':m[2]} for n,s in enumerate(i.payload['text'].splitlines(),1) if (m:=re.match(r'^(#{1,6}) (.+)$',s))]})
def search(i):
    q=i.args['query']
    if not q.strip():raise ContractError('EMPTY_QUERY')
    return result(i,{'matches':[{'line':n,'text':s} for n,s in enumerate(i.payload['text'].splitlines(),1) if q in s]})
def sha(i):
    return result(i,{'sha256':hashlib.sha256(i.payload['text'].encode()).hexdigest(),'encoding':'utf-8'})
def csvcheck(i):
    r=csv.DictReader(io.StringIO(i.payload['csv']),strict=True)
    if not r.fieldnames or len(set(r.fieldnames))!=len(r.fieldnames) or 'id' not in r.fieldnames: raise ContractError('BAD_HEADER')
    rows=list(r)
    if any(None in row for row in rows):raise ContractError('EXTRA_COLUMNS')
    return result(i,{'rows':len(rows),'missing_cells':[{'row':n,'field':k} for n,row in enumerate(rows,2) for k,v in row.items() if v in (None,'')], 'duplicate_ids':sorted({row['id'] for row in rows if row['id'] and sum(x['id']==row['id'] for x in rows)>1})})
def jsoncheck(i):
    def reject(x):raise ContractError('NON_STANDARD_JSON')
    def pairs(seq):
        out={}
        for k,v in seq:
            if k in out:raise ContractError('DUPLICATE_KEY')
            out[k]=v
        return out
    d=json.loads(i.payload['json'],parse_constant=reject,object_pairs_hook=pairs)
    object_only({'parsed':d})
    return result(i,{'type':type(d).__name__,'keys':sorted(d) if type(d) is dict else []})
def diff(i):
    return result(i,{'diff':''.join(difflib.unified_diff(i.payload['before'].splitlines(True),i.payload['after'].splitlines(True),'fixture-before','fixture-after'))})
def tests(i):
    rows=i.payload['rows'];ids=[r['id'] for r in rows]; expected=i.payload['expected_ids']
    statuses=('passed','failed','skipped','error')
    if any(type(x) is not str or not x.strip() for x in ids+expected) or len(ids)!=len(set(ids)) or len(expected)!=len(set(expected)) or any(r['outcome'] not in statuses for r in rows):raise ContractError('BAD_TEST_ROWS')
    return result(i,{'rows':rows,'counts':{s:sum(r['outcome']==s for r in rows) for s in statuses},'missing_ids':sorted(set(expected)-set(ids)),'unexpected_ids':sorted(set(ids)-set(expected)),'claims_gate':False})
def backup(i):
    entries=i.payload['entries']
    if len({e['name'] for e in entries})!=len(entries):raise ContractError('DUPLICATE_ENTRY')
    for e in entries:
        if not re.fullmatch('[0-9a-f]{64}',e['expected']) or (e['actual'] is not None and not re.fullmatch('[0-9a-f]{64}',e['actual'])):raise ContractError('BAD_DIGEST')
    return result(i,{'entries':entries,'matched':sum(e['actual'] is not None and e['expected']==e['actual'] for e in entries),'missing':sum(e['actual'] is None for e in entries),'mismatched':sum(e['actual'] is not None and e['expected']!=e['actual'] for e in entries),'restore_verified':False})
def manifest(i):
    a,b=i.payload['before'],i.payload['after']
    if any(type(x) is not str or not x.strip() for x in a['capabilities']+b['capabilities']):raise ContractError('BAD_CAPABILITY')
    before=set(a['capabilities']);after=set(b['capabilities'])
    if len(before)!=len(a['capabilities']) or len(after)!=len(b['capabilities']):raise ContractError('DUPLICATE_CAPABILITY')
    return result(i,{'old_version':a['version'],'new_version':b['version'],'added':sorted(after-before),'removed':sorted(before-after),'requires_review':a!=b,'automatically_activated':False})
