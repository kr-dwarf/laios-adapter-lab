import argparse,json
from dataclasses import asdict
from .registry import REGISTRY,DEFAULT_ARGS
from .schema_records import adapter_schema
from .host import Host,Scope,Request
from .faults import MODES
def demo(id,fault=None):
    h=Host();m=REGISTRY[id][0];f=m.fixtures[0]
    fp=h.register(id);h.activate_fixture(id,fp)
    h.grant_fixture('fixture-grant',Scope('demo','r0','WORKER',id,fp,f,1,1))
    return h.invoke(Request('request-1','demo','r0','WORKER',id,f,DEFAULT_ARGS.get(id,{})),'fixture-grant',fault)
def main():
    p=argparse.ArgumentParser(description='Synthetic P0 adapter lab, not LAIOS Core')
    p.add_argument('command',choices=['catalog','schemas','demo','fault-matrix'])
    p.add_argument('adapter',nargs='?',default='all',choices=['all',*REGISTRY])
    p.add_argument('--fault',choices=MODES)
    a=p.parse_args();ids=list(REGISTRY) if a.adapter=='all' else [a.adapter]
    if a.command=='catalog':data=[dict(REGISTRY[id][0].export(),fingerprint=REGISTRY[id][0].fingerprint()) for id in ids]
    elif a.command=='schemas':data=[adapter_schema(id,REGISTRY[id][0].args,REGISTRY[id][0].fixtures) for id in ids]
    elif a.command=='fault-matrix':data=[{'fault':fault,'receipt':demo(id,fault)} for id in ids for fault in MODES]
    else:data=[demo(id,a.fault) for id in ids]
    print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=='__main__':main()
