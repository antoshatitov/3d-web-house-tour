"""Blender 5.3. Сборка анимации только в отдельной копии."""
from pathlib import Path
import bpy,sys,math,random
import numpy as np
from mathutils import Vector
from math import sin,cos,pi,radians
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
(root/'work').mkdir(exist_ok=True)
from route import build, FPS
s=bpy.context.scene
d=bpy.data
assert Path(d.filepath).resolve()==(root/'models/house.blend').resolve()
c=bpy.context
c.window.view_layer=s.view_layers[0]
arr,cuts=build()
print('FULL',len(arr),cuts,flush=True)
def new_group(name):
    col=d.collections.new(name)
    s.collection.children.link(col)
    for layer in s.view_layers[1:]:layer.layer_collection.children[name].exclude=True
    return col
film=new_group('17  Прогулка • камера и вход')
film.color_tag='COLOR_05'
def new(name,data=None,where=film):
    o=d.objects.new(name,data)
    where.objects.link(o)
    return o
def curves(owner,title,groups):
    action=d.actions.new(title)
    owner.animation_data_create()
    owner.animation_data.action=action
    slot=action.slots.new(owner.id_type,owner.name)
    owner.animation_data.action_slot=slot
    channel=action.layers.new('Движение').strips.new(type='KEYFRAME').channelbags.new(slot)
    for path,index,values,frames in groups:
        fc=channel.fcurves.new(data_path=path,index=index)
        k=fc.keyframe_points
        k.add(len(frames))
        k.foreach_set('co',np.column_stack([frames,values[frames-1]]).astype('f').ravel())
        ends={end for _,start,end in cuts}
        for v in k:v.interpolation='CONSTANT' if int(v.co.x) in ends else 'LINEAR'
        fc.update()
    return action
lens=d.cameras.new('Тур • 36 мм')
cam=new('00 • Прогулка по дому',lens)
lens.clip_start=.018;lens.clip_end=350;lens.passepartout_alpha=1;lens.display_size=.16
lens.sensor_width=36;lens.sensor_fit='HORIZONTAL';lens.dof.use_dof=True;lens.dof.aperture_blades=9
s.camera=cam
s.render.fps=FPS;s.render.fps_base=1
s.frame_start=1;s.frame_end=len(arr);s.use_preview_range=False
s.sync_mode='FRAME_DROP'
s.timeline_markers.clear()
for label,start,end in cuts:s.timeline_markers.new(label,frame=start)
for k,label in [(1140,"Лужайка"),(1640,"Гараж"),(2050,"Крыльцо"),(2140,"Прихожая")]:s.timeline_markers.new(label,frame=k)
frames=np.arange(1,len(arr)+1)
curves(cam,'Тур • путь и направление',[('location',i,arr[:,i],frames) for i in range(3)]+[
    ('rotation_euler',0,np.deg2rad(90+arr[:,4]),frames),('rotation_euler',2,np.deg2rad(-arr[:,3]),frames)])
sparse=np.unique([n for _,a,b in cuts for n in [*range(a,b,1),b]])
curves(lens,'Тур • объектив',[('lens',0,arr[:,5],sparse),('dof.focus_distance',0,arr[:,13],frames),('dof.aperture_fstop',0,arr[:,14],frames)])
entry=new('Д1 • петля Z')
entry.empty_display_size=.07
entry.location=(8.376,.248,0)
c.view_layer.update()
for o in list(s.objects):
    if o.name.startswith('Вход • ') and not o.name.startswith(('Вход • Коробка','Вход • основание')):
        w=o.matrix_world.copy()
        o.parent=entry
        o.matrix_world=w
assert len(entry.children)==12,len(entry.children)
hinges=[entry]+[d.objects[f'Д{k} • петля Z'] for k in range(2,8)]
for i,o in enumerate(hinges):
    angle=np.deg2rad(arr[:,6+i])
    subset=np.flatnonzero(np.diff(angle))
    framesDoor=np.arange(subset[0]+1,subset[-1]+3)
    curves(o,'Плавное открывание • Д'+str(i+1),[('rotation_euler',2,angle,framesDoor)])
s.frame_set(1)
bpy.context.view_layer.update()
# Картина висела на оси двери Д4. Полотно, рама и штрихи смещаются как одна композиция.
art=[o for o in next(col for col in d.collections if col.name.startswith('13.6 ')).objects if o.name.startswith(('Рама','Паспарту','Графика')) and o.parent is None]
print('Перенос графики',len(art))
assert len(art)==10
for o in art:o.location.x-=.83
sun=next(o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN')
sun.rotation_euler=(radians(77.5),0,radians(69))
sun.name='Солнце • вечер, 12,5°'
sun.data.energy=7.65;sun.data.color=(1,.603,.292);sun.data.angle=radians(1.48)
sun['Высота, °']=12.5
curves(s,'Экспозиция • взгляд со двора',[('view_settings.exposure',0,arr[:,15],frames)])
bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[1].default_value=.134
# Дальний план остаётся отдельно от реального участка. Ограждения и соседние дома не выдумываем.
bgcol=new_group('18  Дальний план • условный')
bgcol.color_tag='COLOR_04'
m=d.meshes.new('Поле за участком')
m.from_pydata([(-180,-180,-.461),(180,-180,-.461),(180,180,-.461),(-180,180,-.461)],[],[(0,1,2,3)])
m.materials.append(d.materials['Сад | Газон'])
new('За участком • трава',m,bgcol)
rng=random.Random(137)
trees=list(next(col for col in d.collections if col.name.startswith('10.5 ')).objects)
for i in range(48):
    theta=(i+rng.random()*.7)*math.tau/48
    proto=rng.choice(trees)
    o=new('Дальний план • роща',proto.data,bgcol)
    radius=rng.uniform(29,38)
    o.location=(12+cos(theta)*radius,6+sin(theta)*radius,-.74)
    o.rotation_euler.z=rng.random()*math.tau
    scale=rng.uniform(1,1.65);o.scale=(scale,scale,scale*rng.uniform(.9,1.1))
from finish import enhance
enhance(s,curves,new,frames,arr)
s.cycles.max_bounces=12;s.cycles.diffuse_bounces=6;s.cycles.glossy_bounces=6;s.cycles.transmission_bounces=8
s.cycles.sample_clamp_indirect=8.
s.cycles.use_animated_seed=False
s.render.use_sequencer=False
for l in s.view_layers:l.use=l==s.view_layers[0]
s.render.engine='CYCLES';s.cycles.device='GPU'
s.render.use_persistent_data=True;s.cycles.samples=256
s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.012
s.cycles.use_denoising=True;s.cycles.preview_samples=12;s.cycles.use_preview_denoising=True
s.render.use_motion_blur=False;s.render.use_border=False;s.render.use_crop_to_border=False
s.render.resolution_x=3840;s.render.resolution_y=2160;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath='//frames/Вечер_'
s.render.film_transparent=False;s.render.use_file_extension=True
for area in c.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.lock_camera=False;sp.camera=cam
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
        sp.shading.show_object_outline=False;sp.shading.show_shadows=False;sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
        sp.overlay.show_overlays=False;sp.clip_start=.018;sp.clip_end=350
        sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=22
        sp.region_3d.view_camera_offset=(0,0)
for o in c.selected_objects:o.select_set(False)
c.view_layer.objects.active=cam
s.frame_set(1);c.view_layer.update()
c.preferences.filepaths.file_preview_type='NONE'
c.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'work/panorama-source.blend'),compress=True,check_existing=False)
