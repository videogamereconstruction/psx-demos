# A second pair of ears: asks a local audio model about a sound. ear.py music|speech "question" FILE.wav...   (Qwen2-Audio, MOSS-Music: checks only, nothing of them ends up in the film)
import os, sys; os.environ.setdefault('HF_HOME', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../tools/venv-sound-tmp/hf')); os.environ['HF_HUB_OFFLINE'] = '1'
from mlx_audio.stt.utils import load_model
m = load_model({'music': 'mlx-community/MOSS-Music-8B-Thinking-6bit', 'speech': 'mlx-community/Qwen2-Audio-7B-Instruct-4bit'}[sys.argv[1]])
for f in sys.argv[3:]: print('##', f, '\n', m.generate(f, prompt=sys.argv[2], max_tokens=700).text.strip(), flush=True)
