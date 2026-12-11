# 試作 50：本物の素材の部屋（blender-lab/portfolio-room/portfolio-room-v3.blend、Poly Haven CC0）のパノラマを、ポートフォリオの画にする。中身は tools/room47.py と同じで、書き出す名前だけ -v3
#   （試作47・48 の room-blender*.webp は残す＝戻せる）
# python -X utf8 tools/room50.py <render.png> <render.npy> <出力フォルダ> [部屋の暗さ=1]
#   render.png：Cycles の正距円筒カメラで書き出した 8192×4096（AgX で tonemap 済み）→ About 背景用 room-blender-8k/4k/2k.webp（非可逆 quality 80）
#   render.npy：同じレンダーの EXR（光の強さそのまま）を縮めた 1024×512（exr_to_npy.py）→ 滴の映り込み用 room-blender-512.webp
#     tools/hdri36.py と同じ押し込み（x/(1+x)、ガンマ 1/2.2、可逆 WebP）。シェーダー側は今のまま戻せる。
#     明るさは今の画（photostudio-512.webp）と部屋の中央値がそろうように掛ける（窓が一番明るい、の差はレンダーのまま）。
#     部屋の暗さ 0.5 も試したが、滴の白っぽさはほぼ変わらず、窓の形がぼやけたので既定は 1。
#   窓（いちばん明るい所）の位置 u, v と、地平からの高さ・方位（rad）も出す（env.js の ENV_U0・ENV_WE・ENV_WC・ENV_WP 合わせ用）。
import sys, os, math
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
png, npy, outd = sys.argv[1], sys.argv[2], sys.argv[3]
dark = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
here = os.path.dirname(os.path.abspath(__file__))

src = Image.open(png).convert('RGB')
# 試作50：写真の素材で細部が増え、8K は quality 80 だと 953KB → 60 で約 500KB（50 だと漆喰の質感が消えた）。4K・2K は 80 のまま
for w, name, q in [(8192, 'room-blender-v3-8k.webp', 60), (4096, 'room-blender-v3-4k.webp', 80), (2048, 'room-blender-v3.webp', 80)]:
    im = src if src.width == w else src.resize((w, w // 2), Image.LANCZOS)
    p = os.path.join(outd, name)
    assert not os.path.exists(p), p   # 上書きしない
    im.save(p, 'WEBP', quality=q, method=6)
    print(p, im.size, os.path.getsize(p), 'bytes')

img = np.load(npy).astype(np.float64)
old = np.asarray(Image.open(os.path.join(here, '..', 'public', 'env', 'photostudio-512.webp')).convert('RGB'), np.float64) / 255
t = np.minimum(old ** 2.2, .995)
old_lin = t / (1.0001 - t)
H, W = img.shape[:2]
k = W // 512
small = img[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, 3).mean((1, 3))
lum = lambda a: a @ [0.2126, 0.7152, 0.0722]
gain = np.median(lum(old_lin)) / np.median(lum(small)) * dark
small *= gain
y = (small / (1 + small)) ** (1 / 2.2)
p = os.path.join(outd, 'room-blender-v3-512.webp')
Image.fromarray(np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8)).save(p, 'WEBP', lossless=True, quality=100, method=6)
L = lum(small)
m = L > np.percentile(L, 98.5)
vv, uu = np.nonzero(m)
wt = L[m]
u = float((uu * wt).sum() / wt.sum() / small.shape[1]); v = float((vv * wt).sum() / wt.sum() / small.shape[0])
print(p, small.shape, os.path.getsize(p), 'bytes', 'gain', round(float(gain), 3),
      'window u', round(u, 3), 'v', round(v, 3), 'elev(rad)', round(math.pi / 2 - v * math.pi, 3),
      'max', round(float(L.max()), 2), 'p50', round(float(np.median(L)), 3),
      '| old max', round(float(lum(old_lin).max()), 2), 'old p50', round(float(np.median(lum(old_lin))), 3))
