"""Machine-readable provisional contracts exported without third-party dependencies."""
from .contract import VERSION,MAX_JSON_BYTES,MAX_JSON_DEPTH,MAX_JSON_NODES,hash_json
from .output_shapes import SHAPES,FALSE_ONLY
TYPES={str:'string',int:'integer',bool:'boolean',list:'array',dict:'object'}
DRAFT='https://json-schema.org/draft/2020-12/schema'
def obj(props):
    return {'type':'object','properties':props,'required':sorted(props),'additionalProperties':False}
def common_schema():
    source=obj({'kind':{'const':'BUILTIN_FIXTURE'},'fixture_id':{'type':'string','minLength':1,'maxLength':128},
       'sha256':{'type':'string','pattern':'^[0-9a-f]{64}$'},'synthetic':{'const':True},'trust':{'const':'UNTRUSTED'}})
    success=obj({'version':{'const':VERSION},'source':source,'status':{'const':'UNTRUSTED_FIXTURE_RESULT'},
                 'output':{'type':'object'},'error':{'type':'null'}})
    def fail(state,codes):
        return obj({'version':{'const':VERSION},'source':source,'status':{'const':state},'output':{'type':'null'},
           'error':obj({'code':{'enum':codes},'automatic_retry':{'const':False}})})
    return {'$schema':DRAFT,'oneOf':[success,fail('FAILED',['SIMULATED_TIMEOUT','INVALID_INPUT_OR_RESULT']),fail('UNKNOWN',['SIMULATED_UNKNOWN'])]}
def adapter_schema(id,args,fixtures):
    fields={a:{'type':'string','maxLength':4096} for a in args}
    if id=='AD87':fields['mode']={'enum':['malformed','timeout','unknown','tainted','forged_source']}
    # For AD87, only its ordinary tainted output can be successful. Other modes
    # deliberately produce failure/unknown. For others this is normal output,
    # not the separate injection path.
    if id=='AD87':output=obj({'text':{'type':'string'},'tainted':{'const':True}})
    else:
        props={k:({'const':False} if k in FALSE_ONLY else {'type':TYPES[t]}) for k,t in SHAPES[id].items()}
        if id=='AD41':
            props['tools']={'type':'array','items':{'type':'object','properties':{'claims_verified':{'const':False},'invokable':{'const':False}},'required':['claims_verified','invokable']}}
        output=obj(props)
    return {'schema_version':VERSION,'adapter_id':id,'fixture_ids':list(fixtures),
            'input_args':{'$schema':DRAFT,**obj(fields)},'normal_output':{'$schema':DRAFT,**output},
            'common_envelope':common_schema(),
            'limits':{'max_bytes':MAX_JSON_BYTES,'max_depth':MAX_JSON_DEPTH,'max_nodes':MAX_JSON_NODES},
            'notes':'Synthetic lab only; top-level declarative shape, no official provider compatibility or authority.'}
