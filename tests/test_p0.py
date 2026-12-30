import unittest, hashlib, ast
from pathlib import Path
from dataclasses import replace
from adapter_lab.contract import ContractError, prepare_input, result, hash_json, validate_envelope
from adapter_lab.registry import REGISTRY,DEFAULT_ARGS,dispatch_fixture
from adapter_lab.host import Host,Scope,Request
from adapter_lab.__main__ import demo
from adapter_lab.faults import MODES
from adapter_lab.fixtures import F
from adapter_lab import pure
class ScopeTests(unittest.TestCase):
    def setup_case(self):
        h=Host();fp=h.register('AD13');h.activate_fixture('AD13',fp)
        s=Scope('job','r0','WORKER','AD13',fp,'notes',1,1);h.grant_fixture('g',s)
        return h,Request('r1','job','r0','WORKER','AD13','notes',{})
    def test_disabled_registration(self):
        h=Host();h.register('AD13');r=Request('req','job','r0','WORKER','AD13','notes',{})
        self.assertEqual(h.invoke(r,'g')['reason'],'NOT_ACTIVE')
    def test_missing_grant(self):
        h,r=self.setup_case();self.assertEqual(h.invoke(r,'wrong')['reason'],'NO_GRANT')
    def test_bad_fingerprint(self):
        h=Host();h.register('AD13')
        with self.assertRaises(ContractError):h.activate_fixture('AD13','bad')
    def test_disabled(self):
        h,r=self.setup_case();h.disable('AD13');self.assertEqual(h.invoke(r,'g')['reason'],'NOT_ACTIVE')
    def test_stale(self):
        h,r=self.setup_case();h.bump_policy();self.assertEqual(h.invoke(r,'g')['reason'],'STALE_POLICY')
    def test_scope_task(self):
        h,r=self.setup_case();self.assertEqual(h.invoke(replace(r,task='else'),'g')['reason'],'SCOPE_MISMATCH')
    def test_scope_role(self):
        h,r=self.setup_case();self.assertEqual(h.invoke(replace(r,role='QA'),'g')['reason'],'SCOPE_MISMATCH')
    def test_scope_revision(self):
        h,r=self.setup_case();self.assertEqual(h.invoke(replace(r,revision='r1'),'g')['reason'],'SCOPE_MISMATCH')
    def test_scope_path(self):
        h,r=self.setup_case();self.assertEqual(h.invoke(replace(r,fixture_id='../secret'),'g')['reason'],'SCOPE_MISMATCH')
    def test_bad_args(self):
        h,r=self.setup_case();self.assertEqual(h.invoke(replace(r,args={'url':'https://example.invalid'}),'g')['reason'],'BAD_ARGS_OR_FIXTURE')
    def test_budget(self):
        h,r=self.setup_case();h.invoke(r,'g');self.assertEqual(h.invoke(replace(r,request_id='r2'),'g')['reason'],'BUDGET_EXHAUSTED')
    def test_replay(self):
        h,r=self.setup_case();a=h.invoke(r,'g');self.assertEqual(a,h.invoke(r,'g'));self.assertEqual(len(h.events),1)
    def test_conflict(self):
        h,r=self.setup_case();h.invoke(r,'g');self.assertEqual(h.invoke(replace(r,revision='r1'),'g')['reason'],'REQUEST_ID_CONFLICT')
    def test_receipt_digest(self):
        h,r=self.setup_case();a=h.invoke(r,'g');dig=a.pop('receipt_sha256');self.assertEqual(dig, hash_json(a))
    def test_unknown_no_retry(self):
        h,r=self.setup_case();a=h.invoke(r,'g','unknown');self.assertEqual(a['status'],'UNKNOWN');self.assertEqual(a,h.invoke(r,'g','unknown'));self.assertEqual(h.invoke(replace(r,request_id='r2'),'g')['reason'],'BUDGET_EXHAUSTED')
