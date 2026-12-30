# octave bands per section of out/sound-film.wav, dB below the loudest band
import sys; sys.path.insert(0,'sound'); from lib import *
a,r=sf.read('out/sound-film.wav')
for n,s,e in (('title',12.5,20),('hall',27,42),('dinner',58,67),('corridor',79,86),('box',114,126),('candles',157,164),('waltz A',166.3,175),('waltz B',175.2,179),('chase',190,200),('end',213,221)):
    w=a[int(s*44231):int(e*44231)]; z=w.mean(1); P=np.abs(np.fft.rfft(z*np.hanning(len(z))))**2; f=np.fft.rfftfreq(len(z),1/44100); c=[31,63,125,250,500,1000,2000,4000,8000]; L=[10*np.log10(P[(f>x/2**.5)&(f<x*2**.5)].sum()) for x in c]; print('%-9s'%n,' '.join('%5.0f'%(l-max(L)) for l in L),' width %.2f'%((w[:,0]-w[:,1]).std()/(w[:,0]+w[:,1]).std()))
