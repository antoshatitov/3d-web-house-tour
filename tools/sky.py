"""Outdoor background without the building, using just the decorative treeline."""
from pathlib import Path
import math,sys,bpy
sys.path.insert(0,str(Path(__file__).parent))
from lighting import *
assert bpy.app.background and Path(bpy.data.filepath).resolve()==(work/'panorama-source.blend').resolve()
s.frame_set(s.frame_end)
s.animation_data_clear()
config()
s.cycles.device='CPU'
for o in s.objects:
    if o.type=='LIGHT' and o.data.type=='SUN':continue
    if not o.name.startswith(('За участком • трава','Дальний план • роща')):o.hide_render=True
assert sum(not o.hide_render and o.type=='MESH' for o in s.objects)==49
cam=bpy.data.cameras.new('Окружение')
cam.type='PANO';cam.panorama_type='EQUIRECTANGULAR';cam.clip_end=350
ob=bpy.data.objects.new('Окружение',cam);s.collection.objects.link(ob)
ob.rotation_euler=(math.pi/2,0,0);s.camera=ob
ob.location=(12,6,1.36)
s.render.resolution_x=2048;s.render.resolution_y=1024
s.cycles.samples=6;s.cycles.max_bounces=3;s.cycles.adaptive_threshold=.09
for which in modes:
    mode(which)
    s.view_settings.exposure=modes[which][-1]
    s.render.filepath=str(work/('sky-'+which+'.png'))
    bpy.ops.render.render(write_still=True)