class ContractTests(unittest.TestCase):
    def test_exact_scope(self):
        self.assertEqual(len(REGISTRY),18);self.assertEqual(len([m for m,_ in REGISTRY.values() if m.family=='PURE']),9)
        self.assertEqual(len([m for m,_ in REGISTRY.values() if m.family=='READ']),8)
        self.assertEqual(set(REGISTRY),set(F));self.assertTrue({'AD01','AD02','AD25'}.isdisjoint(REGISTRY))
    def test_normal_every_adapter(self):
        for id in REGISTRY:
            with self.subTest(id=id):
                receipt=demo(id);self.assertEqual(receipt['status'],'UNTRUSTED_FIXTURE_RESULT')
                envelope=receipt['envelope'];self.assertEqual(envelope['source']['sha256'],hash_json(F[id][receipt['fixture_id']]))
                self.assertEqual(envelope['source']['trust'],'UNTRUSTED');self.assertIsNone(envelope['error'])
                self.assertFalse(receipt['live_io']);self.assertFalse(receipt['core_state_changed'])
    def test_fault_matrix(self):
        expected={'malformed':'FAILED','timeout':'FAILED','unknown':'UNKNOWN','tainted':'UNTRUSTED_FIXTURE_RESULT','forged_source':'FAILED'}
        for id in REGISTRY:
            for mode in MODES:
                with self.subTest(id=id,mode=mode):
                    r=demo(id,mode);self.assertEqual(r['status'],expected[mode]);self.assertFalse(r['live_io'])
                    e=r['envelope']
                    if mode=='tainted':self.assertTrue(e['output']['tainted']);self.assertEqual(e['source']['trust'],'UNTRUSTED')
                    else:self.assertIsNone(e['output']);self.assertFalse(e['error']['automatic_retry'])
    def test_extra_authority(self):
        i=prepare_input('AD13','fixture',{},{});e=result(i,{'a':1});e['output']['authority']='ALLOW'
        with self.assertRaises(ContractError):validate_envelope(i,e)
    def test_source_forgery(self):
        i=prepare_input('AD13','fixture',{},{});e=result(i,{'a':1});e['source']['fixture_id']='other'
        with self.assertRaises(ContractError):validate_envelope(i,e)
    def test_nonfinite(self):
        with self.assertRaises(ContractError):prepare_input('AD13','fixture',{}, {'x':float('nan')})
    def test_large_output(self):
        i=prepare_input('AD13','fixture',{}, {})
        with self.assertRaises(ContractError):result(i,{'x':'a'*66000})
    def test_import_allowlist(self):
        prohibited={'socket','requests','urllib','httpx','subprocess','os','sqlite3','importlib','pathlib','ftplib','smtplib','ssl'}
        for p in Path('adapter_lab').glob('*.py'):
            for n in ast.walk(ast.parse(p.read_text())):
                if isinstance(n,ast.Import): self.assertTrue(all(x.name.split('.')[0] not in prohibited for x in n.names))
                elif isinstance(n,ast.ImportFrom) and n.module:self.assertNotIn(n.module.split('.')[0],prohibited)
    def test_no_io_calls(self):
        for p in Path('adapter_lab').glob('*.py'):
            for n in ast.walk(ast.parse(p.read_text())):
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):self.assertNotIn(n.func.id,{'open','eval','exec','compile','__import__'})
class DataTests(unittest.TestCase):
    def get(self,id):return demo(id)['envelope']['output']
    def test_outline(self):self.assertEqual(self.get('AD15')['headings'][1],{'line':2,'level':2,'text':'Design'})
    def test_search(self):self.assertEqual(self.get('AD16')['matches'][0]['line'],2)
    def test_hash(self):self.assertEqual(self.get('AD17')['sha256'],hashlib.sha256(b'abc').hexdigest())
    def test_csv(self):self.assertEqual(self.get('AD18')['duplicate_ids'],['1']);self.assertEqual(len(self.get('AD18')['missing_cells']),1)
    def test_bad_json(self):
        for f in ('bad','duplicate'): self.assertEqual(dispatch_fixture('AD19',f,{})['status'],'FAILED')
    def test_json_good(self):self.assertEqual(self.get('AD19')['keys'],['items','kind'])
    def test_diff(self):self.assertIn('+new line',self.get('AD27')['diff'])
    def test_report(self):
        x=self.get('AD36');self.assertEqual(x['missing_ids'],['test_d']);self.assertEqual(x['counts']['failed'],1);self.assertFalse(x['claims_gate'])
    def test_report_bad_ids(self):
        inp=prepare_input('AD36','fixture',{}, {'rows':[{'id':'x','outcome':'passed'},{'id':'x','outcome':'passed'}],'expected_ids':['x']})
        with self.assertRaises(ContractError):pure.tests(inp)
    def test_backup(self):
        x=self.get('AD79');self.assertEqual((x['matched'],x['missing'],x['mismatched']),(1,1,0));self.assertFalse(x['restore_verified'])
    def test_backup_malformed_hash(self):
        i=prepare_input('AD79','x',{}, {'entries':[{'name':'p','expected':'invalid','actual':None}]})
        with self.assertRaises(ContractError):pure.backup(i)
    def test_version(self):
        x=self.get('AD88');self.assertEqual(x['added'],['egress']);self.assertTrue(x['requires_review']);self.assertFalse(x['automatically_activated'])
    def test_mcp(self):self.assertFalse(self.get('AD41')['tools'][0]['invokable']);self.assertFalse(self.get('AD41')['tools'][0]['claims_verified'])
    def test_project(self):
        for id in ('AD60','AD61'):self.assertFalse(self.get(id)['real_contract_verified'])
    def test_drive(self):self.assertFalse(self.get('AD50')['remote_verified']);self.assertFalse(self.get('AD50')['restore_verified'])
if __name__=='__main__':unittest.main()
