"""Build, compare, and launch the exact zipapp from a clean temp directory.
No network/third party installation. Run inside source repo or verified source snapshot."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.build import build,sha,revision_value
from tools.verify import test_ids
from adapter_lab import __version__
import unittest

def verify_members(archive,expected_revision):
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=len(set(names)):raise AssertionError('duplicate archive entries')
        if any(name.startswith('/') or '..' in Path(name).parts or '\\' in name for name in names):raise AssertionError('unsafe archive path')
        if z.testzip() is not None:raise AssertionError('zip crc')
        manifest=json.loads(z.read('BUILD_MANIFEST.json'))
        if manifest['source_revision']!=expected_revision:raise AssertionError('revision mismatch')
        if set(names)!=set(manifest['files'])|{'BUILD_MANIFEST.json'}:raise AssertionError('archive members differ')
        for name,meta in manifest['files'].items():
            data=z.read(name)
            if len(data)!=meta['size_bytes'] or sha(data)!=meta['sha256']:raise AssertionError('member mismatch: '+name)
        return len(names)

def launch(pyz,cwd,args,expected_exit=0):
    # -I prevents user PYTHONPATH/user-site import. No environment secrets required.
    r=subprocess.run([sys.executable,'-I','-X','utf8',str(pyz),*args],cwd=cwd,capture_output=True,text=True,encoding='utf-8',timeout=30,
                     env={k:v for k,v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','LANG','LC_ALL','COMSPEC','PATHEXT'}})
    if r.returncode!=expected_exit:raise AssertionError(f'clean launch failed {args}: {r.returncode}: {r.stderr[-1000:]}')
    return r.stdout

def verify_package(revision='UNBOUND',output=None):
    revision=revision_value(revision)
    checked_out=False
    if os.environ.get('GITHUB_ACTIONS')=='true':
        actual=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
        if actual!=revision:raise AssertionError('CI checkout revision differs from supplied revision')
        checked_out=True
    with tempfile.TemporaryDirectory(prefix='adapter-build-') as tmp:
        base=Path(tmp);first=base/'first.pyz';second=base/'second.pyz';a=build(first,revision);b=build(second,revision)
        if a['artifact_sha256']!=b['artifact_sha256'] or first.read_bytes()!=second.read_bytes():raise AssertionError('build bytes differ')
        entries=verify_members(first,revision)
        clean=base/'clean';clean.mkdir();delivered=clean/'laios-adapter-lab.pyz';shutil.copyfile(first,delivered)
        if sha(delivered.read_bytes())!=a['artifact_sha256']:raise AssertionError('clean-copy mismatch')
        version=launch(delivered,clean,['--version'])
        if __version__ not in version:raise AssertionError('wrong executable version')
        golden={name:json.loads((ROOT/'examples'/name).read_text(encoding='utf8')) for name in ('manifests.json','schemas.json','demo.json','fault-matrix.json','conformance.json')}
        for cmd,name in [('catalog','manifests.json'),('schemas','schemas.json'),('demo','demo.json'),('fault-matrix','fault-matrix.json'),('conformance','conformance.json')]:
            data=json.loads(launch(delivered,clean,[cmd]))
            if data!=golden[name]:raise AssertionError('clean executable differs: '+name)
        ok=json.loads(launch(delivered,clean,['inspect','AD36','--fixture','clean']))
        if ok['status']!='UNTRUSTED_FIXTURE_RESULT':raise AssertionError('inspect positive')
        denied=json.loads(launch(delivered,clean,['inspect','AD13','--fixture','../secret'],2))
        if denied['status']!='DENIED':raise AssertionError('inspect negative')
        bad=json.loads(launch(delivered,clean,['inspect','AD19','--fixture','bad'],2))
        if bad['status']!='FAILED':raise AssertionError('inspect malformed')
        if output:
            dest=Path(output);dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(delivered,dest)
            if sha(dest.read_bytes())!=a['artifact_sha256']:raise AssertionError('deliverable differs')
        current=list(test_ids(unittest.defaultTestLoader.discover(str(ROOT/'tests'))))
        return {'scope':'SYNTHETIC_P0','artifact_sha256':a['artifact_sha256'],'artifact_size_bytes':a['artifact_size_bytes'],
                'source_revision':revision,'checkout_revision_verified':checked_out,'product_version':__version__,'wire_version':a['wire_version'],
                'manifest_sha256':a['embedded_manifest_sha256'],'entry_count':entries,'rebuild_identical':True,
                'isolated_launch':True,'golden_cli_matches':5,'inspect_checks':3,'test_ids_collected':len(current),
                'configured_ci_targets':['Linux/Python 3.10','Windows/Python 3.12'],'actual_python':sys.version.split()[0],
                'real_integration_verified':False,'signature_verified':False,'installed_distribution_verified':False}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--revision',default=os.environ.get('GITHUB_SHA','UNBOUND'))
    p.add_argument('--output')
    a=p.parse_args(argv);print(json.dumps(verify_package(a.revision,a.output),sort_keys=True))
if __name__=='__main__':main()
