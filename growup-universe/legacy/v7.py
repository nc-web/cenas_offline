import subprocess as sp, numpy as np, cv2
W, H, FPS = 3840, 2160, 30
X0, Y0, X1, Y1 = 1070, 1580, 2770, 2140
Z = np.load('text_zone2.npy')[..., None]
rd = sp.Popen(['ffmpeg', '-loglevel', 'error', '-i', 'GrowUp_Universe_Intro_B_FINAL_v6_4K.mp4', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=sp.PIPE)
out = sp.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                '-i', 'aud_master.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-x264-params', 'aq-mode=3',
                '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k',
                '-movflags', '+faststart', 'GrowUp_Universe_Intro_v7_4K_master.mp4'], stdin=sp.PIPE)
n = W * H * 3
for f in range(480):
    buf = rd.stdout.read(n)
    if len(buf) < n: break
    t = f / FPS
    k = min(max((t - 11.8) / 0.3, 0), 1)
    if k > 0:
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        R = fr[Y0:Y1, X0:X1].astype(np.float32)
        sh = R + 1.1 * (R - cv2.GaussianBlur(R, (0, 0), 2.2)) + 0.4 * (R - cv2.GaussianBlur(R, (0, 0), 6))
        fr[Y0:Y1, X0:X1] = np.clip(R * (1 - Z * k) + sh * Z * k + 0.5, 0, 255).astype(np.uint8)
        buf = fr.tobytes()
    out.stdin.write(buf)
out.stdin.close(); out.wait(); print('ok')
