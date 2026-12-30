# Speaks the child's lines with a voice that is only a written description (Qwen3-TTS 1.7B VoiceDesign, Apache 2.0): nobody is copied. Run with ../tools/venv-sound/bin/python sound/tts.py SET SEED...
import sys, glob, os, time, numpy as np, soundfile as sf, mlx.core as mx
from mlx_audio.tts.utils import load_model
CHILD = "The voice of a seven year old boy. Small, light, high pitched and clear child's voice with a soft breathy edge. He speaks quietly, plainly and unhurried, with flat falling intonation, as if counting to himself with his face against a wall. No drama, no acting."
SETS = {
 'count': (CHILD, "Ninety-seven. Ninety-eight. Ninety-nine. One hundred. Ready or not, here I come."),
 'turn': (CHILD, "My turn. One. Two. Ten. Twenty. Thirty. Fifty. Seventy. Ninety-eight. Ninety-nine. One hundred."),
 'all': (CHILD, "Ninety-seven. Ninety-eight. Ninety-nine. One hundred. Ready or not, here I come. Found you. My turn. One. Two. Ten. Twenty. Thirty. Fifty. Seventy. Ninety-eight. Ninety-nine. One hundred."),
 'rhyme': (CHILD.split(' He speaks')[0] + " He recites a little rhyme that he made up himself, quietly, plainly and unhurried, almost singing it, with flat falling line ends. No drama, no acting.", "Seek me high, and seek me low. Seek me where no lamp will show. Find me, and the game is through. I go home. The house keeps you. Ready or not, here I come. Found you."),
 'rhyme2': (CHILD, "Seek me high and seek me low. Seek me where no lamp will show. Find me, and the game is through. I go home. The house keeps you. Ready or not, here I come. Found you."),
 'fives': (CHILD, "Five. Ten. Fifteen. Twenty. Twenty-five. Thirty. Thirty-five. Forty. Forty-five. Fifty. Fifty-five. Sixty. Sixty-five. Seventy. Seventy-five. Eighty. Eighty-five. Ninety. Ninety-five. One hundred."),
 'fives2': (CHILD, "Five... Ten... Fifteen... Twenty... Twenty-five... Thirty... Thirty-five... Forty... Forty-five... Fifty... Fifty-five... Sixty... Sixty-five... Seventy... Seventy-five... Eighty... Eighty-five... Ninety... Ninety-five... One hundred."),
 'giggle': ("The voice of a seven year old boy, small, light and high pitched. He is hiding and cannot hold back a short, soft, breathy giggle.", "Hihihi! Hehehe. Hihi!"),
 'whisper': ("A seven year old child whispering very quietly and very close to the ear, only breath, no voice, slow and tender.", "Found you."),
}
if __name__ == '__main__':
    m = load_model(glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--mlx-community--Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16/snapshots/*'))[0])
    for name in sys.argv[1].split(','):
        for s in map(int, sys.argv[2:]):
            mx.random.seed(s); t = time.time(); r = list(m.generate_voice_design(text=SETS[name][1], instruct=SETS[name][0], language='English')); a = np.concatenate([np.array(x.audio, np.float32).ravel() for x in r])
            sf.write('sound/takes/%s_%d.wav' % (name, s), a, r[0].sample_rate); print(name, s, '%.1f s of sound in %.1f s' % (len(a) / r[0].sample_rate, time.time() - t), flush=True)
