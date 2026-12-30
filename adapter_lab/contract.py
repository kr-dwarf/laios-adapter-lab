"""Single provisional conversion seam for eventual canonical LAIOS contract."""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
from typing import Any

VERSION='lab-p0/1'
class ContractError(ValueError): pass
class UnknownResult(Exception): pass
class SimulatedTimeout(Exception): pass

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def hash_json(value):
    return sha256(canonical(value).encode()).hexdigest()

def object_only(value):
    if type(value) is not dict: raise ContractError('OBJECT_REQUIRED')
    try: raw=canonical(value)
    except (TypeError,ValueError,RecursionError) as e: raise ContractError('NOT_JSON') from e
    if len(raw.encode())>65536: raise ContractError('RESULT_LIMIT')
    return json.loads(raw)

@dataclass(frozen=True)
class Source:
    kind: str
    fixture_id: str
    sha256: str
    synthetic: bool=True
    trust: str='UNTRUSTED'

@dataclass(frozen=True)
class Input:
    version: str
    adapter_id: str
    fixture_id: str
    args: dict
    payload: dict
    source: Source

def prepare_input(adapter_id,fixture_id,args,payload):
    args=object_only(args); payload=object_only(payload)
    return Input(VERSION,adapter_id,fixture_id,args,payload,Source('BUILTIN_FIXTURE',fixture_id,hash_json(payload)))

def result(inp,data):
    data=object_only(data)
    if set(data)&{'authority','state','approved','accepted','gate_pass','live_io'}:
        raise ContractError('FORBIDDEN_AUTHORITY_FIELD')
    return {'version':VERSION,'source':asdict(inp.source),'status':'UNTRUSTED_FIXTURE_RESULT','output':data,'error':None}

def error(inp,code,unknown=False):
    return {'version':VERSION,'source':asdict(inp.source),'status':'UNKNOWN' if unknown else 'FAILED','output':None,
            'error':{'code':code,'automatic_retry':False}}

def validate_envelope(inp,out):
    out=object_only(out)
    if set(out)!={'version','source','status','output','error'} or out['version']!=VERSION: raise ContractError('BAD_ENVELOPE')
    if out['source']!=asdict(inp.source): raise ContractError('BAD_SOURCE')
    if out['status']=='UNTRUSTED_FIXTURE_RESULT':
        if out['error'] is not None: raise ContractError('BAD_SUCCESS')
        return result(inp,out['output'])
    if out['status'] not in ('FAILED','UNKNOWN') or out['output'] is not None or type(out['error']) is not dict: raise ContractError('BAD_ERROR')
    if set(out['error'])!={'code','automatic_retry'} or out['error']['automatic_retry'] is not False or not isinstance(out['error']['code'],str): raise ContractError('BAD_ERROR')
    return out
