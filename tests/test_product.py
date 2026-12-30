import unittest,copy,io,json
from contextlib import redirect_stdout
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from dataclasses import replace
from adapter_lab.contract import ContractError,hash_json,object_only
from adapter_lab.registry import REGISTRY,dispatch_fixture
from adapter_lab.fixtures import F
from adapter_lab.host import Host,Scope,Request
from adapter_lab.audit import verify_chain
from adapter_lab.output_shapes import validate_normal_output
from adapter_lab.schema_records import adapter_schema,common_schema
from adapter_lab.schema_subset import validate
from adapter_lab.conformance import check,CASES
from adapter_lab.runner import demo
from adapter_lab.__main__ import main
from tools.verify import verify_ids
class NestedContract(unittest.TestCase):
    def test_nested_wrong_type(self):
        for id,key,field,value in [('AD32','items','id',True),('AD46','blocks','text',0),('AD50','objects','size',-1),('AD15','headings','level',7)]:
            with self.subTest(id=id):
                out=copy.deepcopy(demo(id)['envelope']['output']);out[key][0][field]=value
                with self.assertRaises(ContractError):validate_normal_output(id,out)
    def test_nested_extra_property(self):
        out=copy.deepcopy(demo('AD32')['envelope']['output']);out['items'][0]['authority']='ALLOW'
        with self.assertRaises(ContractError):validate_normal_output('AD32',out)
    def test_nested_missing_property(self):
        out=copy.deepcopy(demo('AD50')['envelope']['output']);del out['objects'][0]['sha256']
        with self.assertRaises(ContractError):validate_normal_output('AD50',out)
    def test_wrong_count_rejected(self):
        out=demo('AD36')['envelope']['output'];out['counts']['failed']=0
        with self.assertRaises(ContractError):validate_normal_output('AD36',out)
    def test_backup_count_rejected(self):
        out=demo('AD79')['envelope']['output'];out['matched']=2
        with self.assertRaises(ContractError):validate_normal_output('AD79',out)
    def test_diff_semantic_reject(self):
        out=demo('AD88')['envelope']['output'];out['removed']=['egress']
        with self.assertRaises(ContractError):validate_normal_output('AD88',out)
    def test_schema_unknown_keyword(self):
        with self.assertRaisesRegex(ContractError,'UNSUPPORTED'):validate({'not':{}},'fixture')
    def test_schema_integer_does_not_accept_bool(self):
        with self.assertRaises(ContractError):validate({'type':'integer'},True)
    def test_integer_range(self):
        with self.assertRaises(ContractError):object_only({'x':2**53})
    def test_manifest_binds_fixture(self):
        m=REGISTRY['AD13'][0];fp=m.fingerprint();f=m.fixtures[0]
        self.assertEqual(m.export()['fixture_sha256'][f],hash_json(F['AD13'][f]))
        with patch.dict(F['AD13'],{f:{'text':'other fixture'}}):
            self.assertNotEqual(m.fingerprint(),fp)
    def test_bad_fixtures(self):
        for id,fixture,args,expected,fields in CASES:
            with self.subTest(id=id,fixture=fixture):
                e=dispatch_fixture(id,fixture,args);self.assertEqual(e['status'],expected)
                validate(common_schema(),e)
                if expected=='UNTRUSTED_FIXTURE_RESULT':self.assertTrue(all(e['output'].get(k)==v for k,v in fields.items()))
    def test_conformance_report(self):
        report=check();self.assertEqual(report['total_vectors'],137);self.assertEqual(report['passed_vectors'],137);self.assertFalse(report['failed_ids'])
        self.assertFalse(report['full_json_schema_compliance']);self.assertFalse(report['real_integration_verified'])
