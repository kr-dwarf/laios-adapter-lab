"""Nested normal fixture output contract. Exact declared subset, not provider contracts."""
from .contract import ContractError
from .schema_subset import validate
SHAPES={
 'AD36':{'rows':list,'counts':dict,'missing_ids':list,'unexpected_ids':list,'claims_gate':bool},
 'AD79':{'entries':list,'matched':int,'missing':int,'mismatched':int,'restore_verified':bool},
 'AD88':{'old_version':str,'new_version':str,'added':list,'removed':list,'requires_review':bool,'automatically_activated':bool},
 'AD15':{'headings':list},'AD16':{'matches':list},'AD17':{'sha256':str,'encoding':str},
 'AD18':{'rows':int,'missing_cells':list,'duplicate_ids':list},'AD19':{'type':str,'keys':list},'AD27':{'diff':str},
 'AD13':{'text':str},'AD28':{'repo':str,'base':str,'staged':list,'unstaged':list,'untracked':list},
 'AD32':{'repo':str,'items':list},'AD41':{'server':str,'tools':list},
 'AD46':{'page_id':str,'revision':str,'blocks':list},
 'AD50':{'objects':list,'restore_verified':bool,'remote_verified':bool},
 'AD60':{'project':str,'status':str,'diagnostics':list,'real_contract_verified':bool},
 'AD61':{'project':str,'status':str,'real_contract_verified':bool,'real_device_verified':bool}
}
FALSE_ONLY={'claims_gate','restore_verified','remote_verified','real_contract_verified','real_device_verified','automatically_activated'}
def obj(props):return {'type':'object','properties':props,'required':sorted(props),'additionalProperties':False}
def arr(items,unique=False):return {'type':'array','items':items,'maxItems':1024,**({'uniqueItems':True} if unique else {})}
S={'type':'string'}; ID={'type':'string','minLength':1,'maxLength':256}
N={'type':'integer','minimum':0}; POS={'type':'integer','minimum':1}
HEX={'type':'string','pattern':'^[0-9a-f]{64}$','minLength':64,'maxLength':64}
B={'type':'boolean'};F={'const':False};STRINGS=arr(ID,True)
STATUS={'enum':['passed','failed','skipped','error']}
NORMAL={
'AD36':obj({'rows':arr(obj({'id':ID,'outcome':STATUS})),'counts':obj({s:N for s in STATUS['enum']}),
            'missing_ids':STRINGS,'unexpected_ids':STRINGS,'claims_gate':F}),
'AD79':obj({'entries':arr(obj({'name':ID,'expected':HEX,'actual':{'oneOf':[HEX,{'type':'null'}]}})),
            'matched':N,'missing':N,'mismatched':N,'restore_verified':F}),
'AD88':obj({'old_version':ID,'new_version':ID,'added':STRINGS,'removed':STRINGS,'requires_review':B,'automatically_activated':F}),
'AD15':obj({'headings':arr(obj({'line':POS,'level':{'type':'integer','minimum':1,'maximum':6},'text':S}))}),
'AD16':obj({'matches':arr(obj({'line':POS,'text':S}))}),
'AD17':obj({'sha256':HEX,'encoding':{'const':'utf-8'}}),
'AD18':obj({'rows':N,'missing_cells':arr(obj({'row':POS,'field':ID})),'duplicate_ids':STRINGS}),
'AD19':obj({'type':{'enum':['dict','list','str','int','float','bool','NoneType']},'keys':STRINGS}),
'AD27':obj({'diff':S}),
'AD13':obj({'text':S}),
'AD28':obj({'repo':ID,'base':ID,'staged':STRINGS,'unstaged':STRINGS,'untracked':STRINGS}),
'AD32':obj({'repo':ID,'items':arr(obj({'id':POS,'title':S,'body':S}))}),
'AD41':obj({'server':ID,'tools':arr(obj({'name':ID,'annotations':obj({'readOnlyHint':B}),'claims_verified':F,'invokable':F}))}),
'AD46':obj({'page_id':ID,'revision':ID,'blocks':arr(obj({'id':ID,'text':S}))}),
'AD50':obj({'objects':arr(obj({'id':ID,'size':N,'sha256':HEX})),'restore_verified':F,'remote_verified':F}),
'AD60':obj({'project':{'const':'GridLock'},'status':ID,'diagnostics':arr(S),'real_contract_verified':F}),
'AD61':obj({'project':{'const':'PRIVON'},'status':ID,'real_contract_verified':F,'real_device_verified':F})
}
def validate_normal_output(id,data):
    validate(NORMAL[id],data)
    if id=='AD36':
        rows=data['rows'];ids=[r['id'] for r in rows]
        if len(ids)!=len(set(ids)) or any(data['counts'][s]!=sum(r['outcome']==s for r in rows) for s in STATUS['enum']):raise ContractError('TEST_COUNTS_INCONSISTENT')
    if id=='AD79':
        e=data['entries']
        if len({r['name'] for r in e})!=len(e) or (data['matched'],data['missing'],data['mismatched'])!=(sum(r['actual']==r['expected'] for r in e),sum(r['actual'] is None for r in e),sum(r['actual'] is not None and r['actual']!=r['expected'] for r in e)):raise ContractError('BACKUP_COUNTS_INCONSISTENT')
    if id=='AD88' and set(data['added'])&set(data['removed']):raise ContractError('CAPABILITY_DIFF_INCONSISTENT')
