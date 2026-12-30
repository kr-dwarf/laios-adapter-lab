"""Build a deterministic, stdlib-only portable fixture CLI.
No dependencies, no network, no installation. Local build intentionally writes
only to the explicitly chosen output archive and optional receipt destination."""
import argparse,hashlib,json,os,re,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from adapter_lab import __version__
from adapter_lab.contract import VERSION
from adapter_lab.registry import REGISTRY
CODE_FILES=('__init__.py','__main__.py','audit.py','conformance.py','contract.py','faults.py','fixtures.py','host.py',
            'output_shapes.py','pure.py','read.py','registry.py','runner.py','schema_records.py','schema_subset.py')
DOC_FILES=('README.md','SECURITY.md','CHANGELOG.md','docs/CONTRACT.md','docs/PRODUCTIZATION.md')
FIXED_TIME=(1980,1,1,0,0,0)
def sha(b):return hashlib.sha256(b).hexdigest()
def normalized(path):return path.read_text(encoding='utf-8').encode('utf-8')
def revision_value(revision):
    if revision=='UNBOUND':return revision
    if not re.fullmatch('[0-9a-f]{40}',revision):raise ValueError('revision must be a full 40-character commit SHA or UNBOUND')
    return revision
def build_entries(revision):
    revision=revision_value(revision)
    entries={f'adapter_lab/{name}':normalized(ROOT/'adapter_lab'/name) for name in CODE_FILES}
    entries.update({name:normalized(ROOT/name) for name in DOC_FILES})
    entries['__main__.py']=b'from adapter_lab.__main__ import main\nraise SystemExit(main())\n'
    manifest={'product_version':__version__,'wire_version':VERSION,'source_revision':revision,'scope':'SYNTHETIC_P0',
              'hash_profile':'utf8-lf-sha256-v1','zip_profile':'stored-fixed-metadata-v1','runtime_dependencies':[],
              'files':{name:{'sha256':sha(data),'size_bytes':len(data)} for name,data in sorted(entries.items())},
              'adapter_fingerprints':{id:REGISTRY[id][0].fingerprint() for id in sorted(REGISTRY)}}
    entries['BUILD_MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8')
    return entries,manifest
def build(output,revision='UNBOUND'):
    entries,manifest=build_entries(revision)
    out=Path(output)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as tmp:temp=Path(tmp.name)
    try:
        with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_STORED) as z:
            for name,data in sorted(entries.items()):
                info=zipfile.ZipInfo(name,FIXED_TIME)
                info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED
                z.writestr(info,data)
        temp.replace(out)
    finally:
        if temp.exists():temp.unlink()
    return {'source_revision':manifest['source_revision'],'product_version':__version__,'wire_version':VERSION,
            'artifact_name':out.name,'artifact_sha256':sha(out.read_bytes()),'artifact_size_bytes':out.stat().st_size,
            'embedded_manifest_sha256':sha(entries['BUILD_MANIFEST.json']),'entry_count':len(entries),'scope':'SYNTHETIC_P0'}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',default='dist/laios-adapter-lab.pyz')
    p.add_argument('--revision',default=os.environ.get('GITHUB_SHA','UNBOUND'))
    a=p.parse_args(argv);print(json.dumps(build(a.output,a.revision),sort_keys=True))
if __name__=='__main__':main()
