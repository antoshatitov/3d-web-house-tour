"""Use the RT filter shipped with Blender on an irradiance atlas."""
import ctypes as c
import numpy as np
p=c.c_void_p
s=c.c_char_p
n=c.c_size_t
i=c.c_int
api=c.CDLL('/Applications/Blender.app/Contents/Resources/lib/libOpenImageDenoise.dylib')
def bind(name,out,*args):
    f=getattr(api,'oidn'+name)
    f.argtypes=args;f.restype=out
    return f
device=bind('NewDevice',p,i)(1)
def check():
    msg=s()
    if bind('GetDeviceError',i,p,c.POINTER(s))(device,c.byref(msg)):
        raise RuntimeError(msg.value)
bind('SetDeviceInt',None,p,s,i)(device,b'numThreads',5)
bind('CommitDevice',None,p)(device);check()
def filter_light(a):
    assert a.dtype==np.float32 and a.flags.c_contiguous
    h,w,_=a.shape
    out=np.empty_like(a)
    f=bind('NewFilter',p,p,s)(device,b'RT');check()
    img=bind('SetSharedFilterImage',None,p,s,p,i,n,n,n,n,n)
    for name,b in [(b'color',a),(b'output',out)]:
        img(f,name,b.ctypes.data,3,w,h,0,0,0);check()
    bind("SetFilterBool",None,p,s,c.c_bool)(f,b"hdr",True)
    bind('CommitFilter',None,p)(f);check()
    bind('ExecuteFilter',None,p)(f);check()
    bind('ReleaseFilter',None,p)(f)
    return np.maximum(out,0.)
