"""Costura do v8 IA aos 6,0 s: frames 179->180->181 o disco muda de forma/brilho de repente.
Mede o salto de baixa frequência (179->181) e o desvio do frame 180, para distribuir por 168..193."""
import subprocess as sp, numpy as np, cv2
SIG = 6.0
r = sp.run(['ffmpeg','-v','error','-ss',f'{178/30:.4f}','-i','/root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4','-frames:v','5',
            '-vf','scale=960:540:flags=area','-f','rawvideo','-pix_fmt','bgr24','-'], capture_output=True).stdout
a = np.frombuffer(r, np.uint8).reshape(-1, 540, 960, 3).astype(np.float32)
L = [cv2.GaussianBlur(x, (0, 0), SIG) for x in a]          # 178,179,180,181,182
J = (L[3] - L[1]) - ((L[1] - L[0]) + (L[4] - L[3]))         # salto 179->181 menos 2 passos normais
K = 0.5 * (L[1] + L[3]) - L[2]                              # pôr o 180 a meio do 179 e do 181
np.save('/root/seam/jump.npy', J.astype(np.float32)); np.save('/root/seam/mid.npy', K.astype(np.float32))
print('|J|', np.abs(J).mean(), '|K|', np.abs(K).mean())
