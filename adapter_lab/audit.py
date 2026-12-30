"""Verify synthetic receipt hash/sequence/anchor; no signature or durable authority."""
from .contract import hash_json,object_only,ContractError
from .schema_records import common_schema
from .schema_subset import validate

def verify_chain(events,expected_count=None,expected_head=None):
    if type(events) is not list:raise ContractError('AUDIT_LIST_REQUIRED')
    previous=None
    for idx,event in enumerate(events,1):
        # Receipt encloses payload plus metadata; cap large individual output via envelope, not whole chain.
        if type(event) is not dict:raise ContractError('AUDIT_EVENT_REQUIRED')
        row=dict(event);digest=row.pop('receipt_sha256',None)
        if digest!=hash_json(row):raise ContractError('AUDIT_DIGEST_MISMATCH')
        if row.get('event_index')!=idx or row.get('previous_receipt_sha256')!=previous:raise ContractError('AUDIT_SEQUENCE_MISMATCH')
        if row.get('source')!='SYNTHETIC_LAB' or row.get('trust')!='UNTRUSTED' or row.get('live_io') is not False or row.get('core_state_changed') is not False:raise ContractError('AUDIT_SCOPE_MISMATCH')
        if row.get('dispatched') is True:
            validate(common_schema(),row.get('envelope'))
            if row['envelope']['status']!=row.get('status'):raise ContractError('AUDIT_STATUS_MISMATCH')
        elif row.get('dispatched') is not False or row.get('envelope') is not None or row.get('status')!='DENIED':raise ContractError('AUDIT_DISPATCH_MISMATCH')
        previous=digest
    if expected_count is not None and expected_count!=len(events):raise ContractError('AUDIT_COUNT_MISMATCH')
    if expected_head is not None and expected_head!=previous:raise ContractError('AUDIT_HEAD_MISMATCH')
    return {'scope':'SYNTHETIC_LAB','count':len(events),'head_sha256':previous,'anchor_supplied':expected_count is not None or expected_head is not None,'signature_verified':False}
