# 試作 50：試作48 の部屋と本物の素材（Poly Haven）に置き換えた部屋の比較（全景と、About の 1 画面目と同じ向きの切り出し・窓の拡大）→ shots/proto50/
# python -X utf8 tools/compare50.py <試作48 の 8k.png> <試作50 の 8k.png>
# 中身は tools/compare48.py と同じで、名前だけ 48→50（左が前）
import sys, os
import numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shots', 'proto50')
os.makedirs(OUT, exist_ok=True)
a, b = (Image.open(p).convert('RGB') for p in sys.argv[1:3])

def label(im, t):
    d = ImageDraw.Draw(im); d.rectangle([0, 0, 16 + 9 * len(t), 26], fill=(0, 0, 0)); d.text((8, 7), t, fill=(255, 255, 255))
    return im

def persp(src, yaw, pitch, fov_deg, W, H):
    """正距円筒 → 透視の切り出し（yaw 0 = 画の真ん中、pitch 上が正）"""
    s = np.asarray(src, np.float32)
    h, w = s.shape[:2]
    f = (W / 2) / np.tan(np.radians(fov_deg) / 2)
    x, y = np.meshgrid(np.arange(W) - W / 2 + .5, np.arange(H) - H / 2 + .5)
    d = np.stack([x, -y, np.full_like(x, f)], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True)
    cp, sp = np.cos(pitch), np.sin(pitch)
    dy = d[..., 1] * cp + d[..., 2] * sp; dz = -d[..., 1] * sp + d[..., 2] * cp; dx = d[..., 0]
    lon = np.arctan2(dx, dz) + yaw; lat = np.arcsin(np.clip(dy, -1, 1))
    u = ((lon / (2 * np.pi) + 0.5) % 1) * w; v = (0.5 - lat / np.pi) * h
    u0 = np.clip(u.astype(int), 0, w - 1); v0 = np.clip(v.astype(int), 0, h - 1)
    return Image.fromarray(s[v0, u0].astype(np.uint8))

# 全景（縦に並べる）
W = 2400
fa, fb = (label(im.resize((W, W // 2), Image.LANCZOS), t) for im, t in ((a, 'proto48'), (b, 'proto50')))
full = Image.new('RGB', (W, W + 8), (255, 255, 255)); full.paste(fa, (0, 0)); full.paste(fb, (0, W // 2 + 8))
full.save(os.path.join(OUT, 'room_compare_full.jpg'), quality=88)
# About の 1 画面目の向き（正面、少し上向き）・左・右・後ろ
for name, yaw, pitch in [('front', 0.0, 0.05), ('left', -1.35, 0.0), ('right', 1.35, 0.0), ('back', 3.1416, 0.0)]:
    pa, pb = (label(persp(im, yaw, pitch, 80, 1280, 800), t) for im, t in ((a, 'proto48'), (b, 'proto50')))
    c = Image.new('RGB', (2568, 800), (255, 255, 255)); c.paste(pa, (0, 0)); c.paste(pb, (1288, 0))
    c.save(os.path.join(OUT, f'room_compare_{name}.jpg'), quality=90)
# 窓の拡大（レース越しの外）
for im, t in ((a, '48'), (b, '50')):
    persp(im, 0.0, 0.12, 34, 1280, 800).save(os.path.join(OUT, f'window_{t}.jpg'), quality=92)
print('OK', OUT)
