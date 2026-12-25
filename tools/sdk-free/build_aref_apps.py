"""Build reviewed Aref apps; no live MGU access."""
import json,sys,subprocess,shutil,gzip,tarfile
from pathlib import Path
root=Path(__file__).resolve().parent/'aref'
ref='da911b2c12e21877843222da127636e5732db484'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==ref
sys.path.insert(0,str(root/'kit/tools'))
import build
app=sys.argv[1] if len(sys.argv)>1 else 'aref_apps'
assert app in ('aref_apps','aref_startclimate')
spec=json.loads((root/'apps'/app/'app.json').read_text())
assert not spec.get('assets')
build.build(app,'en',sdk_free=True)
stage=root/'dist'/app/'source'
pkg=stage/'package.json'
doc=json.loads(pkg.read_text());doc.update(license='MIT',mguHmi=['ID7'],requires={})
pkg.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
for name in ['LICENSE']:
 shutil.copy2(root/name,stage/name)
for f in (root/'kit').glob('LICENSE*'):
 if f.is_file():shutil.copy2(f,stage/f.name)
(stage/'SOURCE.txt').write_text('https://github.com/arefahmad/idrive7-apps/tree/'+ref+'\nSDK-free Store package, original source retained.\n')
def norm(member):
 member.uid=member.gid=member.mtime=0;member.uname=member.gname='';return member
with gzip.GzipFile(str(root/'dist'/(app+'@'+doc['version']+'.tgz')),'wb',mtime=0) as g,tarfile.open(fileobj=g,mode='w') as archive:archive.add(stage,arcname='package',filter=norm)
