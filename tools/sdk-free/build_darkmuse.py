"""Generate SDK-free Store archives for the reviewed apps."""
import json, sys, os, shutil, tarfile, gzip
from pathlib import Path
root=Path(__file__).resolve().parent/'darkmuse'
sys.path[:0]=[str(root/'kit/tools'),str(root/'tools/auto-language')]
import build as author
import localize,auto_language
localize.package_version=lambda version,language:version
author.discover_hmi_locales=lambda:{}
allowed={'car_vitals','warmup','gforce','zf8hp','draggy','dyno','brake_test','service','redline','edrive'}
for app in sys.argv[1:]:
    assert app in allowed
    spec=json.loads((root/'apps'/app/'app.json').read_text())
    assert not spec.get('assets')
    assert (root/'apps'/app/'icon.png').is_file()
    author.build(app,'en',sdk_free=True)
    auto_language.configure_author_stage(author,app,spec)
    stage=root/'dist'/app/'source'
    pkg=stage/'package.json'
    data=json.loads(pkg.read_text())
    data.update(license='MIT',mguHmi=spec['mguHmi'],requires=spec['requires'])
    pkg.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    shutil.copy2(root/'LICENSE',stage/'LICENSE')
    (stage/'SOURCE.txt').write_text('https://github.com/DarkMuse1/idrive7-apps-ru/tree/d50e8943916b64882b907e85c72d9dec8425cab3\nSDK-free packaging adapter: MService-Collection; MGU Store supplies SDK locally.\n')
    auto_language.repack(stage.parent,root/'dist')
    print('SDK-free package:',app,data['version'],flush=True)
