"""The scrap in two halves for rooms/movies.py: art/closet/note_top.png, note_bottom.png (RGBA). Run in psx/tools/venv-sound"""
import numpy as np
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
from scipy.ndimage import gaussian_filter as blur
R=Path(__file__).resolve().parents[1]; K=6; W,H=256*K,150*K; rng=np.random.default_rng(119)
y,x=np.mgrid[:H,:W].astype('f')/K; n=rng.normal(size=x.shape).astype('f'); soft=lambda s:(lambda a:a/a.std())(blur(n,s*K))
def rough(seed,amp,k):      # a torn line: slow waves and fibres
    g=np.random.default_rng(seed); m=W if k else H; a=sum(blur(g.normal(size=m),s*K)*np.sqrt(s*K)*q for s,q in ((9,2.2),(2.5,1.2),(.5,.5))); return amp*a/a.std()
tear=108+rough(3,2.3,1); edge=(x>4+rough(5,.9,0)[:,None])&(x<252+rough(6,.9,0)[:,None])&(y>4+rough(7,.8,1))&(y<146+rough(8,.8,1))
ink=Image.new('L',(W,H)); d=ImageDraw.Draw(ink); f=ImageFont.truetype(str(R/'art/hand/Schoolbell-Regular.ttf'),int(18.4*K))
for t,yy,lean in (('Seek me high and seek me low,',25,-.5),('seek me where no lamp will show.',55,.7),('Find me, and the game is through:',85,-.3),('I go home. The house keeps you.',126,.5)):
    g=f
    while g.getlength(t)>228*K:g=ImageFont.truetype(str(R/'art/hand/Schoolbell-Regular.ttf'),g.size-1)
    l=Image.new('L',(W,H)); ImageDraw.Draw(l).text((W/2,yy*K),t,font=g,anchor='mm',fill=255); ink=Image.fromarray(np.maximum(np.array(ink),np.array(l.rotate(lean,Image.BICUBIC,center=(W/2,yy*K)))))
i=np.array(ink,dtype='f')/255*(.88+.10*soft(1.2)).clip(.55,1)
v=1+.035*soft(.25)+.05*soft(3)+.06*soft(14)-.10*((x/128-1)**4+(y/75-1)**4)-.10*np.exp(-abs(x-126)/.5)-.07*np.exp(-abs(y%15-7)/.30)
def save(name,m,line,side):
    d=(y-line)*side; fibre=np.clip(1-abs(d)/1.6,0,1)*m       # where it is torn the inside of the paper shows, paler
    c=np.stack([v*.86,v*.76,v*.58],-1); c+=fibre[...,None]*.13; c=c*(1-i[...,None]*np.array([.90,.88,.80])); Image.fromarray((np.dstack([np.clip(c,0,1),blur(m.astype('f'),.5)])*255).astype('uint8')).save(R/f'art/closet/{name}.png')
save('note_top',edge&(y<tear),tear,1); save('note_bottom',edge&(y>=tear),tear,1)
