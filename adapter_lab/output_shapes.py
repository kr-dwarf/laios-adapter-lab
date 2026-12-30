"""Minimal exact field/type contracts for normal fixture results.
This is not the official LAIOS or provider schema. Non semantic validation only."""
from .contract import ContractError
SHAPES={
 'AD36':{'rows':list,'counts':dict,'missing_ids':list,'unexpected_ids':list,'claims_gate':bool},
 'AD79':{'entries':list,'matched':int,'missing':int,'mismatched':int,'restore_verified':bool},
 'AD88':{'old_version':str,'new_version':str,'added':list,'removed':list,'requires_review':bool,'automatically_activated':bool},
 'AD15':{'headings':list},'AD16':{'matches':list},'AD17':{'sha256':str,'encoding':str},
 'AD18':{'rows':int,'missing_cells':list,'duplicate_ids':list},'AD19':{'type':str,'keys':list},'AD27':{'diff':str},
 'AD13':{'text':str},'AD28':{'repo':str,'base':str,'staged':list,'unstaged':list,'untracked':list},
 'AD32':{'repo':str,'items':list},'AD41':{'server':str,'tools':list},
 'AD46':{'page_id':str,'revision':str,'blocks':list},
 'AD50':{'objects':list,'restore_verified':bool,'remote_verified':bool},
 'AD60':{'project':str,'status':str,'diagnostics':list,'real_contract_verified':bool},
 'AD61':{'project':str,'status':str,'real_contract_verified':bool,'real_device_verified':bool}
}
FALSE_ONLY={'claims_gate','restore_verified','remote_verified','real_contract_verified','real_device_verified','automatically_activated'}
def validate_normal_output(id,data):
    shape=SHAPES[id]
    if type(data) is not dict or set(data)!=set(shape) or any(type(data[k]) is not t for k,t in shape.items()):
        raise ContractError('OUTPUT_SHAPE')
    if any(data[k] is not False for k in FALSE_ONLY & set(data)):
        raise ContractError('FALSE_VERIFICATION_CLAIM')
    if id=='AD41':
        if any(type(tool) is not dict or tool.get('claims_verified') is not False or tool.get('invokable') is not False for tool in data['tools']):
            raise ContractError('FALSE_MCP_CLAIM')
