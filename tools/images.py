from pathlib import Path
from PIL import Image,ImageDraw
import sys
root=Path(__file__).resolve().parents[1]
src=root/'work/panos'
dest=root/'site/assets/pano'
dest.mkdir(exist_ok=True,parents=True)
for path in sorted(src.glob('*.png')):
    out=dest/(path.stem+'.webp')
    if out.exists() and out.stat().st_mtime>path.stat().st_mtime:continue
    try:im=Image.open(path).convert('RGB')
    except OSError:continue
    im.save(out,quality=89,method=4)
    if path.stem.endswith(('-living','-bath','-hall')):
        im.thumbnail((768,384))
        im.save(dest/(path.stem+'-env.webp'),quality=87)
if len(sys.argv)>1:
    files=sorted(dest.glob(sys.argv[1]+'-*.webp'))
    files=[f for f in files if 'env' not in f.name]
    img=Image.new('RGB',(960,((len(files)+1)//2)*252));dr=ImageDraw.Draw(img)
    for i,f in enumerate(files):
        im=Image.open(f);im.thumbnail((480,240))
        x,y=i%2*480,i//2*252
        img.paste(im,(x,y));dr.text((x+4,y+239),f.stem,fill='white')
    img.save(root/'work'/('check-'+sys.argv[1]+'.jpg'),quality=93)