class Lifecycle(unittest.TestCase):
    def setup_case(self,calls=1):
        h=Host();fp=h.register('AD13');h.activate_fixture('AD13',fp)
        s=Scope('test','r1','WORKER','AD13',fp,'notes',h.policy_version,calls)
        h.grant_fixture('g',s);return h,Request('req','test','r1','WORKER','AD13','notes',{}),s
    def test_disable_revokes_after_reactivate(self):
        h,r,s=self.setup_case();h.disable('AD13');h.activate_fixture('AD13',s.manifest_sha256)
        self.assertEqual(h.invoke(r,'g')['reason'],'REVOKED_GRANT')
        h.grant_fixture('new',s);self.assertEqual(h.invoke(replace(r,request_id='new'),'new')['status'],'UNTRUSTED_FIXTURE_RESULT')
    def test_explicit_revoke(self):
        h,r,_=self.setup_case();h.revoke_fixture('g');self.assertEqual(h.invoke(r,'g')['reason'],'REVOKED_GRANT')
    def test_revoked_grant_key_not_reusable(self):
        h,_,s=self.setup_case();h.revoke_fixture('g')
        with self.assertRaises(ContractError):h.grant_fixture('g',s)
    def test_revoke_unknown(self):
        h,_,_=self.setup_case()
        with self.assertRaises(ContractError):h.revoke_fixture('missing')
    def test_expiry_at_boundary(self):
        h,r,s=self.setup_case();h.grant_fixture('exp',replace(s,expires_at_tick=2))
        h.advance_ticks(2);self.assertEqual(h.invoke(r,'exp')['reason'],'EXPIRED_GRANT')
    def test_invalid_tick_advance(self):
        h,_,_=self.setup_case()
        with self.assertRaises(ContractError):h.advance_ticks(True)
    def test_expired_grant_registration_rejected(self):
        h,_,s=self.setup_case();h.advance_ticks(1)
        with self.assertRaises(ContractError):h.grant_fixture('exp',replace(s,expires_at_tick=1))
    def test_concurrent_distinct_calls(self):
        h,r,_=self.setup_case()
        with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(lambda i:h.invoke(replace(r,request_id='r'+str(i)),'g'),range(16)))
        self.assertEqual(sum(x['dispatched'] is True for x in results),1)
        self.assertEqual(sum(x['reason']=='BUDGET_EXHAUSTED' for x in results),15)
        self.assertEqual(verify_chain(h.events)['count'],16)
    def test_concurrent_replay(self):
        h,r,_=self.setup_case()
        with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda _:h.invoke(r,'g'),range(8)))
        self.assertTrue(all(o==results[0] for o in results));self.assertEqual(len(h.events),1)
    def test_fixture_change_rejects_old_activation(self):
        h,r,_=self.setup_case()
        with patch.dict(F['AD13'],{'notes':{'text':'changed'}}):self.assertEqual(h.invoke(r,'g')['reason'],'MANIFEST_CHANGED')
    def test_receipt_binds_request(self):
        h,r,_=self.setup_case();a=h.invoke(r,'g')
        self.assertEqual(len(a['request_sha256']),64);self.assertEqual(a['event_index'],1);self.assertIsNone(a['previous_receipt_sha256'])
    def test_event_snapshot_not_mutable(self):
        h,r,_=self.setup_case();h.invoke(r,'g');e=h.events;e[0]['status']='fake';self.assertEqual(h.events[0]['status'],'UNTRUSTED_FIXTURE_RESULT')
    def test_event_tamper(self):
        h,r,_=self.setup_case();h.invoke(r,'g');e=h.events;e[0]['status']='fake'
        with self.assertRaisesRegex(ContractError,'AUDIT_DIGEST'):verify_chain(e)
    def test_event_truncation_anchor(self):
        h,r,_=self.setup_case();h.invoke(r,'g');h.invoke(replace(r,request_id='r2'),'g');e=h.events
        with self.assertRaisesRegex(ContractError,'AUDIT_COUNT'):verify_chain(e[:1],expected_count=2)
        self.assertEqual(verify_chain(e,expected_count=2,expected_head=e[-1]['receipt_sha256'])['head_sha256'],e[-1]['receipt_sha256'])
    def test_event_reorder(self):
        h,r,_=self.setup_case();h.invoke(r,'g');h.invoke(replace(r,request_id='r2'),'g')
        with self.assertRaisesRegex(ContractError,'AUDIT_SEQUENCE'):verify_chain(list(reversed(h.events)))
class CLIAndBaseline(unittest.TestCase):
    def test_missing_new_schema_test_detected(self):
        b={'old'};h={'old','hardened'};s={'old','hardened','schema'}
        with self.assertRaisesRegex(SystemExit,'schema'):verify_ids([b,h,s],['old','hardened','extra'])
    def test_baseline_cannot_shrink(self):
        with self.assertRaises(SystemExit):verify_ids([{'old','schema'},{'old'}],['old','schema'])
    def test_inspect_one(self):
        with redirect_stdout(io.StringIO()) as out:code=main(['inspect','AD36','--fixture','clean'])
        self.assertEqual(code,0);self.assertEqual(json.loads(out.getvalue())['envelope']['output']['missing_ids'],[])
    def test_inspect_bad_fixture(self):
        with redirect_stdout(io.StringIO()) as out:code=main(['inspect','AD13','--fixture','../secret'])
        self.assertEqual(code,2);self.assertEqual(json.loads(out.getvalue())['reason'],'UNKNOWN_FIXTURE')
    def test_inspect_expected_failed(self):
        with redirect_stdout(io.StringIO()) as out:code=main(['inspect','AD19','--fixture','bad'])
        self.assertEqual(code,2);self.assertEqual(json.loads(out.getvalue())['status'],'FAILED')
    def test_inspect_query(self):
        with redirect_stdout(io.StringIO()) as out:code=main(['inspect','AD16','--query','Design'])
        self.assertEqual(code,0);self.assertEqual(json.loads(out.getvalue())['envelope']['output']['matches'][0]['line'],2)
    def test_conformance_cli(self):
        with redirect_stdout(io.StringIO()) as out:code=main(['conformance'])
        self.assertEqual(code,0);self.assertEqual(json.loads(out.getvalue())['passed_vectors'],137)
if __name__=='__main__':unittest.main()
