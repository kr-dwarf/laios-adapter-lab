from dataclasses import dataclass,asdict
from .contract import VERSION, hash_json, prepare_input, validate_envelope, error, ContractError, UnknownResult, SimulatedTimeout
from .fixtures import F
from . import pure, read, faults
from .output_shapes import validate_normal_output
from .schema_records import adapter_schema,common_schema
from .schema_subset import validate

@dataclass(frozen=True)
class Manifest:
    adapter_id:str
    family:str
    label:str
    args:tuple
    fixtures:tuple
    version:str=VERSION
    @property
    def schema_sha256(self):return hash_json(adapter_schema(self.adapter_id,self.args,self.fixtures))
    def export(self):
        return dict(asdict(self),schema_sha256=self.schema_sha256,
                    fixture_sha256={f:hash_json(F[self.adapter_id][f]) for f in self.fixtures},
                    hash_profile='python-json-sortkeys-utf8-v1')
    def fingerprint(self):return hash_json(self.export())

SPEC=[
('AD87','FAULT','Failure injection',faults.run,('mode',)),
('AD36','PURE','Test report parser',pure.tests,()),
('AD79','PURE','Backup manifest validator',pure.backup,()),
('AD88','PURE','Manifest diff',pure.manifest,()),
('AD15','PURE','Markdown outline',pure.outline,()),
('AD16','PURE','Text search',pure.search,('query',)),
('AD17','PURE','Text hash',pure.sha,()),
('AD18','PURE','CSV quality',pure.csvcheck,()),
('AD19','PURE','JSON inspection',pure.jsoncheck,()),
('AD27','PURE','Diff viewer',pure.diff,()),
('AD13','READ','File fixture reader',read.basic,()),
('AD28','READ','Git status snapshot',read.basic,()),
('AD32','READ','GitHub issue snapshot',read.basic,()),
('AD41','READ','MCP tool inventory',read.mcp,()),
('AD46','READ','Notion page snapshot',read.basic,()),
('AD50','READ','Drive backup receipt',read.drive,()),
('AD60','READ','GridLock diagnostic snapshot',read.grid,()),
('AD61','READ','PRIVON diagnostic snapshot',read.privon,()),
]
REGISTRY={id:(Manifest(id,family,label,args,tuple(F[id])),handler) for id,family,label,handler,args in SPEC}
DEFAULT_ARGS={'AD87':{'mode':'tainted'},'AD16':{'query':'Design'}}

def dispatch_fixture(id,fixture_id,args,fault=None):
    """Internal fixture dispatch; API takes no filesystem path, URL, token or command."""
    if type(id) is not str or id not in REGISTRY:raise ContractError('UNKNOWN_ADAPTER')
    if type(fixture_id) is not str:raise ContractError('UNKNOWN_FIXTURE')
    if fault is not None and fault not in faults.MODES:raise ContractError('UNKNOWN_FAULT')
    m, handler=REGISTRY[id]
    if fixture_id not in m.fixtures: raise ContractError('UNKNOWN_FIXTURE')
    if type(args) is not dict or set(args)!=set(m.args) or any(type(v) is not str or len(v)>4096 for v in args.values()): raise ContractError('BAD_ARGS')
    if id=='AD87' and args['mode'] not in faults.MODES:raise ContractError('BAD_FAULT_MODE')
    validate(adapter_schema(id,m.args,m.fixtures)['input_args'],args)
    inp=prepare_input(id,fixture_id,args,F[id][fixture_id])
    try:
        out=faults.inject(inp,fault) if fault else handler(inp)
        validated=validate_envelope(inp,out)
        validate(common_schema(),validated)
        if not fault and id!='AD87' and validated['status']=='UNTRUSTED_FIXTURE_RESULT':
            validate_normal_output(id,validated['output'])
        return validated
    except UnknownResult:return error(inp,'SIMULATED_UNKNOWN',True)
    except SimulatedTimeout:return error(inp,'SIMULATED_TIMEOUT')
    except (ContractError,ValueError,KeyError,TypeError,RecursionError):return error(inp,'INVALID_INPUT_OR_RESULT')
