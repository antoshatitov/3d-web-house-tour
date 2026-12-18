"""Generate an independent web asset scene. Only run in a fresh background process."""
import bpy,bmesh,numpy as np,sys,json,time,math,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));sys.dont_write_bytecode=True
from lighting import *
D=bpy.data;C=bpy.context
assert bpy.app.background and Path(D.filepath).resolve()==(root/'models/house.blend').resolve()
from plants import make
from roof import positions,roof
C.window.view_layer=s.view_layers[0]
original=list(C.view_layer.objects)
source={o.name:coll.name[:2] for coll in s.collection.children for o in coll.all_objects}
targets=collections.defaultdict(list)
mats={};charts=[];plants={};refs={};boxes=[];obstacles=[]
S=3072
def material(key):
    if key in mats:return mats[key]
    m=D.materials.new('web-'+key)
    if not m.node_tree:m.use_nodes=True
    nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    color=nt.nodes.new('ShaderNodeVertexColor');color.layer_name='Tone'
    nt.links.new(color.outputs[0],bs.inputs['Base Color'])
    if key=='glass':
        bs.inputs['Base Color'].default_value=(.85,.94,1,1)
        bs.inputs['Transmission Weight'].default_value=1;bs.inputs['Roughness'].default_value=.06
        m.surface_render_method='BLENDED'
    if key=='emit':
        bs.inputs['Emission Color'].default_value=(1,.69,.355,1);bs.inputs['Emission Strength'].default_value=3.6
    m.diffuse_color=(.7,.6,.45,1)
    mats[key]=m;return m
def style(mat):
    n=mat.name.lower()
    if 'стекло' in n and 'матовое' not in n:return 'glass'
    if 'зеркало' in n:return 'mirror'
    if 'опал' in n or 'лента' in n or 'матовое' in n:return 'emit'
    if 'доска' in n or 'радиальный' in n or 'столешницы' in n or 'термодерево' in n or 'лиственница' in n:return 'board'
    if 'дуб' in n or 'орех' in n:return 'oak'
    if 'газон' in n:return 'lawn'
    if any(w in n for w in ('букле','шерсть','лён','перкаль','корица','олива','песок','петрол','тауп','циновка')):return 'cloth'
    if any(w in n for w in ('металл','сталь','латунь','никель','профиль','экран','графит','ручки')):return 'metal'
    if 'известь' in n or 'фасад • светлый' in n:return 'lime'
    if 'травертин' in n or 'известняк' in n or 'бетон' in n or 'брусчатка' in n:return 'stone'
    return 'solid'
def tone(mat):
    if 'Газон' in mat.name:return np.array([.114,.204,.044])
    ramp=next((n for n in mat.node_tree.nodes if n.type=='VALTORGB'),None) if mat.node_tree else None
    if ramp:
        a,b=[np.array(e.color[:3]) for e in ramp.color_ramp.elements][:2]
        return a*.46+b*.54
    return np.array(mat.diffuse_color[:3])
def attr(me,rgb):
    a=me.color_attributes.new(name='Tone',type='BYTE_COLOR',domain='POINT')
    a.data.foreach_set('color',np.column_stack([rgb,np.ones(len(rgb))]).astype('f').ravel())
    me.color_attributes.active_color=a;me.color_attributes.active_color_index=0
def arr(seq,key,k=3,t='f'):
    out=np.empty((len(seq),k),dtype=t);seq.foreach_get(key,out.ravel());return out
def uvcharts(pts,faces,uv,category,kind,name):
    # Planar charts per signed dominant axis. Wall reveals additionally split by plane.
    if kind in ('glass','emit','mirror') or name.startswith(('МЧ •','ФП •','Подъезд • основание','Настил • основание','Вход • основание')):return
    if category in ['01'] and name.startswith(('П1','П2','П3','П4','П5','П6','П7','П8')):return
    if np.sort(np.ptp(pts,axis=0))[-2]<.04:return
    q=pts[faces]
    n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    axis=np.argmax(abs(n),axis=1)
    f=np.arange(len(axis))
    k=axis*2+(n[f,axis]>0)
    if category in ('02','03','06'):
        k+=np.rint(q[f,0,axis]*1000).astype(int)*8
    for ix in np.unique(k):
        rows=np.flatnonzero(k==ix)
        a=(ix%8)//2
        xy=q[rows][:,:,[j for j in range(3) if j!=a]]
        mi=xy.min((0,1));span=xy.max((0,1))-mi
        if span.min()<.035 or span.prod()<.007:continue
        if category in ('10','13') and ix%8==4 and (category=='10' or np.ptp(pts[:,2])<.003):continue
        if category=='06' and ix%8==5:continue
        if category=='10' and ix%8!=5 and name.startswith('Участок'):continue
        scale=1 if category not in ['07','10'] else (.52 if category=='10' else .42)
        if span[0]<span[1]:span=span[::-1];xy=xy[:,:,::-1];mi=mi[::-1]
        charts.append((span*scale,uv,rows,(xy-mi)/span))
