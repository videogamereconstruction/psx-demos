# pic.py OUT.png COLS t t t ... or from:to:frames : pictures of the last recorded take (out/seek_take.raw, made by ../tools/record.sh; run from the project folder) at film times
import sys; from PIL import Image, ImageDraw
f=open('out/seek_take.raw','rb'); N=350*240*3; F=[]
for a in sys.argv[3:]:
    if ':' in a: u,v,s=a.split(':'); F+=list(range(int(float(u)*60),int(float(v)*60),int(s)))
    else: F.append(int(float(a)*60))
c=int(sys.argv[2]); r=-(-len(F)//c); w=Image.new('RGB',(c*324,r*252)); d=ImageDraw.Draw(w)
for i,k in enumerate(F): f.seek(k*N); w.paste(Image.frombytes('RGB',(350,240),f.read(N)).crop((13,0,337,240)),(i%c*324,i//c*252+12)); d.text((i%c*324+2,i//c*252),'%.2f'%(k/60),fill=(255,255,0))
w.save(sys.argv[1])
