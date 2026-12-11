# 試作 44：About の「水に映っている側」の部屋の景色（パノラマ）を作る
# python -X utf8 tools/room44.py <in.hdr> <out.webp> [幅=2048] [露出=1.6]
# 滴の映り込み用の環境マップ（tools/hdri36.py、光の強さを戻す 512px）とは別に、そのまま見せる用の画。
# 露出を掛けて 1 − e^(−x) で白を飛ばしすぎずに押し込み、ガンマ 1/2.2 で 8bit。見せるだけなので非可逆の WebP（quality 80）。
# 自分の部屋の 360 度写真に替えるときは、この道具は要らない：横:縦 = 2:1 の正距円筒（equirectangular）の JPEG / WebP を
# public/env/room.webp に置くだけ（src/room.js の ROOM.url・ROOM.u で向きを合わせる）。
import sys, os
import numpy as np
from PIL import Image
ns = {}
exec(open(os.path.join(os.path.dirname(__file__), 'hdri20.py'), encoding='utf-8').read().split('src, dst =')[0], ns)

src, dst = sys.argv[1], sys.argv[2]
w = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
ex = float(sys.argv[4]) if len(sys.argv) > 4 else 1.6
img = ns['read_hdr'](src)
H, W = img.shape[:2]
k = max(1, W // w)
small = img[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, 3).mean((1, 3))
y = (1 - np.exp(-small * ex)) ** (1 / 2.2)
Image.fromarray(np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8)).save(dst, 'WEBP', quality=80, method=6)
lum = small @ [0.2126, 0.7152, 0.0722]
m = lum > np.percentile(lum, 98.5)
vv, uu = np.nonzero(m)
wt = lum[m]
print(dst, small.shape, os.path.getsize(dst), 'bytes', 'window u', round(float((uu * wt).sum() / wt.sum() / small.shape[1]), 3),
      'v', round(float((vv * wt).sum() / wt.sum() / small.shape[0]), 3))
