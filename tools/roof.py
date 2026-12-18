import numpy as np
import bmesh

def positions(me):
    xyz = np.empty(3*len(me.vertices),'f')
    me.vertices.foreach_get('co',xyz)
    return xyz.reshape(-1,3)

def roof(o):
    # Сетка исходной черепицы содержит попарно низ и верх профиля.
    # Восстанавливаем плоскость ската, оставляем продольные рёбра и убираем внутреннюю обшивку.
    me = o.data
    xyz = positions(me)
    assert np.allclose(xyz[::2,:2],xyz[1::2,:2])
    p = xyz[::2]
    a,b,c = np.linalg.lstsq(np.c_[p[:,:2],np.ones(len(p))],p[:,2],rcond=None)[0]
    axis = 0 if abs(b)>abs(a) else 1
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.z<=.01],context='FACES')
    for v in bm.verts:
        x,y,z = v.co
        wave = ((x,y)[axis]/.18333)%1
        v.co.z = a*x+b*y+c+.005+.021*max(0,1-abs(wave-.5)*5)
    bm.normal_update()
    bmesh.ops.dissolve_limit(bm,angle_limit=.115,verts=list(bm.verts),edges=list(bm.edges),
                             use_dissolve_boundaries=False)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    me.update()
