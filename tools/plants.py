"""Лёгкие объёмные прототипы для сада. Для исходной топологии объектов в house.blend."""
from math import sin, cos, tau, sqrt
from random import Random
import numpy as np
from mathutils import Vector as V

Z = V((0,0,1))
O = V((0,0,0))

def polar(a, r=1, h=0):
    return V((r*cos(a),r*sin(a),h))

class Plant:
    def __init__(self, me):
        self.r = Random(me.name)
        xyz = np.empty(3*len(me.vertices), 'f')
        me.vertices.foreach_get('co', xyz)
        self.source = xyz.reshape(-1,3)
        self.palette = {m.name.split(' | ')[-1]: V(m.diffuse_color[:3]) for m in me.materials}
        self.pos, self.col, self.faces = [], [], []

    def color(self, prefix):
        return self.r.choice([c for n,c in self.palette.items() if n.startswith(prefix)])

    def add(self, pts, faces, color, weights=None):
        k = len(self.pos)
        self.pos.extend(tuple(p) for p in pts)
        self.col.extend(tuple(color*w) for w in (weights or [1]*len(pts)))
        self.faces.extend(tuple(k+j for j in face) for face in faces)

    def trunk(self, section, n, color, sides):
        # Сокращаем число рёбер сечения, сохраняем ось, толщину и изгиб исходной ветви.
        rings = section.reshape(-1,n,3)
        pts,faces = [],[]
        for i,ring in enumerate(rings):
            pts.extend(ring[np.arange(sides)*n//sides])
            if not i: continue
            for j in range(sides):
                a = (i-1)*sides + j
                b = (i-1)*sides + (j+1)%sides
                faces.extend([(a,b,b+sides),(b+sides,a+sides,a)])
        self.add(pts,faces,color)

    def leaf(self, p, q, width, color):
        v = q-p
        perp = V((-v.y,v.x,0)).normalized()
        if perp.length < .1: perp = V((1,0,0))
        w = (perp+Z*self.r.uniform(-.42,.42))*width
        m = p+v*.45
        self.add((p,m-w,q,m+w),[(0,1,2),(0,2,3)],color,[.62,.92,1.14,1])

    def spike(self,p,q,width,color):
        w = (q-p).orthogonal().normalized()*width
        self.add((p-w,p+w,q),[(0,1,2)],color,[.58,.65,1.22])

    def head(self,p,size,color,n=5):
        x,y,z = size
        pts = [p-Z*z,p+Z*z]
        faces = []
        rot = self.r.uniform(0,tau)
        for i in range(n):
            a = rot+i*tau/n
            pts.append(p+V((x*cos(a),y*sin(a),z*self.r.uniform(-.33,.33))))
            u,v = 2+i, 2+(i+1)%n
            faces += [(0,v,u),(1,u,v)]
        self.add(pts,faces,color,[.45,1.2]+[self.r.uniform(.78,1.05) for _ in range(n)])

    def bloom(self, p, s, color):
        # Два смещённых венчика и небольшие группы лепестков по поверхности.
        pts = [p-Z*s*.74, p+Z*s]
        faces = []
        rot = self.r.uniform(0,tau)
        weights = [.5,1.08]
        n = 7
        for k in range(2):
            for i in range(n):
                a = rot+(i+.5*k)*tau/n
                h = (-.29,.53)[k]+self.r.uniform(-.135,.135)
                pts.append(p+polar(a,s*sqrt(1-h*h)*self.r.uniform(.91,1.05),s*h))
                weights.append(self.r.uniform(.60,.84) if not k else self.r.uniform(.84,1.1))
        for i in range(n):
            u,v = 2+i, 2+(i+1)%n
            faces += [(0,v,u),(u,v,u+n),(u+n,v,v+n),(u+n,v+n,1)]
        self.add(pts,faces,color,weights)
        for i in range(8):
            a,h = i*2.39996+rot, i*.134-.1
            r = polar(a,sqrt(1-h*h),h)
            q = p+r*.90*s
            x = polar(a+tau/4,.34*s)
            y = r.cross(x)
            center = q+r*.18*s
            self.add((q-x,q+y,center,q+x,q-y),[(0,2,1),(3,2,4)],
                     color,[.92,1.2,.62,1.14,1])

    def hedge(self):
        # Несколько колец повторяют мягко подстриженную прямоугольную форму.
        pts,faces,weights = [],[],[]
        n = 16
        for k,(h,r) in enumerate(((.048,.91),(.32,1),(.85,1),(.925,.86))):
            for j in range(n):
                a = j*tau/n
                x,y = cos(a),sin(a)
                w = r*self.r.uniform(.97,1.03)/(abs(x)**7+abs(y)**7)**(1/7)
                pts.append(V((x*.46*w,y*.33*w,h+self.r.uniform(-.037,.037))))
                weights.append((.42,.74,.92,1.07)[k]*self.r.uniform(.72,1.16))
                if k:
                    u,v = (k-1)*n+j, (k-1)*n+(j+1)%n
                    faces += [(u,v,v+n),(v+n,u+n,u)]
        pts.append(Z*.951)
        weights.append(1)
        for j in range(n):
            faces.append((3*n+j,3*n+(j+1)%n,4*n))
        self.add(pts,faces,self.color('Граб'),weights)

    def tree(self, kind):
        multi, branches = {'Берёза':(3,14),'Липа':(1,28),'Клён':(3,9),'Яблоня':(2,13)}[kind]
        birch = kind=='Берёза'
        bark = self.color('Береста' if birch else 'Кора')
        twigs = self.color('Побеги')
        count = 36 if kind=='Клён' else 12
        u = self.r.uniform
        i = 0
        for _ in range(multi):
            for _ in range(9):
                self.trunk(self.source[i:i+18],6,bark,3)
                i += 18
            self.trunk(self.source[i:i+120],10,bark,8)
            i += 120
            if birch:
                for _ in range(52):
                    self.add(self.source[i:i+3],[(0,1,2)],self.color('Черточки'))
                    i += 3
            for _ in range(branches):
                self.trunk(self.source[i:i+24],6,bark,4)
                i += 24
                for _ in range(8):
                    # Вторичные оси и 7 групп листьев. В каждой оставляем две крупные лопасти.
                    stem = self.source[i:i+12].reshape(3,4,3).mean(1)
                    self.leaf(V(stem[0]),V(stem[2]),.014,twigs)
                    i += 12
                    for j in range(7):
                        b,m,t = map(V,self.source[i:i+9].reshape(3,3,3).mean(1))
                        i += 9+5*count
                        v = t-b
                        w = V((-v.y,v.x,0)).normalized()
                        tone = self.color('Крона')
                        size = .115 if birch else .138
                        self.leaf(b, t+v*.18, size*u(.6,1.2), tone)
                        self.leaf(m-v*.19, t+w*size*u(-1.6,1.6)+Z*u(-.17,.19),
                                  size*.77, self.color('Крона'))
        assert i == len(self.source)

    def bush(self,kind):
        box = kind=='Граб'
        spire = kind=='Можжевельник'
        prefix = {'Граб':'Граб','Спирея':'Молодой','Тис':'Хвоя','Можжевельник':'Хвоя'}[kind]
        tips = self.source.reshape(-1,84,3)[:,6:9].mean(1)
        if box:
            self.hedge()
        elif spire:
            for i in range(4):
                r = .232 - .037*i
                self.head(V((0,0,.19+.205*i)),(r,r,.261),self.color(prefix),7)
        else:
            self.head(V((0,0,.245)),(.435,.435,.346),self.color(prefix),10)
        for tip in (tips if box else tips[::2]):
            p = V(tip)
            if box:
                # На внешнем слое размеры и поворот листьев меняются вдоль изгороди.
                u = self.r.uniform
                if p.z>.89:
                    p.z = .935
                    q = p+polar(u(0,tau),.131,u(.039,.104))
                    self.leaf(p-Z*.055,q,.063,self.color(prefix))
                else:
                    p.y = (.34 if p.y>0 else -.34)
                    q = p+V((u(-.11,.11),p.y*u(.09,.25),u(.069,.165)))
                    self.leaf(V((p.x,p.y*.89,p.z-.061)),q,.069,self.color(prefix)*(.72+.49*p.z))
                continue
            a = self.r.uniform(0,tau)
            s = .094 if spire else .136
            c = self.color(prefix)*(.75+.4*p.z)
            self.leaf(p*.56, p+polar(a,s*.62,s*.44), s*.55,c)
            self.spike(p*.73, p+polar(a+2.2,s*.60,s*.5), s*.42,c)

    def flower(self,kind):
        if kind=='Гортензия':
            for part in self.source.reshape(19,-1,3)[::2]:
                tip = V(part[8:12].mean(0))
                self.spike(O,tip,.009,self.color('Побеги'))
                for j,leaf in enumerate(part[12:62].reshape(10,5,3)):
                    self.leaf(V(leaf[0]),V(leaf[-1]),.072,self.color('Тёмная'))
                prefix = 'Гортензия' if 'Гортензия 1' in self.palette else 'Пудровая'
                s = float(np.percentile(np.linalg.norm(part[62:]-tip[:],axis=1),70))
                self.bloom(tip,s*1.04,self.color(prefix))
        elif kind in ('Шалфей','Котовник'):
            for part in self.source.reshape(38,-1,3)[::2]:
                b,t = V(part[:3].mean(0)),V(part[3:6].mean(0))
                self.spike(b,t,.005,self.color('Стебли'))
                for leaf in part[6:51].reshape(9,5,3)[::2]:
                    self.leaf(V(leaf[0]), V(leaf[4]),.026,self.color('Сизая'))
                self.head(b.lerp(t,.85),(.018,.018,(t.z-b.z)*.177),self.color(kind),3)
        else:
            for part in self.source.reshape(18,-1,3)[::2]:
                t = V(part[6:9].mean(0))
                self.spike(O,t,.005,self.color('Стебли'))
                for leaf in part[9:44].reshape(7,5,3)[::2]:
                    self.leaf(V(leaf[0]), V(leaf[4]),.033,self.color('Тёмная'))
                c = self.color('Эхинацея' if kind=='Эхинацея' else 'Молочные')
                for leaf in part[44:114].reshape(14,5,3)[::2]:
                    self.leaf(t,V(leaf[4]),.017,c)
                self.head(t,(.019,.019,.019),self.color('Серединки'),4)

    def grass(self,kind):
        n = 195 if kind=='Вейник' else 121
        for blade in self.source[:n*11].reshape(-1,11,3)[::3]:
            # Трёхгранная дуга травинки.
            a,b,c,d,e = map(V,blade[[0,1,6,7,10]])
            self.add((2*a-b,2*b-a,2*c-d,2*d-c,e),[(0,2,1),(1,2,3),(2,4,3)],
                     self.color('Осока'),[.48,.48,.95,.97,1.18])
        if n==195:
            for part in self.source[n*11:].reshape(41,-1,3)[::3]:
                p,t = V(part[:3].mean(0)),V(part[3:6].mean(0))
                self.spike(p,t,.004,self.color('Осока'))
                self.leaf(p.lerp(t,.77),t+Z*.048,.02,self.color('Колоски'))

def make(me,group):
    p = Plant(me)
    kind = me.name.split(' • ')[0]
    {'10.5':p.tree,'10.6':p.bush,'10.7':p.flower,'10.8':p.grass}[group](kind)
    return p
