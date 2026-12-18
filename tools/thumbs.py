"""Generate perspective previews for the room navigator from the rendered spheres."""
import numpy as np,json
from PIL import Image
from pathlib import Path
root=Path(__file__).resolve().parents[1]
a=root/'site/assets';(a/'preview').mkdir(exist_ok=True)
for k,(x,y,z,az,pitch,n) in json.loads((a/'points.json').read_text()).items():
    im=Image.open(root/'work/panos'/('gold-'+k+'.png')).convert('RGB')
    w,h=im.size
    tx,ty=np.meshgrid(np.linspace(-1.,1.,480),np.linspace(.57,-.57,272))
    ang=np.radians(pitch)
    yy=ty*np.cos(ang)+np.sin(ang)
    zz=-ty*np.sin(ang)+np.cos(ang)
    i=((.5+(np.arctan2(tx,zz)+np.radians(az))/(2*np.pi))*w).astype('i')%w
    j=((.5-np.arctan2(yy,np.hypot(tx,zz))/np.pi)*h).astype('i')
    Image.fromarray(np.asarray(im)[j,i]).resize((320,182),Image.Resampling.LANCZOS).save(a/'preview'/(k+'.webp'),quality=83)
