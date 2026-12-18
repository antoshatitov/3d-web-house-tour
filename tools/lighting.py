from pathlib import Path
import math,bpy
root=Path(__file__).resolve().parents[1]
work=root/'work'
work.mkdir(exist_ok=True)
assets=root/'site/assets'
points={
 'living':(10.03,5.08,1.56,137,-9,'Кухня-гостиная'),
 'front':(10.9,-5.84,1.23,-21,6,'Вход в дом'),
 'hall':(7.85,3.39,1.56,24,-6,'Прихожая'),
 'sand':(7.35,6.65,1.52,-61,-11,'Спальня «Песок»'),
 'sage':(9.26,6.71,1.52,61,-10,'Спальня «Шалфей»'),
 'clay':(14.86,6.73,1.52,-57,-10,'Спальня «Глина»'),
 'bath':(6.43,1.92,1.51,-125,-15,'Ванная'),
 'shower':(6.38,5.13,1.54,-117,-14,'Душевая'),
 'garage':(2.40,5.6,1.46,0,-6,'Гараж и постирочная'),
 'dining':(15.15,4.91,1.56,-139,-9,'Столовая'),
 'garden':(22.19,12.99,1.19,-125,4,'Задний двор'),
 'deck':(18.36,4.1,1.54,-90,-4,'Терраса')
}
# Elevation, world Euler Z, energy, colour, soft angle, sky, lamp factor, inside / outside EV.
modes={'gold':(12.5,69,7.65,(1,.603,.292),1.48,.134,1,-.04,-.23),
 'day':(47,22,6.7,(1,.945,.87),.71,.077,.47,-.15,-.58),
 'am':(19,155,5.8,(1,.78,.56),1.08,.109,.64,.04,-.25),
 'night':(1.2,-46,0,(1,.36,.19),1,.018,1.25,.04,1.05)}
s=bpy.context.scene
def config():
    p=bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type='METAL';p.refresh_devices()
        for d in p.devices:d.use=d.type=='METAL'
        s.cycles.device='GPU' if p.has_active_device() else 'CPU'
    except Exception:s.cycles.device='CPU'
    print('Cycles',s.cycles.device,flush=True)
    s.render.engine='CYCLES';s.render.use_persistent_data=True
    s.cycles.max_bounces=7;s.cycles.diffuse_bounces=4;s.cycles.glossy_bounces=3;s.cycles.transmission_bounces=7
    s.cycles.use_denoising=True;s.cycles.sample_clamp_indirect=7
    s.render.resolution_percentage=100
    s.render.use_border=False
    s.render.use_sequencer=False
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='8';s.render.image_settings.compression=8
    for ob in s.objects:
        if ob.name=='Газон • овсяница':
            next(n for n in ob.modifiers[0].node_group.nodes if n.bl_idname=='GeometryNodeSwitch').inputs['False'].default_value=7
    for l in bpy.data.lights:l['base_power']=l.energy
def mode(which):
    h,z,power,color,angle,sky,lamps,ev,out=modes[which]
    sun=next(o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.rotation_euler=(math.radians(90-h),0,math.radians(z))
    sun.data.energy=power;sun.data.color=color;sun.data.angle=math.radians(angle)
    for l in bpy.data.lights:
        if l.type!='SUN':l.energy=l['base_power']*lamps
    bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[1].default_value=sky
    next(n for n in s.world.node_tree.nodes if n.type=='TEX_SKY').aerosol_density=1.15
    s.view_settings.exposure=ev
    bpy.context.view_layer.update()
