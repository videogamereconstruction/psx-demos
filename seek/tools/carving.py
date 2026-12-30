"""Bake the interior wood and incisions in a single raking light, at 4x native resolution."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates

S=4
H,W=480*S,320*S
root=Path(__file__).resolve().parents[1]
def bake():
    rng=np.random.default_rng(9701)
    rand=rng.uniform
    y,x=np.mgrid[:H,:W].astype('f')/S
    cut=np.zeros_like(x)
    def score(a,b,r):
        # Pressure builds and tails off. A blade occasionally runs past a corner.
        p,q=a; u,v=b
        l=max(0,int((min(p,u)-6)*S)); h=min(W,int((max(p,u)+6)*S))
        top=max(0,int((min(q,v)-6)*S));bot=min(H,int((max(q,v)+6)*S))
        sl=np.s_[top:bot,l:h]
        dx,dy=u-p,v-q
        length=max(.01,np.hypot(dx,dy))
        t=((x[sl]-p)*dx+(y[sl]-q)*dy)/length
        cross=((y[sl]-q)*dx-(x[sl]-p)*dy)/length
        pressure=np.clip(np.minimum(t+rand(.4,3),length+rand(.6,3)-t)/min(5,length*.4+.5),0,1)**.55
        arc=np.sin(np.clip(t/length,0,1)*np.pi)
        cross+=arc*(rand(-.78,.78)+.12*np.sin(t*1.5))
        width=r*pressure*(1+.12*np.sin(t*.8+rand(0,6)))
        cut[sl]=np.maximum(cut[sl],width-abs(cross))
    def gouge(points,r=.84,reps=1,j=.45):
        a=np.array(points,dtype=float).reshape(-1,2)
        for i in range(reps):
            line=a+rng.normal(0,j,a.shape)
            for p,q in zip(line,line[1:]):score(p,q,r*rand(.73,1.17))
    def hatch(a,b,c,d,n,r=.52):
        for s in np.linspace(0,1,n):
            gouge([*(np.array(a)*(1-s)+np.array(b)*s),*(np.array(c)*(1-s)+np.array(d)*s)],r,j=1.25)
    # Wear, short blade slips and splits in the backing board.
    wear=np.random.default_rng(92)
    for _ in range(220):
        a,b=wear.uniform(5,315),wear.uniform(129,475)
        score((a,b),(a+wear.normal(0,3),b+wear.exponential(6)),wear.uniform(.18,.53))
    for a,b in [(20,239),(132,189),(282,329),(79,368),(299,445),(113,435),(151,263)]:
        gouge([a,b-17,a+1,b-2,a-1,b+9,a,b+35],.59)
    # Twenty clusters. Varying pressure, stopping and restarting at the plank joins.
    rng=np.random.default_rng(9701)
    for i,(a,b) in enumerate([(25,143),(49,141),(73,144),(97,140),(120,144),(146,143),(172,140),(195,144),(224,143),(253,138),(280,142),
                               (35,172),(62,171),(86,174),(111,169),(139,172),(164,168),(192,168),(231,165),(264,167)]):
        k=rand(4,5.2); lean=rand(-6,2); span=rand(15,24)
        for j in range(4):
            p=a+j*k+rand(-1,1)
            gouge([p,b+rand(-3,3),p+lean+rand(-1.5,1.5),b+span+rand(-3,4)],rand(.7,1.35),1+int(rand()<.35))
        gouge([a-4,b+span*.86,a+4*k,b+span*.25],rand(.68,1.24))
    tally=cut.copy()
    cut.fill(0)
    # First, a small hunched shape behind the half-open door.
    def frame(a,b,w,h):
        gouge([a,b+h,a+2,b,a+w,b-3,a+w+2,b+h-2,a-2,b+h],1.04,2)
        gouge([a+2,b,a-14,b-6,a-17,b+h+7,a,b+h],.92)
        for i in range(6):gouge([a-14,b+7+i*9,a,b+10+i*8],.54)
        gouge([a+w-4,b+2,a+w-3,b+h-3],.54)
    frame(53,206,43,63)
    gouge([60,260,62,247,69,238,68,230,73,225,79,226,83,232,81,239,76,241,85,244,88,257,92,262,78,260,72,264,60,260],.85,2)
    gouge([65,247,74,254,81,245,84,259],.85)
    hatch((70,229),(78,225),(70,237),(82,232),8)
    hatch((66,243),(71,242),(62,259),(72,259),6)
    def boy(a,b,mirror=1):
        def path(p,r=.9,n=1):gouge([(a+mirror*i,b+j) for i,j in zip(p[::2],p[1::2])],r,n)
        path([-4,12,-6,5,-3,0,3,-1,6,3,5,8,3,11,-2,12],1,2)
        for i in range(-5,5):path([i,1,i-2,rand(4,8)],.65)
        path([-2,12,-8,16,-10,29,-6,30,-5,22,-6,33,6,33,4,15,1,12],.93,2)
        path([4,15,9,21,16,18,10,25,5,24])
        path([-6,34,-5,49,-10,51,-3,51,0,37,4,50,10,50,7,48,6,33],.98)
        for i in [-4,-1,2,4]:path([i,16,i-2,32],.54)
    boy(178,217)
    # A head too high for the boy. Dark hatch strokes run out into the grain.
    gouge([199,258,204,216,214,204,213,193,219,192,226,193,224,207,242,218,251,257,244,240,232,223,239,266,210,271,214,220,198,258],1.03,2)
    hatch((215,197),(226,193),(215,213),(222,210),11,.83)
    hatch((210,213),(232,215),(211,269),(239,266),22,.84)
    hatch((207,218),(215,208),(194,242),(200,254),7)
    hatch((229,210),(240,218),(243,249),(257,263),8)
    def woman(a,b,arm):
        def path(p,r=.9,n=1):gouge([(a+i,b+j) for i,j in zip(p[::2],p[1::2])],r,n)
        path([-9,18,-7,5,-2,0,4,1,7,6,5,14,2,16,6,19,6,27,14,53,1,55,-16,53,-7,26,-8,18],.94,2)
        hatch((a-6,b+4),(a+1,b+1),(a-13,b+24),(a-4,b+20),8)
        hatch((a-6,b+27),(a-1,b+34),(a-15,b+52),(a+2,b+53),7)
        path([-6,54,-6,62,-11,64,-3,64,-1,54,3,64,8,63,5,62,6,54])
        path([-9,19,-16,36,-8,29])
        if arm:path([5,18,15,26,27,20,16,30,8,27],1.1)
        else:path([6,19,13,30,8,37])
    def lamp(a,b):
        gouge([a-6,b+7,a,b,a+6,b+7,a+5,b+20,a-5,b+20,a-6,b+7,a+6,b+7],1,2)
        gouge([a-1,b+10,a,b+17],1.5)
        for t in [-1.1,-.45,.3,.95,1.75,2.65]:
            gouge([a+9*np.cos(t),b+13+9*np.sin(t),a+16*np.cos(t),b+13+16*np.sin(t)],.65)
    woman(74,285,True); lamp(101,306)
    frame(175,281,48,72); woman(199,286,False)
    boy(265,298,-1);lamp(247,316)
    cut=np.maximum(tally,cut*1.33)
    # Hand-cut lettering. Each change of direction is another knife stroke.
    letters=[
        [49,398,40,397,30,408,28,423,34,430,47,424],
        [68,395,58,400,54,419,57,428,65,426,73,407,71,397,65,395],
        [79,431,86,394,94,418,105,396,103,430],
        [132,396,116,398,111,430,128,424],[114,412,126,408],
        [153,427,159,392,174,395,172,403,157,410,172,410,176,420,155,427],
        [183,425,199,388,204,426],[187,416,205,412],
        [233,395,223,393,214,405,213,419,219,427,233,421],
        [242,430,247,391],[271,389,245,410,264,429]]
    for p in letters:
        gouge(p,1.52,2,.62)
        gouge(p,.55,1,1.32)
    # Displaced edges, raised burrs and fine splinters along the wood fibres.
    n=rng.normal(size=x.shape).astype('f')
    grain=blur(n,(7,.65))
    cut=np.maximum(0,cut+np.minimum(cut*4,1)*(n*.11+grain*.75))
    fresh=np.clip((y-378)/8,0,1)
    exposed=np.clip(cut*4,0,1)
    height=-cut+blur(exposed,2)*.22
    gy,gx=np.gradient(height*S)
    light=np.clip((.83*gx+.44*gy+.32)/np.sqrt(1+gx*gx+gy*gy),0,1)
    def scan(kind):
        a=np.asarray(Image.open(root/f'assets/dark_wood/dark_wood_{kind}_1k.jpg').convert('L'),dtype='f')
        return map_coordinates(a,[x*2.9+20,y*2.08],order=1)
    albedo=scan('diff')
    grainmap=np.clip((albedo-albedo.mean())/albedo.std(),-2.5,2.5)
    stock=54+grainmap*12+grain*35+n*3
    disp=scan('disp')
    stock+=np.clip(np.gradient(disp,axis=1)*.9,-15,15)
    for join in [15,130,284]:
        d=x-join+grain*.48+.5*np.sin(y/75)
        stock*=1-.85*np.exp(-abs(d)/1.2)
        stock+=22*np.exp(-abs(d-1.65)/.65)
    # A thin faded stain around the weathered cuts. Fresh wood catches more light.
    v=stock*(1-.36*blur(exposed,3))
    v=v*(1-exposed)+exposed*(15+fresh*13+(195+fresh*114)*light+grainmap*8+grain*44)
    v+=exposed*(1-fresh)*16
    v+=np.maximum(0,light-.32)*(1-exposed)*77
    v*=1-.65*np.exp(-abs(y-124)/10)
    v*=.74+.26*np.clip((np.sin((y+.19*x)/15)+.52)*4,0,1)
    v*=np.clip(1.21-((x-160)/195)**2,.22,1.12)
    v*=np.clip((480-y)/31,0,1)
    shelf=np.array([137,93,80,77,68,62,57,32,25,15,65,82,47,38,33,27,25,17,13,8,5])
    v[103*S:124*S]=shelf.repeat(S)[:,None]*(1+.11*grainmap[:W,:21*S].T)
    v-=32*np.exp(-((x-160)/56)**2-((y-100)/8)**2)
    a=v.reshape(480,S,320,S).mean(axis=(1,3))
    return a[...,None]*np.array([1,.94,.85])
