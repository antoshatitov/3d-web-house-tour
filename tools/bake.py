"""One diffuse irradiance atlas per light preset, in linear radiometric values."""
import sys,bpy,math,numpy as np,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from lighting import *
assert bpy.app.background and Path(bpy.data.filepath).resolve()==(root/'models/house-web.blend').resolve()
t=time.time()
config()
s.cycles.samples=28;s.cycles.use_adaptive_sampling=False
s.cycles.diffuse_bounces=4;s.cycles.glossy_bounces=2
s.cycles.use_denoising=False
D=bpy.data
for o in s.objects:
    if o.type=='LIGHT':
        if o.name.startswith(('Мягкий свет','Потолочный','Свет в гараже')):o.data['base_power']*=.63
        if o.name.startswith(('Подвес','У зеркала')):o.data['base_power']*=.77
    if o.type!='MESH':continue
    if o.name.endswith('-glass'):o.visible_shadow=False
    if o.name.startswith('door'):
        o.hide_render=True
    if o.name.startswith(('Plant','door','roof')) or o.name.endswith(('-emit','-mirror','-glass')):continue
    o.select_set(True);bpy.context.view_layer.objects.active=o
assert 'FINISHED' in bpy.ops.object.join()
atlas=bpy.context.active_object
print('bake target',atlas.name,len(atlas.data.polygons),flush=True)
S=3072
im=D.images.new('Indirect + Direct',S,S,float_buffer=True,alpha=True)
im.colorspace_settings.name='Non-Color'
for m in atlas.data.materials:
    tree=m.node_tree;node=tree.nodes.new('ShaderNodeTexImage');node.image=im
    node.select=True;tree.nodes.active=node
for key in modes:
    dest=work/(key+'.npy')
    if dest.exists() and dest.stat().st_mtime>Path(bpy.data.filepath).stat().st_mtime:continue
    mode(key)
    assert 'FINISHED' in bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=4,margin_type='EXTEND',use_clear=True,target='IMAGE_TEXTURES')
    data=np.empty(S*S*4,dtype='f');im.pixels.foreach_get(data)
    data=data.reshape(S,S,4)
    print(key,np.percentile(data[:,:,1],[5,30,50,80,95,99]),data[:,:,:3].max(),round(time.time()-t,1),flush=True)
    assert np.isfinite(data).all() and np.mean(data[:,:,1])>.001
    np.save(dest,data[:,:,:3].astype('e'))
