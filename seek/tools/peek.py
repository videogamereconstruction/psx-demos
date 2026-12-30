# peek.py NAME[_draft] COLS frame... -> out/z.png : pictures of a shot as graded for the console (gain, saturation from tools/movie.py)
import sys, os, numpy as np; from PIL import Image; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pack import curve, ROOT
from movie import GRADE, grade
n = sys.argv[1]; c = int(sys.argv[2]); F = [int(x) for x in sys.argv[3:]] or sorted(int(f[1:5]) for f in os.listdir(f'{ROOT}/bake/movies/{n}') if f.endswith('.npy')); g = GRADE[n.split('_')[0]]
P = [grade(np.load(f'{ROOT}/bake/movies/{n}/f{i:04d}.npy'), *g) for i in F]; P += [P[0] * 0] * (-len(P) % c); im = np.concatenate([np.concatenate(P[i:i + c], 1) for i in range(0, len(P), c)]); im = Image.fromarray((im * 255).astype(np.uint8)); k = 2 if im.width < 1400 else 1; im.resize((im.width * k, im.height * k), 0).save(ROOT + '/out/z.png')
