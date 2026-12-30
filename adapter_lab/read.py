"""Read-shaped synthetic fixture adapters; no real read credentials or connections."""
from .contract import result
def basic(i):return result(i,i.payload)
def mcp(i):
    return result(i,{'server':i.payload['server'],'tools':[dict(t,claims_verified=False,invokable=False) for t in i.payload['tools']]})
def drive(i):return result(i,dict(i.payload,restore_verified=False,remote_verified=False))
def grid(i):return result(i,dict(i.payload,real_contract_verified=False))
def privon(i):return result(i,dict(i.payload,real_contract_verified=False,real_device_verified=False))
