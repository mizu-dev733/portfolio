# 試作 36：Poly Haven（CC0）の室内 HDRI を、滴の映り込み用の環境マップ（WebP）にする
# python -X utf8 tools/hdri36.py <in.hdr> <out.webp> [幅=512]
# 可逆（lossless）の WebP。非可逆にすると色を間引く圧縮で窓・照明の白い所に色のにじみが出て、光に戻すと暖色に大きく偏った（平均の明るさが 1.3 倍）
# 縮め方・押し込み方は tools/hdri20.py と同じ（x/(1+x)、ガンマ 1/2.2。シェーダーで t = y^2.2、x = t/(1 − t) に戻す）。
# 窓（いちばん明るい所）の位置 u, v も出す（env.js の ENV_U0・ENV_TILT 合わせ用）。
import sys, os
import numpy as np
from PIL import Image
ns = {}
exec(open(os.path.join(os.path.dirname(__file__), 'hdri20.py'), encoding='utf-8').read().split('src, dst =')[0], ns)

src, dst = sys.argv[1], sys.argv[2]
w = int(sys.argv[3]) if len(sys.argv) > 3 else 512
img = ns['read_hdr'](src)
H, W = img.shape[:2]
k = W // w
small = img[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, 3).mean((1, 3))
y = (small / (1 + small)) ** (1 / 2.2)
Image.fromarray(np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8)).save(dst, 'WEBP', lossless=True, quality=100, method=6)
lum = small @ [0.2126, 0.7152, 0.0722]
m = lum > np.percentile(lum, 98.5)
vv, uu = np.nonzero(m)
wt = lum[m]
print(dst, small.shape, os.path.getsize(dst), 'bytes', 'window u', round(float((uu * wt).sum() / wt.sum() / small.shape[1]), 3),
      'v', round(float((vv * wt).sum() / wt.sum() / small.shape[0]), 3))
