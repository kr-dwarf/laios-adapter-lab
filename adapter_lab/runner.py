"""Public fixture launcher. Never accepts OS paths, credentials or real provider endpoints."""
from .registry import REGISTRY,DEFAULT_ARGS
from .host import Host,Scope,Request
from .contract import ContractError

def demo(id,fault=None,fixture=None,args=None):
    if type(id) is not str or id not in REGISTRY:raise ContractError('UNKNOWN_ADAPTER')
    h=Host();m=REGISTRY[id][0];f=fixture if fixture is not None else m.fixtures[0]
    if type(f) is not str or f not in m.fixtures:raise ContractError('UNKNOWN_FIXTURE')
    fp=h.register(id);h.activate_fixture(id,fp)
    h.grant_fixture('fixture-grant',Scope('demo','r0','WORKER',id,fp,f,1,1))
    return h.invoke(Request('request-1','demo','r0','WORKER',id,f,DEFAULT_ARGS.get(id,{}) if args is None else args),'fixture-grant',fault)
