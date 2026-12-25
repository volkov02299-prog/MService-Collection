"""Build only reviewed Cluster demo/editor without redistribution of BMW SDK."""
import json,sys,subprocess,shutil,gzip,tarfile
from pathlib import Path
root=Path(__file__).resolve().parent/'owner-cluster'
ref='c6c7de282f29b3ee9bcca69e868f4440503e4c07'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==ref
sys.path.insert(0,str(root/'kit/tools'))
import build,localize
localize.package_version=lambda version,language:version
app='owner_cluster_control'
spec=json.loads((root/'apps'/app/'app.json').read_text())
assert not spec.get('assets')
build.build(app,'ru',sdk_free=True)
stage=root/'dist'/app/'source'
pkg=stage/'package.json'
doc=json.loads(pkg.read_text());doc.update(license='MIT',mguHmi=['ID7'],requires={'mgu-render':'0.6.0'})
pkg.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
shutil.copy2(root/'LICENSE',stage/'LICENSE')
(stage/'SOURCE.txt').write_text('https://github.com/efzer1337-VP/idrive7-cluster/tree/'+ref+'\nSDK-free Store package, original source retained.\n')
def norm(member):
 member.uid=member.gid=member.mtime=0;member.uname=member.gname='';return member
with gzip.GzipFile(str(root/'dist'/(app+'@'+doc['version']+'.tgz')),'wb',mtime=0) as g,tarfile.open(fileobj=g,mode='w') as archive:archive.add(stage,arcname='package',filter=norm)
