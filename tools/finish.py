"""Материалы, складки, световые акценты и движение воздуха."""
import numpy as np
from math import *
import bpy
from mathutils import Vector
def enhance(s,curves,new,frames,arr):
    d=bpy.data
    t=frames/24
    f=np.unique(np.r_[frames[::7],frames[-1]])
    def node(nt,what,x,y,tag):
        v=nt.nodes.new(what);v.label=tag;v.location=(x,y);return v
    for m in d.materials:
        if not m.node_tree:continue
        nt=m.node_tree;link=nt.links.new
        bs=next((v for v in nt.nodes if v.type=='BSDF_PRINCIPLED'),None)
        if not bs:continue
        name=m.name.lower()
        if 'матовое стекло' in name:
            bs.inputs['Emission Color'].default_value=(1,.55,.204,1);bs.inputs['Emission Strength'].default_value=2.1
        if 'стекло' in name and 'матовое' not in name:
            bs.inputs['IOR'].default_value=1.515
            bs.inputs['Transmission Weight'].default_value=1
            bs.inputs['Roughness'].default_value=.022 if name.startswith('06') else .055
            bs.inputs['Base Color'].default_value=(.94,.991,.985,1)
            continue
        if 'опал' in name:
            bs.inputs['Emission Color'].default_value=(1,.63,.31,1)
            bs.inputs['Emission Strength'].default_value=5.1
        wood=any(k in name for k in ('орех','дуб','термодерево','лиственница','доска'))
        stone=any(k in name for k in ('травертин','известняк','плита','бетон','мощени'))
        cloth=bs.inputs['Sheen Weight'].default_value>.01
        lime=any(k in name for k in ('фасад','известь','штукатурка','молдинг','стены'))
        if not (wood or stone or cloth or lime):continue
        tex=node(nt,'ShaderNodeTexCoord',-1340,-720,'Координаты волокон')
        scale=node(nt,'ShaderNodeVectorMath',-1110,-720,'Масштаб рисунка');scale.operation='MULTIPLY'
        scale.inputs[1].default_value=((.034,1,.55) if any(k in name for k in ('радиальный','столешницы','доска','термодерево')) else (1,.61,.038)) if wood else ((.48,.76,1) if stone else (1,1,1))
        link(tex.outputs['Object'],scale.inputs[0])
        noise=node(nt,'ShaderNodeTexNoise',-900,-720,'Фактура')
        link(scale.outputs[0],noise.inputs[0])
        noise.inputs['Scale'].default_value=233 if wood else 376 if cloth else 147 if stone else 206
        noise.inputs['Detail'].default_value=3.0
        noise.inputs['Roughness'].default_value=.62
        noise.inputs['Distortion'].default_value=.64 if wood else .12
        h=noise.outputs[0]
        if cloth:
            a=node(nt,'ShaderNodeTexWave',-893,-1150,'Уток');b=node(nt,'ShaderNodeTexWave',-893,-1580,'Основа')
            for n,axis,i in [(a,'X',89),(b,'Y',104)]:
                n.bands_direction=axis;n.inputs['Scale'].default_value=i;n.inputs['Distortion'].default_value=1.6
                link(tex.outputs['Object'],n.inputs[0])
            c=node(nt,'ShaderNodeMath',-640,-1250,'Переплетение');c.operation='MULTIPLY'
            link(a.outputs[0],c.inputs[0]);link(b.outputs[0],c.inputs[1])
            e=node(nt,'ShaderNodeMath',-441,-1080,'Ворс');e.operation='ADD'
            link(c.outputs[0],e.inputs[0]);link(h,e.inputs[1]);h=e.outputs[0]
            bs.inputs['Sheen Weight'].default_value=.28
        bump=node(nt,'ShaderNodeBump',-108,-565,'Микрорельеф')
        if bs.inputs['Normal'].links:link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
        bump.inputs['Distance'].default_value=.00034 if cloth else .00063 if lime else .00042
        bump.inputs['Strength'].default_value=.34 if not wood else .18
        link(h,bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
        rough=node(nt,'ShaderNodeMapRange',-398,-700,'Микроблики')
        r=.36 if wood else .455 if stone else .77 if cloth else .72
        rough.inputs[3].default_value=r-.155;rough.inputs[4].default_value=r+.155
        link(noise.outputs[0],rough.inputs[0]);link(rough.outputs[0],bs.inputs['Roughness'])
        if wood:
            bs.inputs['Coat Weight'].default_value=.108
            bs.inputs['Coat Roughness'].default_value=.29
    # Формуем выпуклую сердцевину и короткие заломы только рядом с кантом.
    for j,o in enumerate(s.objects):
        if o.type!='MESH':continue
        if o.name.startswith(('Подушка','Декоративная подушка')) and len(o.data.vertices)==64*23:
            vs=o.data.vertices
            p=np.empty(len(vs)*3,'f');vs.foreach_get('co',p);p=p.reshape(23,64,3)
            g=np.linspace(-pi/2+.0002,pi/2-.0002,23)[:,None]
            a=np.arange(64)*tau/64
            k=np.cos(g)**.48
            depth=np.max(np.abs(p[:,:,2]))
            w=np.sin(g)
            corner=np.abs(np.sin(2*a))**1.2
            fold=.060*np.cos(12*a+j*.61+1.6*g)+.041*np.sin(21*a-2.8*g+j)
            p[:,:,2]=depth*np.sign(w)*abs(w)**.77*(1-.18*corner*k**3+fold*k**6+.032*k**2*np.cos(3*a+j))
            vs.foreach_set('co',p.ravel());o.data.update()
            mod=o.modifiers.new('Мягкие складки','SUBSURF');mod.levels=1;mod.render_levels=1
        if o.name.startswith(('Стёганое','Плед • складки','Отворот')):
            for v in o.data.vertices:
                x,y,z=v.co
                v.co.z+=.003*sin(24*x+17*y+2*sin(8*x))+.002*sin(17*x-32*y+3*sin(7*y))
    # Оконный текстиль, точка крепления остаётся наверху.
    for j,o in enumerate(q for q in s.objects if q.name.startswith(('Льняная портьера','Вуаль'))):
        basis=o.shape_key_add(name='Карниз');keys=[]
        for i in [0,1]:
            key=o.shape_key_add(name=['Вдох','Выдох'][i]);key.slider_min=-1
            for v in key.data:
                x,y,z=v.co
                weight=(max(0.,1.55-z)/3.18)**1.42
                v.co.y+=weight*(.032 if o.name.startswith('Вуаль') else .014)*sin(i*pi/2+x*7+z*2.7+j*.32)
                v.co.x+=weight*.006*cos(z*2+2*i)
            keys.append((key.path_from_id('value'),0,(.59*np.sin(t*1.52+j+i*pi/2)+.32*np.cos(t*2.06+j*.41-i)),f))
        curves(o.data.shape_keys,'Лёгкое движение льна',keys)
    for k,amp,speed in [('10.5 ',.005,.96),('10.6 ',.010,1.42),('10.7 ',.024,2.1),('10.8 ',.052,2.7),('18 ',.004,.86)]:
        for j,o in enumerate(next(c for c in d.collections if c.name.startswith(k)).objects):
            if o.type!='MESH' or o.name.startswith('За участком'):continue
            phase=o.location.x*.41+o.location.y*.6+sin(j)*.52
            wind=np.sin(t*speed+phase)*.72+.29*np.sin(t*speed*1.83+phase*1.6)
            curves(o,'Бриз • сад',[('rotation_euler',1,o.rotation_euler.y+amp*wind,f),('rotation_euler',0,o.rotation_euler.x+amp*.48*np.cos(t*speed*.89+phase),f)])
    grass=d.objects['Газон • овсяница'].modifiers[0].node_group
    rot=next(v for v in grass.nodes if v.bl_idname=='ShaderNodeCombineXYZ')
    curves(grass,'Ветер по траве',[(rot.inputs[0].path_from_id('default_value'),0,.086*np.sin(3*t)+.042*np.sin(5.1*t),f)])
    nt=s.world.node_tree
    sky=next(n for n in nt.nodes if n.type=='TEX_SKY')
    bg=next(n for n in nt.nodes if n.type=='BACKGROUND')
    coord=node(nt,'ShaderNodeTexCoord',-1290,-290,'Купол')
    clouds=node(nt,'ShaderNodeTexNoise',-1000,-250,'Перистые облака');clouds.noise_dimensions='4D'
    clouds.inputs['Scale'].default_value=5;clouds.inputs['Detail'].default_value=6;clouds.inputs['Roughness'].default_value=.59
    nt.links.new(coord.outputs['Normal'],clouds.inputs[0])
    curves(nt,'Течение облаков',[(clouds.inputs['W'].path_from_id('default_value'),0,t*.0038,np.array([1,len(t)]))])
    fac=node(nt,'ShaderNodeMapRange',-720,-250,'Тонкая дымка')
    for n,v in zip(fac.inputs[1:5],[.49,.72,0,.32]):n.default_value=v
    nt.links.new(clouds.outputs[0],fac.inputs[0])
    mx=node(nt,'ShaderNodeMixRGB',-370,-130,'Тёплый край облаков');mx.inputs[2].default_value=(7.1,5.44,4.4,1)
    nt.links.new(fac.outputs[0],mx.inputs[0]);nt.links.new(sky.outputs[0],mx.inputs[1]);nt.links.new(mx.outputs[0],bg.inputs[0])
    for o in list(s.objects):
        if o.type=='LIGHT' and o.data.type!='SUN':
            if o.name.startswith(('Мягкий свет','Потолочный','Свет в гараже')):o.data.energy*=.53
            if o.name.startswith(('Подвес','У зеркала')):o.data.energy*=.76
            if o.name.startswith(('Бра','Настольная лампа','Подвес','Ниша','Фартук')):
                o.data.color=(1,.56,.272)
        if o.name.startswith('Боллард • рассеиватель'):
            l=d.lights.new('Тёплый свет на дорожке','POINT');l.energy=1.55;l.shadow_soft_size=.083;l.color=(1,.52,.196)
            light=new('Сад • ореол',l);light.location=o.matrix_world.translation+Vector((0,0,.002))
            o.visible_shadow=False
    for x,y,z,width,power,rx in [(11.85,.907,1.471,1.3,4.2,0),(4.94,7.63,2.43,2.68,15,pi),(11.79,7.63,2.43,2.53,13,pi),(12.51,7.63,2.43,2.72,15,pi),(9.64,3.21,2.49,2.44,14,pi)]:
        l=d.lights.new('Скрытый свет • отражение','AREA');l.shape='RECTANGLE';l.size=width;l.size_y=.09;l.energy=power;l.color=(1,.558,.26)
        a=new('Линия света',l);a.location=(x,y,z);a.rotation_euler=(rx,0,pi/2 if y>1 else 0)
    # Округление лепестков и прожилка на оливковых ветках вблизи объектива.
    for o in list(s.objects):
        if o.name.startswith('Олива') and o.type=='MESH':
            mod=o.modifiers.new('Мягкий край листа','SUBSURF');mod.levels=1;mod.render_levels=1
        if not (o.name.startswith('Гортензия') and o.location.y>-2 and o.location.y<0 and o.location.x>13):continue
        src=o.data;me=d.meshes.new('Чашевидные лепестки')
        vs=[v.co.copy() for v in src.vertices];fs=[];mi=[]
        for poly in src.polygons:
            q=tuple(poly.vertices)
            if len(q)!=4 or q[3]-q[0]!=3 or (vs[q[2]]-vs[q[0]]).length>.034:
                fs.append(q);mi.append(poly.material_index);continue
            base,b,tip,h=(vs[i] for i in q)
            along=tip-base;wide=(b-h)/2
            n=wide.cross(along).normalized()
            a=len(vs)
            for i,(l,r) in enumerate([(.07,.10),(.32,.68),(.62,.95),(.85,.76),(.99,.31)]):
                for w in (-1,0,1):vs.append(base+l*along+w*r*wide+n*(r*.0027*w*w-.0011*sin(pi*l)))
                if i:
                    for m in [0,1]:
                        k=a+i*3+m;fs.append((k-3,k-2,k+1,k));mi.append(poly.material_index)
        me.from_pydata(vs,[],fs)
        for ma in src.materials:me.materials.append(ma)
        me.polygons.foreach_set('material_index',np.array(mi,dtype='i'))
        me.polygons.foreach_set('use_smooth',np.ones(len(fs),dtype=bool));me.update()
        o.data=me
