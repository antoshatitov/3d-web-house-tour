from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1]
for img in sorted((root/'work').glob('sky-*.png')):
    im=Image.open(img).convert('RGB')
    dest=root/'site/assets/pano'/(img.stem[4:]+'-front-env.webp')
    im.save(dest,quality=86,method=5)
    print(dest,dest.stat().st_size)
    im.thumbnail((768,384))
    im.save(root/'work'/(img.stem+'.jpg'),quality=92)
