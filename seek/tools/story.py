"""Generate SEEK's paper and carved wood texture pages. Run in psx/tools/venv-sound."""
import numpy as np
from PIL import Image, ImageFont, ImageDraw
from scipy.ndimage import gaussian_filter as blur
rng=np.random.default_rng(119)
def grid(w,h):
    y,x=np.mgrid[:h,:w]
    return x,y,rng.normal(size=x.shape)
def pack(rgb):
    p=np.clip(np.round(rgb/8),0,31).astype('<u2')
    return (p[:,:,0]+32*p[:,:,1]+1024*p[:,:,2]).astype('<u2').tobytes()
def color(v,c): return v[...,None]*np.array(c)
def font(n): return ImageFont.truetype('art/hand/Schoolbell-Regular.ttf',n)
def grain(x,y,n):
    u=x+blur(n,(27,6))*130+2*np.sin(y/48+x/20)
    return 1+.065*n+.07*np.sin(u*2)+.09*np.sin(u/2)+.12*np.sin(u/7)+.07*np.sin(u/17)
def paper():
    x,y,n=grid(256,144)
    tear=106+np.interp(x,np.arange(0,265,8),rng.normal(0,3,34))+rng.normal(0,1.4,256)
    mask=(abs(x-127)<124+blur(n,(2,1))*2)&(abs(y-72)<69+n)
    p=Image.new('L',(256,144)); d=ImageDraw.Draw(p)
    for i,line in enumerate(['Seek me high and seek me low,','seek me where no lamp will show.','Find me, and the game is through:','I go home. The house keeps you.']):
        f=font(18)
        while f.getlength(line)>231: f=font(f.size-1)
        d.text((128,[20,50,80,122][i]),line,font=f,anchor='mm',fill=255,stroke_width=0)
    v=(1+.046*n+.26*blur(n,3)-.13*(x/128-1)**2-.18*np.exp(-abs(x-119)/2)-.13*(y%15==0))*(1-.97*np.array(p)/255)
    c=color(v,[231,205,159])
    return b''.join(pack(c*(mask&m)[...,None]) for m in (y<tear,y>=tear))
def home():
    x,y,n=grid(320,240)
    u=(x-160)*140/(y+35)+161
    floor=grain(u,y,n)*np.clip((u%50)*.65,.15,1)*np.clip((50-u%50)*.7,.35,1)
    floor*=np.clip((13500/(y+35)+(u//50%3)*50)%141,.38,1)
    light=np.exp(-np.maximum(0,y-77)/65)*np.clip((137-abs(u-161))/19,0,1)
    v=floor*(light*115+9)
    z=abs(x-160)
    door=grain(x,y,n)*(13+24*np.exp(-abs(y-78)/16))
    for a in [34,105]:
        door+=np.sign(z-a)*16*np.exp(-abs(z-a)/3)*(y<52)
    door+=np.sign(52-y)*15*np.exp(-abs(y-52)/3)*((z>34)&(z<105))
    door*=np.where(z>125,.35,1)
    v=np.where(y<78,door,v)
    v+=np.exp(-abs(y-78)/3)*np.clip((125-z)/5,0,1)*206
    v*=np.clip(1.2-((x-160)/192)**2-((y-110)/200)**2,.08,1)
    return pack(color(v,[.65,.84,1.1]))
from carving import bake
def marks(): return pack(bake())
paper_data=paper()
open('cd/INTRO.DAT','wb').write(home()+paper_data)
open('cd/STORY.DAT','wb').write(marks()+paper_data)
