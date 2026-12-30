import unittest
from unittest.mock import patch
from adapter_lab.contract import hash_json,ContractError
from adapter_lab.registry import REGISTRY,dispatch_fixture
from adapter_lab.schema_records import adapter_schema,common_schema
from adapter_lab.host import Host,Scope,Request
from adapter_lab.__main__ import demo

class SchemaExport(unittest.TestCase):
    def test_all_schemas(self):
        for id,(m,_) in REGISTRY.items():
            schema=adapter_schema(id,m.args,m.fixtures)
            self.assertEqual(m.schema_sha256,hash_json(schema))
            self.assertEqual(m.fingerprint(),hash_json(m.export()))
            self.assertEqual(schema['fixture_ids'],list(m.fixtures))
            self.assertFalse(schema['input_args']['additionalProperties'])
            self.assertFalse(schema['normal_output']['additionalProperties'])
    def test_schema_fingerprint_changes(self):
        m=REGISTRY['AD13'][0];initial=m.fingerprint()
        with patch('adapter_lab.registry.adapter_schema',return_value={'different':'synthetic schema'}):
            self.assertNotEqual(m.fingerprint(),initial)
    def test_stale_manifest_grant(self):
        h=Host();m=REGISTRY['AD13'][0];fp=h.register('AD13');h.activate_fixture('AD13',fp)
        with patch('adapter_lab.registry.adapter_schema',return_value={'different':'synthetic schema'}):
            with self.assertRaises(ContractError):
                h.grant_fixture('g',Scope('t','r','WORKER','AD13',fp,'notes',1,1))
    def test_changed_manifest_cannot_reuse_activation(self):
        h=Host();m=REGISTRY['AD13'][0];fp=h.register('AD13');h.activate_fixture('AD13',fp)
        h.grant_fixture('g',Scope('t','r','WORKER','AD13',fp,'notes',1,1))
        req=Request('x','t','r','WORKER','AD13','notes',{})
        with patch('adapter_lab.registry.adapter_schema',return_value={'different':'synthetic schema'}):
            changed=m.fingerprint()
            self.assertEqual(h.invoke(req,'g')['reason'],'MANIFEST_CHANGED')
            with self.assertRaises(ContractError):h.grant_fixture('g2',Scope('t','r','WORKER','AD13',changed,'notes',1,1))
            with self.assertRaises(ContractError):h.activate_fixture('AD13',changed)
    def test_expected_normal_keys(self):
        for id,(m,_) in REGISTRY.items():
            result=demo(id)['envelope']['output']
            schema=adapter_schema(id,m.args,m.fixtures)
            self.assertEqual(set(result),set(schema['normal_output']['required']))
    def test_false_verification_constant(self):
        for id,key in [('AD36','claims_gate'),('AD79','restore_verified'),('AD61','real_device_verified'),('AD88','automatically_activated')]:
            m=REGISTRY[id][0]
            self.assertEqual(adapter_schema(id,m.args,m.fixtures)['normal_output']['properties'][key],{'const':False})
    def test_mcp_claims(self):
        m=REGISTRY['AD41'][0]
        p=adapter_schema('AD41',m.args,m.fixtures)['normal_output']['properties']['tools']['items']['properties']
        self.assertEqual(p['claims_verified'],{'const':False});self.assertEqual(p['invokable'],{'const':False})
    def test_common_statuses(self):
        self.assertEqual({e['properties']['status']['const'] for e in common_schema()['oneOf']},{'UNTRUSTED_FIXTURE_RESULT','FAILED','UNKNOWN'})
    def test_invalid_fault_mode(self):
        with self.assertRaises(ContractError):dispatch_fixture('AD87','fault',{'mode':'real_api'})
    def test_no_paths_or_urls_as_input(self):
        for m,_ in REGISTRY.values():
            schema=adapter_schema(m.adapter_id,m.args,m.fixtures)
            self.assertFalse(set(schema['input_args']['properties']) & {'path','url','token','command'})
if __name__=='__main__':unittest.main()
