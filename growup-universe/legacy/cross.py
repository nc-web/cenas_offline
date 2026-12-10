import subprocess as sp, numpy as np, cv2
W, H, w, h, FPS = 3840, 2160, 1920, 1080, 30
# official logo at native 4K, same placement as the 1080p art (x 425..1487, y 140 -> doubled)
src = cv2.imread('logo4x.png', cv2.IMREAD_UNCHANGED).astype(np.float32)
lw = (1487 - 425 + 1) * 2; lh = int(round(src.shape[0] * lw / src.shape[1]))
a = src[..., 3:] / 255; pm = cv2.resize(src[..., :3] * a, (lw, lh), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (lw, lh), interpolation=cv2.INTER_AREA)
PM = np.zeros((H, W, 3), np.float32); A4 = np.zeros((H, W), np.float32)
PM[280:280 + lh, 850:850 + lw] = pm; A4[280:280 + lh, 850:850 + lw] = a
DET = PM - cv2.resize(cv2.resize(PM, (w, h), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_LANCZOS4)
DET *= cv2.GaussianBlur(cv2.dilate((A4 > 0.02).astype(np.float32), np.ones((5, 5), np.uint8)), (0, 0), 2)[..., None]
M = np.load('M.npy').astype(np.float64); M[:, 2] *= 2
r3 = sp.Popen(['ffmpeg', '-loglevel', 'error', '-i', 'd3.mp4', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=sp.PIPE)
r2 = sp.Popen(['ffmpeg', '-loglevel', 'error', '-i', 'v4.mp4', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=sp.PIPE)
out = sp.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                '-i', 'v4.mp4', '-map', '0:v', '-map', '1:a', '-vf', 'noise=c0s=1.5:allf=t,format=yuv420p',
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-x264-params', 'aq-mode=3',
                '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'copy', '-t', '16',
                '-movflags', '+faststart', 'GrowUp_Universe_Intro_3D_v4_4K.mp4'], stdin=sp.PIPE)
T0, T1 = 9.93, 10.13
n3, n2 = W * H * 3, w * h * 3
for f in range(480):
    b3 = r3.stdout.read(n3); b2 = r2.stdout.read(n2)
    if len(b3) < n3 or len(b2) < n2: break
    t = f / FPS
    k = min(max((t - T0) / (T1 - T0), 0), 1); k = k * k * (3 - 2 * k)
    if k > 0:
        B = cv2.resize(np.frombuffer(b2, np.uint8).reshape(h, w, 3), (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        d = min(max((t - 11.95) / 0.45, 0), 1)
        if d > 0: B += DET * d
    if k < 1:
        A = cv2.warpAffine(np.frombuffer(b3, np.uint8).reshape(H, W, 3), M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    fr = A if k <= 0 else (B if k >= 1 else A * (1 - k) + B * k)
    out.stdin.write(np.clip(fr + 0.5, 0, 255).astype(np.uint8).tobytes())
out.stdin.close(); out.wait(); print('frames', f + 1)
