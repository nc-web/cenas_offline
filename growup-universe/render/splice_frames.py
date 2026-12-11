"""Re-renderiza só as frames F0..F1 de um intro já feito e volta a codificar o ficheiro (com o áudio original)."""
import sys, subprocess as sp, numpy as np
mod, src, dst, F0, F1 = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
V8 = sys.argv[6] if len(sys.argv) > 6 else '/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4'   # fonte (opcional)
sys.argv=['x','']
sys.path.insert(0,'/root/y')
R=__import__(mod); R.init()
W,H=3840,2160; n=W*H*3
rd=sp.Popen(['ffmpeg','-loglevel','error','-i',src,'-f','rawvideo','-pix_fmt','bgr24','-'],stdout=sp.PIPE)
v8=sp.Popen(['ffmpeg','-loglevel','error','-i',V8,'-f','rawvideo','-pix_fmt','bgr24','-'],stdout=sp.PIPE)
wr=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-i',src,'-map','0:v','-map','1:a','-c:a','copy',
             '-c:v','libx264','-preset','slow','-crf','15','-x264-params','aq-mode=3:rc-lookahead=15:threads=2','-pix_fmt','yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',dst],stdin=sp.PIPE)
for f in range(480):
    a=rd.stdout.read(n); b=v8.stdout.read(n)
    if F0<=f<=F1: a=R.job_intro((f,b))
    wr.stdin.write(a)
wr.stdin.close(); wr.wait(); print('ok', dst)
