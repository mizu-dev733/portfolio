# 試作 20：Poly Haven（CC0）の HDRI を、滴の映り込み用の小さな環境マップにする
# python -X utf8 tools/hdri20.py <in.hdr> <out.png> [幅=256]
# Radiance .hdr（RLE）を読んで縮め、x/(1+x) で 0〜1 に押し込み、ガンマ 1/2.2 で 8bit PNG（RGB）に。
# シェーダーでは t = y^2.2、x = t/(1 − t) で光の強さに戻す（明るい窓も潰れずに残る）。
import sys, re
import numpy as np
from PIL import Image


def read_hdr(path):
    f = open(path, 'rb').read()
    i = f.index(b'\n\n') + 2
    j = f.index(b'\n', i)
    m = re.match(rb'-Y (\d+) \+X (\d+)', f[i:j])
    H, W = int(m.group(1)), int(m.group(2))
    p = j + 1
    out = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        assert f[p] == 2 and f[p + 1] == 2, 'RLE only'
        p += 4
        for c in range(4):
            x = 0
            row = out[y, :, c]
            while x < W:
                n = f[p]; p += 1
                if n > 128:
                    n -= 128
                    row[x:x + n] = f[p]; p += 1
                else:
                    row[x:x + n] = np.frombuffer(f[p:p + n], np.uint8); p += n
                x += n
    e = out[..., 3].astype(np.int32)
    scale = np.where(e > 0, np.ldexp(1.0, e - 136), 0.0)
    return out[..., :3].astype(np.float64) * scale[..., None]


src, dst = sys.argv[1], sys.argv[2]
w = int(sys.argv[3]) if len(sys.argv) > 3 else 256
img = read_hdr(src)
H, W = img.shape[:2]
k = W // w
small = img[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, 3).mean((1, 3))
y = (small / (1 + small)) ** (1 / 2.2)
Image.fromarray(np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8)).save(dst, optimize=True)
lum = small @ [0.2126, 0.7152, 0.0722]
print(dst, small.shape, 'mean', round(float(lum.mean()), 3), 'max', round(float(lum.max()), 2))
