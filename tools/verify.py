"""Round-trip checks for the measured shell, floors, openings and GLBs. No saves."""
from pathlib import Path
import bpy,json,struct
from mathutils.kdtree import KDTree
import numpy as np
root=Path(__file__).resolve().parents[1]
src=root/'models'/'house.blend'
dest=root/'models/house-web.blend'
assets=root/'site'/'assets'/'models'
ctx=bpy.context
assert bpy.app.background
def pts(o):
    a=np.empty(3*len(o.data.vertices),'f')
    o.data.vertices.foreach_get('co',a)
    m=np.asarray(o.matrix_world)
    return a.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def xyz(names):
    points=np.vstack([pts(o) for o in names])
    assert np.isfinite(points).all()
    return points
def count():
    dg=ctx.evaluated_depsgraph_get()
    return sum(len(ob.object.data.loops)-2*len(ob.object.data.polygons) for ob in dg.object_instances if ob.object.type=='MESH')
def check(points):
    tree=KDTree(len(points))
    for j,p in enumerate(points):tree.insert(p,j)
    tree.balance()
    errors={k:max(tree.find(v)[2] for v in group) for k,group in ref.items()}
    for name,e in errors.items():
        if e>.00001:print(name,e)
    print('MAX base error (m)',max(errors.values()),flush=True)
    assert max(errors.values())<.00001
bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False)
ctx.window.view_layer=ctx.scene.view_layers[0]
wanted=json.loads((root/'docs/shell.json').read_text())
ref={k:pts(bpy.data.objects[k]) for k in wanted}
for key,points in ref.items():
    bounds=np.array([points.min(axis=0),points.max(axis=0)])
    assert np.max(np.abs(bounds-np.asarray(wanted[key])))<.00001,key
print('REFERENCE',count(),len(ref),'elements',sum(len(p) for p in ref.values()),'verts',flush=True)
bpy.ops.wm.open_mainfile(filepath=str(dest),use_scripts=False)
assert not bpy.data.libraries
print('WEB',count(),'materials',len(bpy.data.materials))
meshes=[o for o in ctx.scene.objects if o.type=='MESH']
check(xyz([o for o in meshes if o.name.startswith('base-')]))
def keyed(meshes):
    return {o.name:pts(o) for o in meshes if not o.name.startswith('Plant')}
web=keyed(meshes)
assert all(o.data.uv_layers.get('Light') and o.data.color_attributes.get('Tone') for o in meshes if not o.name.startswith('Plant'))
bpy.ops.wm.read_factory_settings(use_empty=True)
manifest=json.loads((assets/'manifest.json').read_text())
assert len(manifest)==12 and len(list(assets.glob('*.glb')))==12
for group,asset in manifest.items():
    path=assets/(group+'.glb')
    assert path.stat().st_size==asset['bytes']
    data=path.read_bytes()
    assert struct.unpack_from('<4sII',data)==(b'glTF',2,len(data))
    doc=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
    assert 'EXT_meshopt_compression' in doc['extensionsUsed'] and not any('uri' in b for b in doc['buffers'])
    assert bpy.ops.import_scene.gltf(filepath=str(path))=={'FINISHED'}
ctx.view_layer.update()
objects=[o for o in ctx.scene.objects if o.type=='MESH']
assert sum(len(o.data.polygons) for o in objects)==sum(x['tri'] for x in manifest.values())
check(xyz([o for o in objects if o.name.startswith('base-')]))
errors=[]
for o in objects:
    p=pts(o)
    assert np.isfinite(p).all()
    if o.name not in web: continue
    target=web.pop(o.name)
    tree=KDTree(len(p))
    for idx,pt in enumerate(p):tree.insert(pt,idx)
    tree.balance()
    errors.append(max(tree.find(v)[2] for v in target))
assert not web, list(web)
print('GLB PASS',len(objects),'meshes',len(errors),'non-plant meshes verified','max deviation in metres',max(errors),flush=True)
assert max(errors)<.00001
