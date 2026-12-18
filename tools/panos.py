import sys,time,bpy,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from lighting import *
assert bpy.app.background and Path(bpy.data.filepath).resolve()==(work/'panorama-source.blend').resolve()
s.frame_set(s.frame_end)
s.animation_data_clear()
config()
cam=bpy.data.cameras.new('Панорама')
cam.type='PANO';cam.panorama_type='EQUIRECTANGULAR';cam.clip_start=.025;cam.clip_end=350
ob=bpy.data.objects.new('Панорама',cam);s.collection.objects.link(ob)
ob.rotation_euler=(math.pi/2,0,0);s.camera=ob
out=work/'panos';out.mkdir(exist_ok=True)
(assets/'points.json').write_text(json.dumps(points,ensure_ascii=False))
t=time.time()
for which in modes:
    mode(which)
    for key,pos in points.items():
        dest=out/(which+'-'+key+'.png')
        if dest.exists():continue
        ob.location=pos[:3]
        s.view_settings.exposure=modes[which][-1 if key in ['garden','deck','front'] else -2]
        s.render.resolution_x=3072 if which=='gold' else 2560
        s.render.resolution_y=s.render.resolution_x//2
        s.cycles.samples=16 if which=='gold' else 12
        s.cycles.adaptive_threshold=.055
        s.render.filepath=str(dest)
        bpy.ops.render.render(write_still=True)
        print(dest,round(time.time()-t,1),flush=True)