def pack():
    # Shelf packing with descending short edge; six texels between adjacent islands.
    charts.sort(key=lambda i:-i[0][1])
    def test(ppm,apply=False):
        rows=[];height=8
        dims=np.maximum(3,np.ceil(np.array([c[0] for c in charts])*ppm).astype(int))
        for (w,h),(span,uv,ids,xy) in zip(dims,charts):
            i=next((j for j,(sx,sy,ht) in enumerate(rows) if sx+w+8<S and ht<h*1.35+15),-1)
            if i<0:
                if height+h+8>S or w+16>S:return False
                i=len(rows);rows.append([8,height,h]);height+=h+8
            x,y,_=rows[i];rows[i][0]+=w+8
            if apply:uv[ids]=(xy*(w-1,h-1)+(x+.5,y+.5))/S
        return True
    ppm=max(i for i in range(10,80) if test(i))
    assert test(ppm,True)
    print('CHARTS',len(charts),ppm,flush=True)
def simplify():
    for o in original:
        if o.type!='MESH':continue
        category=source[o.name];col=o.users_collection[0].name
        if col.startswith(('10.5','10.6','10.7','10.8')):continue
        if col=='Профиль покрытия':roof(o)
        for mod in list(o.modifiers):
            if mod.type=='BEVEL':
                if mod.width<.006 or category not in ('13','14'):o.modifiers.remove(mod)
                else:mod.segments=2
        n=len(o.data.polygons)
        if category in ('13','14') and n>=90:
            m=o.modifiers.new('Web','DECIMATE')
            m.ratio=.084 if o.name.startswith(('Вуаль','Льняная портьера')) else (.103 if n>3200 else (.39 if n>400 else .52))
    C.view_layer.update()
# Match the presentation scene and leave the shower opening clear.
art=[o for o in original if o.users_collection and o.users_collection[0].name.startswith('13.6 ') and o.name.startswith(('Рама','Паспарту','Графика')) and o.parent is None]
assert len(art)==10
for o in art:o.location.x-=.83
simplify()
dg=C.evaluated_depsgraph_get()
pivots=[[8.376,.248,0]]+[list(D.objects[f'Д{k} • петля Z'].matrix_world.translation) for k in range(2,8)]
doors={o.name:i for i in range(2,8) for o in D.objects[f'Д{i} • петля Z'].children_recursive}
doors.update({o.name:1 for o in original if o.name.startswith('Вход • ') and not o.name.startswith(('Вход • Коробка','Вход • основание'))})
colnames={'13.2':'hall','13.3':'living','13.4':'living','13.5':'living','13.6':'sand','13.7':'sage','13.8':'clay','13.9':'bath','13.10':'shower','13.11':'garage'}
for o in original:
    if o.type not in ('MESH','CURVE','FONT'):continue
    cat=source[o.name];sub=o.users_collection[0].name.split()[0]
    if sub in ('10.5','10.6','10.7','10.8'):
        if o.data.name not in plants:plants[o.data.name]=(make(o.data,sub),[])
        plants[o.data.name][1].append(o.matrix_world.copy())
        if sub=='10.5':obstacles.append([*o.location[:2],.22])
        continue
    if o.name in ('Газон • овсяница','Отмостка • щебень'):continue
    ev=o.evaluated_get(dg);me=ev.to_mesh()
    if not me or not len(me.polygons):continue
    matrix=np.asarray(o.matrix_world,dtype='f')
    p=positions(me)@matrix[:3,:3].T+matrix[:3,3]
    face=arr(me.loop_triangles,'vertices',3,'i')
    loops=arr(me.loop_triangles,'loops',3,'i')
    norms=arr(me.corner_normals,'vector')[loops]@np.linalg.inv(matrix[:3,:3])
    norms/=np.maximum(np.linalg.norm(norms,axis=2,keepdims=True),1e-10)
    if np.linalg.det(matrix[:3,:3])<0:face=face[:,::-1];norms=norms[:,::-1]
    inds=arr(me.loop_triangles,'material_index',1,'i').ravel() if len(me.materials)>1 else np.zeros(len(face),'i')
    group=colnames.get(sub,'base')
    if cat=='10':group='yard'
    if cat=='07':group='roof'
    if o.name in doors:group='door'+str(doors[o.name])
    if cat in ('02','03','06') or o.name.startswith('Крыльцо • контур'):
        refs[o.name]=[p.min(0).tolist(),p.max(0).tolist()]
    if o.name.startswith('Участок • граница'):site=p[:7,:2].tolist()
    lo=p.min(0);hi=p.max(0)
    if group in colnames.values() and lo[2]<1.32 and hi[2]>.23 and min(hi[:2]-lo[:2])>.085 and not o.name.startswith(('Ковёр','Дуга','Рама','Вуаль','Панно','Графика')):
        boxes.append([*lo[:2],*hi[:2]])
    for idx in np.unique(inds):
        mat=me.materials[idx];kind=style(mat)
        ff=face[inds==idx];nn=norms[inds==idx]
        unique,inv=np.unique(ff,return_inverse=True)
        ff=inv.reshape(-1,3)
        vv=p[unique]
        uv=np.zeros((len(ff),3,2),'f')
        if group not in ('roof',) and not group.startswith('door'):uvcharts(vv,ff,uv,cat,kind,o.name)
        targets[(group,kind)].append((vv,ff,nn,uv,np.tile(tone(mat),(len(vv),1))))
    ev.to_mesh_clear()
