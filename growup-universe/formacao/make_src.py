"""Passo 1 da V9j: v8 com a costura (6 s) corrigida e a formação refeita (frames 0..305) -> /root/form/v8_form.mp4"""
import sys, subprocess as sp, numpy as np
sys.path.insert(0, '/root/seam'); sys.path.insert(0, '/root/form')
from seam_lib import seam
import form_lib as FORM
W, H = 3840, 2160; n = W * H * 3
rd = sp.Popen(['ffmpeg','-loglevel','error','-i','/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4','-f','rawvideo','-pix_fmt','bgr24','-'], stdout=sp.PIPE)
wr = sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
               '-c:v','libx264','-preset','veryfast','-crf','8','-x264-params','threads=2:rc-lookahead=10','-pix_fmt','yuv444p','/root/form/v8_form.mp4'], stdin=sp.PIPE)
f = 0
while True:
    b = rd.stdout.read(n)
    if len(b) < n: break
    if f <= 305:
        V = seam(f, np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32))
        b = np.clip(FORM.enhance(f, f / 30, V), 0, 255).astype(np.uint8).tobytes()
    wr.stdin.write(b); f += 1
    if f % 30 == 0: print(f, flush=True)
wr.stdin.close(); wr.wait(); print('ok', f)
