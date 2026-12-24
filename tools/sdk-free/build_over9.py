"""Build only the reviewed visual OVER 9 Relax app without a bundled SDK."""
import json,sys,subprocess,shutil,gzip,tarfile
from pathlib import Path
root=Path(__file__).resolve().parent/'over9'
ref='03a92b69292b50921f568156a4b4e67b02bbb958'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==ref
sys.path.insert(0,str(root/'kit-o9/tools'))
import build,localize
localize.package_version=lambda version,language:version
app='over9_scenes'
spec=json.loads((root/'apps'/app/'app.json').read_text())
assert not spec.get('assets')
build.build(app,'en',sdk_free=True)
stage=root/'dist'/app/'source'
pkg=stage/'package.json'
doc=json.loads(pkg.read_text());doc.update(license='MIT',mguHmi=['ID7'],requires=spec['requires'])
pkg.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
shutil.copy2(root/'LICENSE',stage/'LICENSE')
(stage/'SOURCE.txt').write_text('https://github.com/ytx9i/over9-sport/tree/'+ref+'\nSDK-free Store package, original source retained.\n')
for f in (root/'tools/fonts-src').glob('*'):
 if f.is_file() and ('OFL' in f.name.upper() or 'LICENSE' in f.name.upper()):
  dest=stage/'font-notices';dest.mkdir(exist_ok=True);shutil.copy2(f,dest/f.name)
def norm(member):
 member.uid=member.gid=member.mtime=0;member.uname=member.gname='';return member
with gzip.GzipFile(str(root/'dist'/(app+'@'+doc['version']+'.tgz')),'wb',mtime=0) as g,tarfile.open(fileobj=g,mode='w') as archive:archive.add(stage,arcname='package',filter=norm)