pack()
assets.mkdir(exist_ok=True,parents=True)
(assets/'limits.json').write_text(json.dumps(dict(bounds=site,doors=pivots,trees=obstacles,boxes=np.round(boxes,4).tolist()),separators=(',',':')))
(work/'ref.json').write_text(json.dumps(refs,ensure_ascii=False))
print('bounds',site,'doors',pivots,'colliders',len(boxes),flush=True)
# Delete only from the isolated background process. Output is always a new, independent blend.
assert Path(D.filepath).parent==root/'models'
for layer in list(s.view_layers)[1:]:s.view_layers.remove(layer)
D.batch_remove(ids=[o for o in D.objects if o.type not in ('LIGHT','CAMERA')])
for col in list(D.collections):
    if len(col.all_objects)==0:D.collections.remove(col)
groups={}
def add(group,name,me):
    if group not in groups:
        groups[group]=D.collections.new('Web • '+group)
        s.collection.children.link(groups[group])
    o=D.objects.new(name,me);groups[group].objects.link(o);return o
stats=collections.Counter()
for (group,kind),parts in sorted(targets.items()):
    m=D.meshes.new(group+'-'+kind)
    verts=[];faces=[];normals=[];cs=[];uvs=[];i=0
    for v,f,n,uv,rgb in parts:
        verts.append(v);faces.append(f+i);normals.append(n);uvs.append(uv);cs.append(rgb);i+=len(v)
    v=np.concatenate(verts);f=np.concatenate(faces)
    if group.startswith('door'):v-=np.array(pivots[int(group[4:])-1])
    m.from_pydata(v.tolist(),[],f.tolist());m.update()
    m.materials.append(material(kind))
    m.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    m.normals_split_custom_set(np.concatenate(normals).reshape(-1,3).tolist())
    attr(m,np.concatenate(cs))
    m.uv_layers.new(name='Light').data.foreach_set('uv',np.concatenate(uvs).astype('f').ravel())
    obj=add(group,group+'-'+kind,m)
    if group.startswith('door'):obj.location=pivots[int(group[4:])-1]
    stats[group]+=len(f)
for j,(key,(proto,matrices)) in enumerate(plants.items()):
    m=D.meshes.new(key);m.from_pydata(proto.pos,[],proto.faces)
    m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool));m.update()
    attr(m,proto.col);m.materials.append(material('leaf'))
    parent=add('plants','Plant%02d'%j,None)
    parent['label']=key
    for mat in matrices:
        ob=add('plants','Plant%02d-copy'%j,m);ob.parent=parent;ob.matrix_world=mat
        stats['plants']+=sum(len(f)-2 for f in proto.faces)
print('GEOMETRY',sum(stats.values()),stats,flush=True)
C.view_layer.update()
s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith('11 '))
s.render.resolution_x=1920;s.render.resolution_y=1080;s.cycles.samples=64
C.preferences.filepaths.save_version=0;C.preferences.filepaths.file_preview_type='NONE'
bpy.ops.object.select_all(action='DESELECT')
for area in C.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.shading.type='SOLID'
        sp.shading.color_type='VERTEX'
        sp.overlay.show_overlays=False
        sp.shading.show_shadows=False
        sp.region_3d.view_perspective='CAMERA'
        sp.region_3d.view_camera_zoom=16
D.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'models/house-web.blend'),compress=True)
