"""Ephemeral fixture host, not an authorization service or sandbox."""
from dataclasses import dataclass,asdict,replace
from threading import RLock
from functools import wraps
from .contract import hash_json, canonical, ContractError, object_only
from .registry import REGISTRY,dispatch_fixture
from .faults import MODES
import json
@dataclass(frozen=True)
class Scope:
    task:str
    revision:str
    role:str
    adapter_id:str
    manifest_sha256:str
    fixture_id:str
    policy_version:int
    max_calls:int
    expires_at_tick:int|None=None
@dataclass(frozen=True)
class Request:
    request_id:str
    task:str
    revision:str
    role:str
    adapter_id:str
    fixture_id:str
    args:dict
def locked(fn):
    @wraps(fn)
    def wrapped(self,*a,**kw):
        with self._lock:return fn(self,*a,**kw)
    return wrapped
class Host:
    def __init__(self):
        self._lock=RLock();self.policy_version=1;self._tick=0;self._registered={};self._active={};self._grants={};self._revoked=set();self._counts={};self._receipts={};self._events=[]
    @property
    @locked
    def events(self):return json.loads(canonical(self._events))
    @locked
    def register(self,id):
        if type(id) is not str or id not in REGISTRY or id in self._registered:raise ContractError('UNKNOWN_OR_DUPLICATE_ADAPTER')
        fp=REGISTRY[id][0].fingerprint();self._registered[id]=fp;return fp
    @locked
    def activate_fixture(self,id,fp):
        if type(id) is not str or id not in self._registered or fp!=self._registered[id] or fp!=REGISTRY[id][0].fingerprint():raise ContractError('MANIFEST_MISMATCH')
        self._active[id]=fp
    @locked
    def disable(self,id):
        self._active.pop(id,None)
        self._revoked.update(k for k,s in self._grants.items() if s.adapter_id==id)
    @locked
    def revoke_fixture(self,key):
        if key not in self._grants:raise ContractError('UNKNOWN_GRANT')
        self._revoked.add(key)
    @locked
    def advance_ticks(self,count):
        if type(count) is not int or not 1<=count<=1000000:raise ContractError("BAD_TICK_ADVANCE")
        self._tick+=count
    @locked
    def bump_policy(self):self.policy_version+=1
    @locked
    def grant_fixture(self,key,s):
        if type(key) is not str or not key or len(key)>128 or type(s) is not Scope or any(type(getattr(s,f)) is not str or not getattr(s,f) or len(getattr(s,f))>128 for f in ('task','revision','role','adapter_id','manifest_sha256','fixture_id')) or type(s.policy_version) is not int or (s.expires_at_tick is not None and (type(s.expires_at_tick) is not int or s.expires_at_tick<=self._tick)):
            raise ContractError('INVALID_SCOPE')
        if (key in self._grants or s.adapter_id not in self._active or s.manifest_sha256!=self._active[s.adapter_id] or s.manifest_sha256!=REGISTRY[s.adapter_id][0].fingerprint() or s.fixture_id not in REGISTRY[s.adapter_id][0].fixtures or s.policy_version!=self.policy_version or type(s.max_calls) is not int or not 1<=s.max_calls<=10 or s.role not in {'CHIEF','WORKER','QA','ASSIST'} or not s.task or not s.revision):
            raise ContractError('INVALID_SCOPE')
        self._grants[key]=s;self._counts[key]=0
    @locked
    def invoke(self,r,key,fault=None):
        if type(r) is not Request or any(type(getattr(r,f)) is not str or len(getattr(r,f))>128 or not getattr(r,f) for f in ('request_id','task','revision','role','adapter_id','fixture_id')):
            raise ContractError('INVALID_REQUEST_IDENTITY')
        if type(key) is not str or not key or len(key)>128:
            return self._receipt(r,'DENIED','INVALID_GRANT_KEY',False)
        if fault is not None and (type(fault) is not str or fault not in MODES):
            return self._receipt(r,'DENIED','UNKNOWN_FAULT',False)
        try:
            r=replace(r,args=object_only(r.args))
            rh=hash_json({'request':asdict(r),'fault':fault})
        except (ValueError,TypeError,RecursionError):return self._receipt(r,'DENIED','INVALID_REQUEST',False)
        def record(status,reason,dispatched,envelope=None):return self._receipt(r,status,reason,dispatched,envelope,rh)
        if r.request_id in self._receipts:
            old,key0,out=self._receipts[r.request_id]
            if old!=rh or key0!=key:return record('DENIED','REQUEST_ID_CONFLICT',False)
            return json.loads(canonical(out))
        s=self._grants.get(key)
        if r.adapter_id not in self._active:out=record('DENIED','NOT_ACTIVE',False)
        elif self._active[r.adapter_id]!=REGISTRY[r.adapter_id][0].fingerprint():out=record('DENIED','MANIFEST_CHANGED',False)
        elif s is None:out=record('DENIED','NO_GRANT',False)
        elif key in self._revoked:out=record('DENIED','REVOKED_GRANT',False)
        elif s.expires_at_tick is not None and self._tick>=s.expires_at_tick:out=record('DENIED','EXPIRED_GRANT',False)
        elif s.policy_version!=self.policy_version:out=record('DENIED','STALE_POLICY',False)
        elif (s.task,s.revision,s.role,s.adapter_id,s.fixture_id,s.manifest_sha256)!=(r.task,r.revision,r.role,r.adapter_id,r.fixture_id,REGISTRY[r.adapter_id][0].fingerprint()):out=record('DENIED','SCOPE_MISMATCH',False)
        elif self._counts[key]>=s.max_calls:out=record('DENIED','BUDGET_EXHAUSTED',False)
        else:
            try:
                d=dispatch_fixture(r.adapter_id,r.fixture_id,r.args,fault)
            except ContractError:out=record('DENIED','BAD_ARGS_OR_FIXTURE',False)
            else:
                self._counts[key]+=1
                out=record(d['status'],'FIXTURE_ONLY' if d['error'] is None else d['error']['code'],True,d)
        self._receipts[r.request_id]=(rh,key,json.loads(canonical(out)));return out
    def _receipt(self,r,status,reason,dispatched,envelope=None,request_sha256=None):
        out={'request_id':r.request_id,'task':r.task,'revision':r.revision,'role':r.role,'adapter_id':r.adapter_id,'fixture_id':r.fixture_id,'status':status,'reason':reason,'dispatched':dispatched,'policy_version':self.policy_version,'logical_tick':self._tick,'manifest_sha256':REGISTRY[r.adapter_id][0].fingerprint() if r.adapter_id in REGISTRY else None,'source':'SYNTHETIC_LAB','trust':'UNTRUSTED','live_io':False,'core_state_changed':False,'envelope':envelope,'request_sha256':request_sha256,'event_index':len(self._events)+1,'previous_receipt_sha256':self._events[-1]['receipt_sha256'] if self._events else None}
        out['receipt_sha256']=hash_json(out);self._events.append(json.loads(canonical(out)));return out
