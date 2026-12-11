# 試作72：v10 の部屋（portfolio-room-v10.blend＝机の右の絵の具を外してレザーの名刺ケースと名刺、キーボード左の名刺立ては外す。v10build/）。中身は tools/room70.py と同じで v9 → v10（v9 の画は残す）
# 試作70：v9 の部屋（portfolio-room-v9.blend＝v8 の机の上、キーボードの左に名刺と名刺立て。v9build/）。中身は tools/room63.py と同じで v8 → v9（v8 の画は残す）
# 試作63：v8 の部屋（portfolio-room-v8.blend＝サイドボードの窓側の端の鉢とポトスをしまってカメラを移す・フードを実寸に。v8build/）。中身は tools/room59.py と同じで v7 → v8（v7 の画は残す）
# 試作59：v7 の部屋（portfolio-room-v7.blend＝サイドボードにみずさんのカメラ X-E3、壁の照明と吊り鉢なし、左のモニターはコードエディタ。v7build/）。中身は tools/room57.py と同じで v6 → v7（v6 の画は残す）
# 試作57：v6 の部屋（portfolio-room-v6.blend＝v5 の壁の額 4 つにみずさんの写真。v6build/）。中身は tools/room53.py と同じで、v5 → v6、昼だけ（v5 の画は残す）
# 試作53：v5 の部屋（blender-lab/portfolio-room/portfolio-room-v5.blend、render_v5.py。机にモニター 2 台・マトリョーシカの棚・鉢の土・Tivoli 風のラジオ）。中身は tools/room51.py と同じ（v4 の画は残す）
#   （試作50 までの room-blender*.webp は残す＝戻せる）。
# python -X utf8 tools/room53.py <blender-lab/portfolio-room> <出力フォルダ> [parts=env,pano] [times=morning,day,evening,night] [8K の quality=60]
#   pano：room-v10-<t>-8k.png（8192×4096、AgX）→ room-blender-v10-<t>-8k.webp（quality 既定 60）・-4k（80）・<t>.webp 2K（80）
#   env ：room-v10-<t>-env-1k.npy（exr_to_npy.py）→ room-blender-v10-<t>-512.webp（滴の映り込み、可逆）。
#         明るさの掛け方（gain）は 4 枚とも「昼」の画で決めた値（room50.py と同じく photostudio-512.webp と部屋の中央値をそろえる）。
#         夜は暗いまま＝窓の外が暗く、照明がいちばん明るい点として映る。パノラマと同じ露出の差（朝 +0.75・夕方 -0.1・夜 -1）も掛ける。
import sys, os, math
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src, outd = sys.argv[1], sys.argv[2]
parts = sys.argv[3].split(',') if len(sys.argv) > 3 else ['env', 'pano']
times = sys.argv[4].split(',') if len(sys.argv) > 4 else ['day']
q8 = int(sys.argv[5]) if len(sys.argv) > 5 else 60
here = os.path.dirname(os.path.abspath(__file__))

def save(im, name, **kw):
    p = os.path.join(outd, name)
    assert not os.path.exists(p), p   # 上書きしない
    im.save(p, 'WEBP', **kw)
    return p, os.path.getsize(p)

if 'pano' in parts:
    for t in times:
        png = os.path.join(src, f'room-v10-{t}-8k.png')
        if not os.path.exists(png):
            print('skip', png); continue
        im8 = Image.open(png).convert('RGB')
        for w, name, q in [(8192, f'room-blender-v10-{t}-8k.webp', q8), (4096, f'room-blender-v10-{t}-4k.webp', 80), (2048, f'room-blender-v10-{t}.webp', 80)]:
            im = im8 if im8.width == w else im8.resize((w, w // 2), Image.LANCZOS)
            print(*save(im, name, quality=q, method=6), 'bytes')

if 'env' in parts:
    old = np.asarray(Image.open(os.path.join(here, '..', 'public', 'env', 'photostudio-512.webp')).convert('RGB'), np.float64) / 255
    tt = np.minimum(old ** 2.2, .995)
    old_lin = tt / (1.0001 - tt)
    lum = lambda a: a @ [0.2126, 0.7152, 0.0722]
    def small(t):
        img = np.load(os.path.join(src, f'room-v10-{t}-env-1k.npy')).astype(np.float64)
        H, W = img.shape[:2]; k = W // 512
        return img[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, 3).mean((1, 3))
    gain = np.median(lum(old_lin)) / np.median(lum(small('day')))
    # 露出：パノラマは時間帯ごとに露出を変えて書き出している（time_v4.py の ev。昼が基準）ので、滴の映り込みにも同じ差を掛ける
    EV = {'morning': 0.75, 'day': 0.0, 'evening': -0.1, 'night': -1.0}
    for t in times:
        s = small(t) * gain * 2 ** EV[t]
        y = (s / (1 + s)) ** (1 / 2.2)
        p, n = save(Image.fromarray(np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8)), f'room-blender-v10-{t}-512.webp', lossless=True, quality=100, method=6)
        L = lum(s)
        m = L > np.percentile(L, 98.5)
        vv, uu = np.nonzero(m); wt = L[m]
        u = float((uu * wt).sum() / wt.sum() / s.shape[1]); v = float((vv * wt).sum() / wt.sum() / s.shape[0])
        iy, ix = np.unravel_index(np.argmax(L), L.shape)
        print(p, n, 'bytes', 'gain', round(float(gain), 3), 'bright u', round(u, 3), 'v', round(v, 3),
              'max', round(float(L.max()), 2), 'at u', round(ix / s.shape[1], 3), 'v', round(iy / s.shape[0], 3), 'p50', round(float(np.median(L)), 3))
