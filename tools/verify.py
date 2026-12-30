"""Offline deterministic verification. No network, no external dependencies.
Exit !=0 on missing tests, scope drift, or stale generated examples."""
import json
from dataclasses import asdict
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from adapter_lab.registry import REGISTRY
from adapter_lab.__main__ import demo
from adapter_lab.faults import MODES
from adapter_lab.schema_records import adapter_schema

EXPECTED={'AD87','AD36','AD79','AD88','AD15','AD16','AD17','AD18','AD19','AD27','AD13','AD28','AD32','AD41','AD46','AD50','AD60','AD61'}
EXPECT_FAULT={'malformed':'FAILED','timeout':'FAILED','unknown':'UNKNOWN','tainted':'UNTRUSTED_FIXTURE_RESULT','forged_source':'FAILED'}

def test_ids(suite):
    for t in suite:
        if isinstance(t,unittest.TestSuite):yield from test_ids(t)
        else:yield t.id()

def evidence():
    return {
       'manifests.json':[dict(REGISTRY[id][0].export(),fingerprint=REGISTRY[id][0].fingerprint()) for id in REGISTRY],
       'schemas.json':[adapter_schema(id,REGISTRY[id][0].args,REGISTRY[id][0].fixtures) for id in REGISTRY],
       'demo.json':[demo(id) for id in REGISTRY],
       'fault-matrix.json':[{'fault':fault,'receipt':demo(id,fault)} for id in REGISTRY for fault in MODES]
    }

def main():
    if set(REGISTRY)!=EXPECTED:raise SystemExit('P0 scope changed')
    baseline=set(json.loads((ROOT/'tests/baseline_ids.json').read_text()))
    hardened=set(json.loads((ROOT/'tests/hardened_ids.json').read_text()))
    if not baseline<=hardened:raise SystemExit('39 original IDs missing from hardening baseline')
    baseline=baseline|hardened
    current=list(test_ids(unittest.defaultTestLoader.discover(str(ROOT/'tests'))))
    if len(current)!=len(set(current)):raise SystemExit('duplicate test IDs')
    missing=baseline-set(current)
    if missing:raise SystemExit('Missing original tests: '+str(sorted(missing)))
    ev=evidence()
    if len(ev['fault-matrix.json'])!=90 or any(x['receipt']['status']!=EXPECT_FAULT[x['fault']] for x in ev['fault-matrix.json']):raise SystemExit('fault expectation mismatch')
    if len(ev['demo.json'])!=18 or any(x['status']!='UNTRUSTED_FIXTURE_RESULT' or x['live_io'] for x in ev['demo.json']):raise SystemExit('demo scope mismatch')
    for name,obj in ev.items():
        # Normalize tuples etc and platform line endings while comparing.
        if json.loads((ROOT/'examples'/name).read_text(encoding='utf-8'))!=json.loads(json.dumps(obj)):
            raise SystemExit('Stale example: '+name)
    print(json.dumps({'scope':'SYNTHETIC_P0','baseline_ids':len(baseline),'current_ids':len(current),'missing_ids':[],'adapters':18,'fault_vectors':90,'example_files_matched':len(ev)},sort_keys=True))

if __name__=='__main__':main()
