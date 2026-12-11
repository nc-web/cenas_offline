"""Mapa de 'onde há partículas' no v8 (energia do passa-alto), 480x270 por frame, frames 0..299."""
import subprocess as sp, numpy as np, cv2
W, H = 3840, 2160
p = sp.Popen(['ffmpeg','-v','error','-i','/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4','-frames:v','300','-vf','scale=1920:1080:flags=area',
              '-f','rawvideo','-pix_fmt','gray','-'], stdout=sp.PIPE)
out = np.zeros((300, 270, 480), np.float16)
for i in range(300):
    g = np.frombuffer(p.stdout.read(1920 * 1080), np.uint8).reshape(1080, 1920).astype(np.float32)
    hp = np.abs(g - cv2.GaussianBlur(g, (0, 0), 2.5))
    e = cv2.resize(hp, (480, 270), interpolation=cv2.INTER_AREA)
    out[i] = cv2.GaussianBlur(e, (0, 0), 4)
np.save('/root/form/energy.npy', out)
print(np.percentile(out[120].astype(np.float32), [50, 90, 99]))
