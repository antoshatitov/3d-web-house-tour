"""Дубль II. Путь по обмерам, проезды на деталях, фокус и адаптация глаза."""
from base_route import build as first,FPS
import numpy as np
from math import *
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
def soften(v,sd):
    k=int(3*sd)
    h=np.exp(-.5*(np.arange(-k,k+1)/sd)**2)
    return np.convolve(np.pad(v,k,mode='edge'),h/h.sum(),'valid')
def build():
    path,old=first()
    segments=[]; data=[]; last=0
    def add(name,a):
        nonlocal last
        data.append(a)
        segments.append((f'{len(data):02d}   {name}',last+1,last+len(a)))
        last+=len(a)
    def walk(name,start,end,factor,focus=4.2,iris=6.3,ev=-.21):
        v=path[start-1:end]
        n=round(len(v)*factor)
        u=np.linspace(0,1,n)
        t=(.78*u+.22*smooth(u))*(len(v)-1)
        w=np.array([np.interp(t,np.arange(len(v)),col) for col in v.T]).T
        for j in range(6):w[:,j]=soften(w[:,j],[3,3,3.8,5.1,5.8,5.2][j])
        w[:,5]*=1.023
        e=np.full(n,ev)
        if start<1775<end:
            e+=.43*smooth((t+start-1758)/55)-.17*smooth((t+start-1813)/56)
        add(name,np.column_stack([w,np.full(n,focus),np.full(n,iris),e]))
    def dolly(name,dur,p,q,a,b,lens,ap,ev=-.035):
        u=np.linspace(0,1,round(FPS*dur))
        w=(.14*u+.86*smooth(u))[:,None]
        eye=p*(1-w)+q*w
        target=a+(np.array(b)-a)*smooth((u[:,None]-.16)/.74)
        d=target-eye
        yaw=np.degrees(np.unwrap(np.arctan2(d[:,0],d[:,1])))
        pitch=np.degrees(np.arctan2(d[:,2],np.linalg.norm(d[:,:2],axis=1)))
        add(name,np.column_stack([eye,yaw,pitch,np.full(len(w),lens),np.tile(data[-1][-1,6:13],(len(w),1)),np.linalg.norm(d,axis=1),np.full(len(w),ap),np.full(len(w),ev)]))
    walk('Вечер в доме',1,156,1.22,15)
    dolly('Гортензии у дорожки',4.5,[14.96,-3.04,.93],[14.25,-2.87,.71],[14.66,-1.37,.215],[14.49,-1.28,.222],48,3.8,-.25)
    walk('По дорожке к террасе',157,636,1.13,5)
    walk('Сад и лужайка',637,2038,1.13,4.7,7.1)
    for i,rate in [(3,1.24),(4,1.16),(5,1.23),(6,1.22),(7,1.23),(8,1.24),(9,1.24),(10,1.20),(11,1.26)]:
        label,a,b=old[i]
        walk(label[5:],a,b,rate,2.4 if i<8 or i==9 else 3.2,5.6,-.005 if i in (3,6) else -.065)
        if i==5:dolly('Лён и тёплое стекло',4.7,[6.74,8.39,1.32],[6.57,8.12,1.19],[4.97,8.82,1.26],[5.14,8.37,.91],38,3.6)
        if i==8:dolly('Солнечный свет на букле',4.3,[10.70,4.85,1.14],[10.54,4.59,1.06],[11.64,4,.72],[11.72,3.46,.75],44,3.2)
        if i==9:dolly('Керамика и свет',4.2,[13.75,7.41,1.07],[13.93,7.06,1.17],[12.58,6.45,.84],[12.66,6.75,.93],51,3.8)
        if i==10:dolly('Сервировка в контровом свете',5.0,[12.76,3.76,1.16],[12.86,3.35,1.08],[13.74,3.62,.837],[14.01,3.27,.974],47,3.8,-.16)
    return np.vstack(data),segments
def anchors(arr,cuts):
    keys=[]
    for nm,a,b in cuts:
        v=arr[a-1:b]
        inside=v[:,1].min()>=1 and v[:,0].max()<16
        steps=np.linalg.norm(np.diff(v[:,:3],axis=0),axis=1)
        rot=abs(np.diff(v[:,3]))+abs(np.diff(v[:,4]))*.6
        doors=abs(np.diff(v[:,6:13],axis=0)).max(1)
        cost=np.maximum.reduce([steps/np.where(v[:-1,5]>40,.22,.79 if inside else 1.65),rot/17,doors/31,np.full(len(rot),1/70)])
        if 'Сад' in nm:cost=np.maximum(cost,np.where(v[1:,1]<2.6,steps/1.,0.))
        c=np.cumsum(np.r_[0,cost])
        keys+=list(np.rint(np.interp(np.linspace(0,c[-1],ceil(c[-1])+1),c,np.arange(a,b+1))).astype(int))
    return np.asarray([i for i in keys if i<191]+[191,225,244,264,298]+[i for i in keys if i>298])
if __name__=='__main__':
    a,c=build(); print(len(a),len(anchors(a,c)),c); print('door',np.where(a[:,6]<-10)[0][0])
