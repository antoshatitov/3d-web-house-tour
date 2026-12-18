"""Validate all tour assets, calculate cold payloads and pack the static website."""
from pathlib import Path
import json,zipfile,struct,hashlib
from PIL import Image
root=Path(__file__).resolve().parents[1]
site=root/'site'
(root/'dist').mkdir(exist_ok=True)
(root/'work').mkdir(exist_ok=True)
bundle=root/'dist/3d-web-house-tour.zip'
files={f.relative_to(site).as_posix():f for f in site.rglob('*') if f.is_file() and not any(part.startswith('.') for part in f.relative_to(site).parts)}
points=json.loads(files['assets/points.json'].read_text())
assert len(points)==12
assert len(list((site/'assets/models').glob('*.glb')))==12
def verify_img(key,size):
    with Image.open(files[key]) as im:
        im.load()
        assert im.size==size and im.format=='WEBP' and im.getextrema()[0][1]>30,key
for id in points:verify_img(f'assets/preview/{id}.webp',(320,182))
hashes=set()
for k in ('gold','am','day','night'):
    width=3072 if k=='gold' else 2560
    for id in points:
        key=f'assets/pano/{k}-{id}.webp'
        verify_img(key,(width,width//2))
        hashes.add(hashlib.sha256(files[key].read_bytes()).digest())
    for id in ['living','hall','front','bath']:verify_img(f'assets/pano/{k}-{id}-env.webp',(2048,1024) if id=='front' else (768,384))
    ktx=files[f'assets/light/{k}.ktx2'].read_bytes()
    assert ktx.startswith(b'\xabKTX 20\xbb\r\n\x1a\n') and struct.unpack_from('<II',ktx,20)==(3072,3072)
    verify_img(f'assets/light/{k}.webp',(3072,3072))
assert len(hashes)==48
def size(names):return sum(files[p].stat().st_size for p in set(names))
core=[k for k in files if (k.endswith(('.js','.css','.wasm','.svg','.html')) and k!='benchmark.js') or k in ['assets/points.json','assets/limits.json']]
preview=[f'assets/preview/{id}.webp' for id in ('living','dining','hall','sand','sage')]
env=[f'assets/pano/gold-{id}-env.webp' for id in ('front','living','bath','hall')]
first=core+preview+env+['assets/light/gold.ktx2']+[f'assets/models/{id}.glb' for id in ['base','living','hall','yard']]
report=dict(first=size(first),withPlants=size(first+['assets/models/plants.glb']),geometry=size(f for f in files if f.endswith('.glb')),panoramas=size(f for f in files if f.startswith('assets/pano/') and '-env' not in f),ktx2=size(f for f in files if f.endswith('.ktx2')),total=size(files))
print('Checked 48 panoramas, 12 previews, 16 reflections and 4 light maps with fallbacks')
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    for key in sorted(files):
        # A stable timestamp keeps local file dates out of the public bundle.
        entry=zipfile.ZipInfo(key)
        entry.create_system=3
        entry.external_attr=0o100644 << 16
        z.writestr(entry,files[key].read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
with zipfile.ZipFile(bundle) as z:
    assert not z.testzip() and 'index.html' in z.namelist()
    assert set(files)==set(z.namelist())
    for key in z.namelist():assert z.read(key)==files[key].read_bytes()
report.update(archive=bundle.stat().st_size,files=len(files))
print(report)
(root/'work/sizes.json').write_text(json.dumps(report,indent=2))
