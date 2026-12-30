"""rebuilds everything in out/ : textures first, then meshes with animations"""
import subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
for s in ('lamp.py', 'people_tex.py', 'make_vera.py', 'make_jonas.py', 'props.py', 'check_files.py'): print('--', s, flush=True); subprocess.run([sys.executable, s], check=True)
