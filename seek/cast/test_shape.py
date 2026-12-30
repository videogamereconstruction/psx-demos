import sys, numpy as np, importlib
from PIL import Image
from meshkit import *
import preview as pv
name=sys.argv[1]; M=importlib.import_module(name+'_mesh'); m=M.build()
print(len(m.t),'tris',len(m.v),'verts',len(M.BONES),'bones')
import collections; print(dict(collections.Counter(m.part)))
export('out/%s.json'%name,m,[(n,p,h) for n,p,h in M.BONES],{},extra=dict(grip=dict(bone=6,pos=[.4,0,.8])))
a=np.full((256,128),1,np.uint8)
yy,xx=np.mgrid[:256,:128]; a=((xx//4+yy//4)%2+1).astype(np.uint8)
if not (len(sys.argv)>2 and sys.argv[2]=='tex'):
    im=Image.fromarray(a,'P'); im.putpalette([0,0,0,150,150,150,128,128,135]+[0]*759); im.save('out/check.png')
    pv.Model.__init__.__defaults__=('check.png',)
tall=1.12 if name=='jonas' else 1.66
pv.turn(name,None,0,tall,lit='flat',zoom=1,hold=False,out='shape_%s.png'%name,big=400) if False else None
mm=pv.Model(name); ims=[]
for ang in (0,45,90,135,180,270):
    cam=pv.around(ang,1100*tall/640,.62*tall,(0,0,.5*tall),f=1100,w=480,h=720)
    V,N,S,_=mm.pose(None); s=pv.Screen(480,720,(70,66,72)); 
    k=lambda P,Q: np.clip(.35+.9*np.maximum(0,Q@np.array(unit((np.sin(np.radians(ang+35)),np.cos(np.radians(ang+35)),.6))))[:,None]*np.ones(3),0,1.99)
    s.add(mm,V,N,cam,k); ims.append(s.draw(False))
pv.sheet(ims,3).save('work/shape_%s.png'%name)
pv.small(name,tall=tall,hold=False)
ims=[]
for ang in (0,30,60,90,180,300):
    cam=pv.around(ang,1100*.32/330,1.55 if name=='vera' else 1.03,(0,0,1.53 if name=='vera' else 1.0),f=1100,w=400,h=400); s=pv.Screen(400,400,(70,66,72)); s.add(mm,V,N,cam,pv.flat_light); ims.append(s.draw(False))
pv.sheet(ims,3).save('work/head_%s.png'%name)
