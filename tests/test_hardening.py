import unittest
from dataclasses import replace
from adapter_lab.contract import ContractError,prepare_input, result,validate_envelope,object_only,error
from adapter_lab.registry import dispatch_fixture,REGISTRY
from adapter_lab.host import Host,Scope,Request
from adapter_lab.output_shapes import validate_normal_output,SHAPES
from adapter_lab.__main__ import demo

class StrictJSON(unittest.TestCase):
    def test_numeric_key(self):
        with self.assertRaises(ContractError):object_only({1:'x'})
    def test_nested_numeric_key(self):
        with self.assertRaises(ContractError):object_only({'x':[{1:'y'}]})
    def test_tuple(self):
        with self.assertRaises(ContractError):object_only({'x':(1,2)})
    def test_depth(self):
        x={}
        for _ in range(28):x={'x':x}
        with self.assertRaises(ContractError):object_only(x)
    def test_cycle(self):
        x={};x['x']=x
        with self.assertRaises(ContractError):object_only(x)
    def test_node_count(self):
        with self.assertRaises(ContractError):object_only({'x':[0]*9000})
    def test_invalid_unicode(self):
        with self.assertRaises(ContractError):object_only({'x':'\ud800'})
    def test_error_status_mismatch(self):
        i=prepare_input('AD13','notes',{},{});e=error(i,'SIMULATED_TIMEOUT',True)
        with self.assertRaises(ContractError):validate_envelope(i,e)
    def test_fake_error_code(self):
        i=prepare_input('AD13','notes',{},{});e=error(i,'APPROVED')
        with self.assertRaises(ContractError):validate_envelope(i,e)
    def test_source_can_not_be_mutated_by_response(self):
        i=prepare_input('AD13','notes',{},{});e=result(i,{'text':'demo'});e['source']['trust']='TRUSTED'
        with self.assertRaises(ContractError):validate_envelope(i,e)
class OutputShapes(unittest.TestCase):
    def test_all_normal_schemas(self):
        self.assertEqual(set(SHAPES),set(REGISTRY)-{'AD87'})
        for id in SHAPES:validate_normal_output(id,demo(id)['envelope']['output'])
    def test_extra_field(self):
        o=demo('AD13')['envelope']['output'];o['unexpected']=False
        with self.assertRaises(ContractError):validate_normal_output('AD13',o)
    def test_wrong_type(self):
        with self.assertRaises(ContractError):validate_normal_output('AD13',{'text':123})
    def test_bad_claim(self):
        o=demo('AD79')['envelope']['output'];o['restore_verified']=True
        with self.assertRaises(ContractError):validate_normal_output('AD79',o)
    def test_fake_test_pass(self):
        o=demo('AD36')['envelope']['output'];o['claims_gate']=True
        with self.assertRaises(ContractError):validate_normal_output('AD36',o)
    def test_mcp_invokable(self):
        o=demo('AD41')['envelope']['output'];o['tools'][0]['invokable']=True
        with self.assertRaises(ContractError):validate_normal_output('AD41',o)
    def test_unknown_adapter(self):
        with self.assertRaises(ContractError):dispatch_fixture('AD02','not-real',{})
    def test_unknown_fault(self):
        with self.assertRaises(ContractError):dispatch_fixture('AD13','notes',{},'arbitrary-fault')
    def test_empty_search(self):
        self.assertEqual(dispatch_fixture('AD16','notes',{'query':' '})['status'],'FAILED')
class HostHardening(unittest.TestCase):
    def setup_case(self):
        h=Host();fp=h.register('AD13');h.activate_fixture('AD13',fp)
        s=Scope('job','r0','WORKER','AD13',fp,'notes',1,1);h.grant_fixture('g',s)
        return h,Request('r1','job','r0','WORKER','AD13','notes',{}),s
    def test_invalid_request_identity(self):
        h,r,_=self.setup_case()
        with self.assertRaises(ContractError):h.invoke(replace(r,request_id=4),'g')
    def test_invalid_grant_key(self):
        h,r,_=self.setup_case();self.assertEqual(h.invoke(r,[])['reason'],'INVALID_GRANT_KEY')
    def test_invalid_grant_scope(self):
        h,_,s=self.setup_case()
        with self.assertRaises(ContractError):h.grant_fixture('g2',replace(s,policy_version=True))
    def test_malformed_args_not_consumed(self):
        h,r,_=self.setup_case();self.assertEqual(h.invoke(replace(r,args={1:'x'}),'g')['reason'],'INVALID_REQUEST')
        self.assertEqual(h.invoke(replace(r,request_id='r2'),'g')['status'],'UNTRUSTED_FIXTURE_RESULT')
    def test_manifest_bound_in_receipt(self):
        h,r,s=self.setup_case();self.assertEqual(h.invoke(r,'g')['manifest_sha256'],s.manifest_sha256)
    def test_fake_fault_rejected(self):
        h,r,_=self.setup_case();self.assertEqual(h.invoke(r,'g','other')['reason'],'UNKNOWN_FAULT')
    def test_snapshot_replay_after_disable(self):
        h,r,_=self.setup_case();old=h.invoke(r,'g');h.disable(r.adapter_id);self.assertEqual(h.invoke(r,'g'),old)
        self.assertEqual(h.invoke(replace(r,request_id='r2'),'g')['reason'],'NOT_ACTIVE')
if __name__=='__main__':unittest.main()
