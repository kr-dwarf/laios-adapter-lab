import argparse,json
from .registry import REGISTRY,DEFAULT_ARGS
from .schema_records import adapter_schema
from .faults import MODES
from .runner import demo
from .contract import ContractError,VERSION
from . import __version__

def emit(data):
    print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))
def main(argv=None):
    p=argparse.ArgumentParser(description='Synthetic P0 adapter lab, not LAIOS Core')
    p.add_argument('--version',action='version',version=f'LAIOS Adapter Lab {__version__} (wire {VERSION})')
    p.add_argument('command',choices=['catalog','schemas','demo','fault-matrix','conformance','inspect'])
    p.add_argument('adapter',nargs='?',default='all',choices=['all',*REGISTRY])
    p.add_argument('--fault',choices=MODES)
    p.add_argument('--fixture',help='Built-in synthetic fixture ID, not a path')
    p.add_argument('--query',help='Text search for AD16 only')
    p.add_argument('--mode',choices=MODES,help='AD87 synthetic fault mode')
    a=p.parse_args(argv);ids=list(REGISTRY) if a.adapter=='all' else [a.adapter]
    if a.fault and a.command!='demo':p.error('--fault is only valid for demo')
    if a.command!='inspect' and any(x is not None for x in (a.fixture,a.query,a.mode)):p.error('--fixture/--query/--mode require inspect')
    if a.command=='conformance':
        if a.adapter!='all':p.error('conformance always covers all 18 adapters')
        from .conformance import check
        data=check()
        emit(data);return 1 if data['failed_ids'] else 0
    if a.command=='inspect':
        if a.adapter=='all':p.error('inspect requires a single adapter ID')
        args=dict(DEFAULT_ARGS.get(a.adapter,{}))
        if a.query is not None:
            if a.adapter!='AD16':p.error('--query is only valid for AD16')
            args['query']=a.query
        if a.mode is not None:
            if a.adapter!='AD87':p.error('--mode is only valid for AD87')
            args['mode']=a.mode
        try:r=demo(a.adapter,fixture=a.fixture,args=args)
        except ContractError as e:
            emit({'scope':'SYNTHETIC_LAB','status':'DENIED','reason':str(e),'live_io':False});return 2
        emit(r);return 0 if r['status']=='UNTRUSTED_FIXTURE_RESULT' else 2
    if a.command=='catalog':data=[dict(REGISTRY[id][0].export(),fingerprint=REGISTRY[id][0].fingerprint()) for id in ids]
    elif a.command=='schemas':data=[adapter_schema(id,REGISTRY[id][0].args,REGISTRY[id][0].fixtures) for id in ids]
    elif a.command=='fault-matrix':data=[{'fault':fault,'receipt':demo(id,fault)} for id in ids for fault in MODES]
    else:data=[demo(id,a.fault) for id in ids]
    emit(data);return 0
if __name__=='__main__':raise SystemExit(main())
