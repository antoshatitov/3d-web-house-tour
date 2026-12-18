import bpy,json,struct,sys,collections
from pathlib import Path
import numpy as np
from io_scene_gltf2.io.exp import meshopt
root=Path(__file__).resolve().parents[1]
out=root/'site/assets/models';out.mkdir(exist_ok=True,parents=True)
C=bpy.context;D=bpy.data
assert bpy.app.background and Path(D.filepath).resolve()==(root/'models/house-web.blend').resolve()
# Avoid rounding off exact survey positions in the encoder.
orig=meshopt.MeshoptEncoder.encode_attribute
def encode(name,data,stride,settings):
    if name in ['POSITION','GPU_TRANSLATION','GPU_SCALE']:name='RAW'
    return orig(name,data,stride,settings)
meshopt.MeshoptEncoder.encode_attribute=staticmethod(encode)
meshopt.QUAT_FILTER_BITS=16
items=collections.defaultdict(list)
for c in D.collections:
    if c.name.startswith('Web • '):
        group=c.name[6:]
        if group.startswith('door'):group='base'
        items[group].extend(c.objects)
info={}
for group,objs in items.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    C.view_layer.objects.active=objs[0]
    path=out/(group+'.glb')
    assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_animations=False,export_cameras=False,export_lights=False,export_skins=False,export_morph=False,export_normals=True,export_texcoords=True,export_yup=True,export_gpu_instances=True,export_vertex_color='MATERIAL',export_meshopt_compression_enable=True,export_meshopt_extension='EXT_meshopt_compression',check_existing=False)
    b=path.read_bytes();doc=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
    assert 'EXT_meshopt_compression' in doc['extensionsUsed']
    count=0
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        inst=node.get('extensions',{}).get('EXT_mesh_gpu_instancing',{}).get('attributes')
        copies=doc['accessors'][next(iter(inst.values()))]['count'] if inst else 1
        for p in doc['meshes'][node['mesh']]['primitives']:
            assert 'COLOR_0' in p['attributes']
            if group!='plants':assert 'TEXCOORD_0' in p['attributes']
            count+=doc['accessors'][p['indices']]['count']//3*copies
    info[group]=dict(bytes=len(b),tri=count,draw=len(doc['meshes']))
    print(group,len(b),count,[a['name'] for a in doc['nodes']][:20])
print(info)
(out/'manifest.json').write_text(json.dumps(info,indent=2))
