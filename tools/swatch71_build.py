# 試作71：tools/swatch71.py で撮った本物の描画から、紙の切り替えの丸い見本の画を作る → public/swatch/
#   a-strip.webp：紙A のにじみが広がって乾くまで 8 コマ（0 コマ目は落とす前＝空）を横に並べた 1 枚（1 コマ 120px＝40px の円の 3 倍）。
#                 紙の地は見本の今の紙のまま使うので（みずさん「紙はいまのままでいい」）、にじみだけ＝落とす前の紙との比（藍の透け具合、白＝何もない）にして、見本の紙に乗算で重ねる
#   b-bead.webp ：紙B の滴 1 つ（影ごと、紙の色を抜いて透明に。96px、滴の半径はコマの 0.29）
# python -X utf8 tools/swatch71_build.py <撮った画のフォルダ> <出力フォルダ>
import sys, os
import numpy as np
from PIL import Image
src, outd = sys.argv[1], sys.argv[2]
os.makedirs(outd, exist_ok=True)
N = 120

def save(im, name, **kw):
    p = os.path.join(outd, name)
    im.save(p, 'WEBP', **kw)
    print(p, os.path.getsize(p), 'bytes')

# ---- 紙A：最後のコマのにじみの重心を真ん中に、にじみの外に紙が少し見える大きさで切る ----
fr = [np.asarray(Image.open(os.path.join(src, f'a_f{i}.png')).convert('RGB'), np.float64) for i in range(8)]
H, W = fr[0].shape[:2]
d = (fr[0] - fr[7]).sum(2)
m = d > 60
ys, xs = np.nonzero(m)
# 下に残っている入りのにじみ（薄い）を数えないよう、濃い所だけで重心と大きさ
cy, cx = ys.mean(), xs.mean()
ext = max(np.percentile(np.abs(xs - cx), 99), np.percentile(np.abs(ys - cy), 99))
half = int(min(ext * 1.32, cx, cy, W - cx, H - cy))
print('A center', round(cx), round(cy), 'half', half, 'of', W)
strip = Image.new('RGB', (N * 8, N))
for i, f in enumerate(fr):
    tr = np.clip(f / np.maximum(fr[0], 1) * 255 + 0.5, 0, 255)
    im = Image.fromarray(tr.astype(np.uint8)).crop((int(cx - half), int(cy - half), int(cx + half), int(cy + half)))
    strip.paste(im.resize((N, N), Image.LANCZOS), (i * N, 0))
save(strip, 'a-strip.webp', quality=88, method=6)

# ---- 紙B：滴を置く前の紙の色（滴の画を透明にするときの基準。地の画は作らない） ----
pb = Image.open(os.path.join(src, 'b_paper.png')).convert('RGB')
s = min(pb.size)
bg = np.median(np.asarray(pb, np.float64).reshape(-1, 3), 0)
print('B paper', bg.round(1))

# ---- 紙B：滴 1 つ（半径 40px を 140px 四方で撮った物）。紙の色との差で透明に（影は暗い所、映り込みは明るい所として残る） ----
one = np.asarray(Image.open(os.path.join(src, 'b_one.png')).convert('RGB'), np.float64)
diff = one - bg
a = np.clip(np.abs(diff).max(2) / 34.0, 0, 1)
# 滴の中（レンズ）は紙が透けて見えるので、そのままの濃さ。外側の端はなめらかに 0 へ
hh, ww = a.shape
yy, xx = np.mgrid[0:hh, 0:ww]
rr = np.hypot(xx - ww / 2, yy - hh / 2) / (ww / 2)
a *= np.clip((1.0 - rr) / 0.12, 0, 1)
fg = bg + diff / np.maximum(a, 1e-3)[..., None]
rgba = np.dstack([np.clip(fg, 0, 255), a * 255]).astype(np.uint8)
save(Image.fromarray(rgba, 'RGBA').resize((96, 96), Image.LANCZOS), 'b-bead.webp', quality=92, method=6)
