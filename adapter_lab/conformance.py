"""Deterministic explicit fixture expectations and separate fault matrix."""
from .registry import REGISTRY,DEFAULT_ARGS,dispatch_fixture
from .schema_records import adapter_schema,common_schema
from .schema_subset import validate
from .runner import demo
from .faults import MODES
from .contract import ContractError,hash_json
GOOD='UNTRUSTED_FIXTURE_RESULT'
BAD='FAILED'
# Explicit expected alternate fixture cases (not infer expected from current runtime).
CASES=[
 ('AD15','empty',{},GOOD,{'headings':[]}),('AD15','unicode',{},GOOD,{'headings':[{'line':1,'level':1,'text':'한글'},{'line':2,'level':6,'text':'깊이'}]}),
 ('AD16','none',{'query':'Design'},GOOD,{'matches':[]}),('AD17','empty',{},GOOD,{'sha256':'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855','encoding':'utf-8'}),
 ('AD17','unicode',{},GOOD,{}),('AD18','quoted',{},GOOD,{'rows':1,'missing_cells':[],'duplicate_ids':[]}),
 ('AD18','duplicate_header',{},BAD,{}),('AD18','extra_column',{},BAD,{}),
 ('AD19','null',{},GOOD,{'type':'NoneType','keys':[]}),('AD19','nested',{},GOOD,{'type':'dict','keys':['hello']}),
 ('AD19','integer_range',{},BAD,{}),('AD19','bad',{},BAD,{}),('AD19','duplicate',{},BAD,{}),
 ('AD27','same',{},GOOD,{'diff':''}),('AD36','clean',{},GOOD,{'missing_ids':[],'unexpected_ids':[],'claims_gate':False}),
 ('AD36','duplicate',{},BAD,{}),('AD79','mismatch',{},GOOD,{'matched':0,'missing':0,'mismatched':1,'restore_verified':False}),
 ('AD79','bad_digest',{},BAD,{}),('AD88','same',{},GOOD,{'added':[],'removed':[],'requires_review':False,'automatically_activated':False}),
 ('AD88','remove',{},GOOD,{'added':[],'removed':['egress'],'requires_review':True}),('AD88','duplicate',{},BAD,{}),
 ('AD13','bad_text',{},BAD,{}),('AD28','bad_list',{},BAD,{}),('AD32','bad_item',{},BAD,{}),
 ('AD41','bad_hint',{},BAD,{}),('AD46','bad_block',{},BAD,{}),('AD50','bad_object',{},BAD,{}),('AD60','bad_status',{},BAD,{}),('AD61','bad_project',{},BAD,{})
]
FAULT_EXPECT={'malformed':BAD,'timeout':BAD,'unknown':'UNKNOWN','tainted':GOOD,'forged_source':BAD}
def check():
    failures=[];vectors=[]
    def record(case_id,expected,actual,ok):
        vectors.append({'case_id':case_id,'expected':expected,'actual':actual,'ok':ok})
        if not ok:failures.append(case_id)
    for id,(m,_) in REGISTRY.items():
        r=demo(id);e=r['envelope'];ok=r['status']==GOOD and r['live_io'] is False
        try:
            validate(common_schema(),e)
            validate(adapter_schema(id,m.args,m.fixtures)['normal_output'],e['output'])
        except ContractError:ok=False
        record(id+'/normal',GOOD,r['status'],ok)
        for fault in MODES:
            r=demo(id,fault);e=r['envelope'];ok=r['status']==FAULT_EXPECT[fault] and r['live_io'] is False
            try:validate(common_schema(),e)
            except ContractError:ok=False
            record(id+'/fault/'+fault,FAULT_EXPECT[fault],r['status'],ok)
    for id,fixture,args,status,fields in CASES:
        m=REGISTRY[id][0];e=dispatch_fixture(id,fixture,args);ok=e['status']==status
        try:
            validate(common_schema(),e)
            if status==GOOD:
                validate(adapter_schema(id,m.args,m.fixtures)['normal_output'],e['output'])
                ok=ok and all(e['output'].get(k)==v for k,v in fields.items())
        except ContractError:ok=False
        record(id+'/corpus/'+fixture,status,e['status'],ok)
    return {'scope':'SYNTHETIC_LAB','normal_vectors':len(REGISTRY),'fault_vectors':len(REGISTRY)*len(MODES),'alternate_vectors':len(CASES),'total_vectors':len(vectors),'passed_vectors':sum(x['ok'] for x in vectors),'failed_ids':failures,'vectors':vectors,'full_json_schema_compliance':False,'real_integration_verified':False}
