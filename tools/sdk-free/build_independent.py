"""Reviewed independent SDK-free package recipes."""
from pathlib import Path
import sys, subprocess, json, shutil, tarfile, gzip
base=Path(__file__).resolve().parent
key=sys.argv[1]
cases={'dimon':('dimon_battery','ru','MIT','5031c0287c4e90e7c8bdff076b594bbfd3897dee','DimonPrograms/dimonprograms-apps'),
       'toolbox':('fa_weather','en','GPL-3.0-or-later','a1231568c286b7563da1a58d4c621e46b573abbf','profrank0/idrive7-toolbox')}
app,language,license,ref,upstream=cases['dimon' if key=='dimon_track_mode' else key]; root=base/('dimon' if key=='dimon_track_mode' else key)
if key=='dimon_track_mode': app='dimon_track_mode'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()==ref
sys.path.insert(0,str(root/'kit/tools'))
import build,localize
localize.package_version=lambda version,language:version
spec=json.loads((root/'apps'/app/'app.json').read_text())
assert not spec.get('assets') and (root/'apps'/app/'icon.png').exists()
build.build(app,language,sdk_free=True)
stage=root/'dist'/app/'source'
package=stage/'package.json'
doc=json.loads(package.read_text())
doc.update(license=license,mguHmi=['ID7'],requires={'idrive7-renderd':'2.1.7','mgu-inputgate':'1.0.0'})
package.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
for name in ['LICENSE','LICENSE.MIT','THIRD_PARTY_NOTICES.md']:
 if (root/name).is_file():shutil.copy2(root/name,stage/name)
(stage/'SOURCE.txt').write_text('https://github.com/'+upstream+'/tree/'+ref+'\nSDK-free Store package, original source retained.\n')
def norm(member):
 member.uid=member.gid=member.mtime=0;member.uname=member.gname='';return member
with gzip.GzipFile(str(root/'dist'/(app+'@'+doc['version']+'.tgz')),'wb',mtime=0) as g,tarfile.open(fileobj=g,mode='w') as archive:
 archive.add(stage,arcname='package',filter=norm)
