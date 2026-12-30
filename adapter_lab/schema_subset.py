"""Small fail-closed evaluator for the exact JSON Schema vocabulary used by this lab.
Not a general Draft 2020-12 implementation. No refs, network or dynamic schemas."""
import re
from .contract import ContractError
SUPPORTED={'$schema','type','properties','required','additionalProperties','items','const','enum','oneOf',
           'minLength','maxLength','minimum','maximum','maxItems','uniqueItems','pattern'}
TYPES={'object':dict,'array':list,'string':str,'integer':int,'boolean':bool,'null':type(None)}

def equal(a,b):return type(a) is type(b) and a==b

def validate(schema,value,path='$'):
    if type(schema) is not dict or set(schema)-SUPPORTED:raise ContractError('UNSUPPORTED_SCHEMA_KEYWORD')
    def fail():raise ContractError('SCHEMA_MISMATCH:'+path)
    if 'const' in schema and not equal(value,schema['const']):fail()
    if 'enum' in schema and not any(equal(value,x) for x in schema['enum']):fail()
    if 'oneOf' in schema:
        matches=0
        for sub in schema['oneOf']:
            try:validate(sub,value,path)
            except ContractError as e:
                if not str(e).startswith('SCHEMA_MISMATCH:'):raise
            else:matches+=1
        if matches!=1:fail()
    if 'type' in schema:
        if schema['type'] not in TYPES:raise ContractError('UNSUPPORTED_SCHEMA_TYPE')
        if type(value) is not TYPES[schema['type']]:fail()
    if type(value) is dict:
        props=schema.get('properties',{})
        if not set(schema.get('required',[]))<=set(value):fail()
        if schema.get('additionalProperties') is False and set(value)-set(props):fail()
        for key in set(props)&set(value):validate(props[key],value[key],path+'.'+key)
    elif type(value) is list:
        if len(value)>schema.get('maxItems',len(value)):fail()
        if schema.get('uniqueItems') and any(equal(v,w) for i,v in enumerate(value) for w in value[:i]):fail()
        if 'items' in schema:
            for i,v in enumerate(value):validate(schema['items'],v,path+'['+str(i)+']')
    elif type(value) is str:
        if len(value)<schema.get('minLength',0) or len(value)>schema.get('maxLength',len(value)):fail()
        if 'pattern' in schema and re.search(schema['pattern'],value) is None:fail()
    elif type(value) is int:
        if value<schema.get('minimum',value) or value>schema.get('maximum',value):fail()
    return True
