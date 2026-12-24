"""Build only read-only Remote Start Diagnostics, without the BMW SDK."""
import json,sys,subprocess,shutil,gzip,tarfile
from pathlib import Path
root=Path(__file__).resolve().parent/'namels-beta'
ref='0dbb08ec9c1df5b52deed5ae59921526c2b694f5'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==ref
sys.path.insert(0,str(root/'kit/tools'))
import build
app='remote_start_diagnostics'
spec=json.loads((root/'apps'/app/'app.json').read_text())
assert not spec.get('assets') and not spec.get('mguAppStartType')
build.build(app,'en',sdk_free=True)
stage=root/'dist'/app/'source'
pkg=stage/'package.json'
doc=json.loads(pkg.read_text());doc.update(license='GPL-3.0-only',mguHmi=['ID7'],requires={})
pkg.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
for name in ['LICENSE','LICENSE.MIT','THIRD_PARTY_NOTICES.md']:
 if (root/name).is_file():shutil.copy2(root/name,stage/name)
(stage/'SOURCE.txt').write_text('https://github.com/NamelsMissing/mgu-apps-beta/tree/'+ref+'\nSDK-free Store package, original source retained.\n')
def norm(member):
 member.uid=member.gid=member.mtime=0;member.uname=member.gname='';return member
with gzip.GzipFile(str(root/'dist'/(app+'@'+doc['version']+'.tgz')),'wb',mtime=0) as g,tarfile.open(fileobj=g,mode='w') as archive:archive.add(stage,arcname='package',filter=norm)
