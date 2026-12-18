"""Smooth noisy irradiance, preserve hard edges, quantize in a perceptual log curve."""
import numpy as np
from pathlib import Path
import ctypes,sys,time
from PIL import Image,ImageFilter
root=Path(__file__).resolve().parents[1]
folder=root/'site/assets/light'
folder.mkdir(exist_ok=True,parents=True)
lib=ctypes.CDLL('/Applications/Blender.app/Contents/Resources/lib/libbf_intern_ktx_bridge.dylib')
lib.encodeToFile.restype=ctypes.c_int
lib.encodeToFile.argtypes=[ctypes.c_char_p,ctypes.c_void_p]+[ctypes.c_int]*7
for key in ('gold','day','am','night'):
    dest=folder/(key+'.ktx2')
    src=root/'work'/(key+'.npy')
    if not src.exists():continue
    arr=np.load(src).astype('f')
    from denoise import filter_light
    arr=filter_light(arr)
    print(key,"filtered",np.percentile(arr[:,:,1],[30,75,95]),flush=True)
    # log2(1 + 16 * irradiance) / 7, inverse in the web shader.
    encoded=np.clip(np.log2(1+16*arr)/7,0,1)
    del arr
    raw=np.rint(encoded*255).astype('uint8')
    im=Image.fromarray(raw)
    blurred=im.filter(ImageFilter.GaussianBlur(1.05))
    mask=np.exp(-np.abs(np.asarray(blurred)[:,:,1].astype(float)-raw[:,:,1])/26)
    im=Image.composite(blurred,im,Image.fromarray((mask*235).astype('uint8')))
    data=np.ascontiguousarray(im,dtype='uint8')
    im=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    im.save(folder/(key+'.webp'),quality=92,method=4)
    im.thumbnail((768,768));im.save(root/'work'/(key+'-atlas.png'))
    # ETC1S / Basis Universal, linear data texture.
    err=lib.encodeToFile(str(dest).encode(),data.ctypes.data,3072,3072,3,226,1,0,0)
    print(key,err,dest.stat().st_size,flush=True)
    assert err==0
