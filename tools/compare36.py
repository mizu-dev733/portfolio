# 試作 36：試作35（上／左）と試作36（下／右）を並べ、小さい滴の 2 倍拡大と、表の滴の中央の色を出す。python -X utf8 tools/compare36.py
import os, json, colorsys
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto36')
SC = {'pc1440': 1, 'pc1920': 1, 'sp390': 2}


def pair(A, B, out, vertical=True, label=('proto35', 'proto36')):
    A = A.convert('RGB'); B = B.convert('RGB')
    if vertical:
        W = max(A.width, B.width); C = Image.new('RGB', (W, A.height + B.height + 60), (255, 255, 255)); C.paste(A, (0, 28)); C.paste(B, (0, A.height + 58))
        d = ImageDraw.Draw(C); d.text((6, 8), label[0], fill=(200, 0, 0)); d.text((6, A.height + 38), label[1], fill=(200, 0, 0))
    else:
        H = max(A.height, B.height); C = Image.new('RGB', (A.width + B.width + 20, H + 28), (255, 255, 255)); C.paste(A, (0, 28)); C.paste(B, (A.width + 20, 28))
        d = ImageDraw.Draw(C); d.text((6, 8), label[0], fill=(200, 0, 0)); d.text((A.width + 26, 8), label[1], fill=(200, 0, 0))
    C.save(os.path.join(D, out))


def im(t, n, k):
    return Image.open(os.path.join(D, f'{t}_{n}_{k}.png'))


log = {t: json.load(open(os.path.join(D, f'log_{t}.json'), encoding='utf-8')) for t in ('before', 'after')}
res = {}
for n, s in [(n, s) for n, s in SC.items() if f'{n}_shots' in log['after']]:
    pair(im('before', n, 'table'), im('after', n, 'table'), f'cmp_{n}_table.png')
    pair(im('before', n, 'hero_drops'), im('after', n, 'hero_drops'), f'cmp_{n}_hero.png')
    pair(im('before', n, 'hello'), im('after', n, 'hello'), f'cmp_{n}_hello.png', vertical=False)
    # 小さい滴（直径 100px 以下）だけを切り出して 2 倍
    drops = log['after'][f'{n}_shots']['table_drops']; x0, y0 = log['after'][f'{n}_shots']['table_box']
    small = [d for d in drops if d[2] <= 100]
    bx = (int((min(d[0] for d in small) - x0 - 12) * s), int((min(d[1] for d in small) - y0 - 12) * s),
          int((max(d[0] + d[2] for d in small) - x0 + 12) * s), int((max(d[1] + d[2] for d in small) - y0 + 18) * s))
    z = 2 if s == 1 else 1   # スマホは撮影が 2 倍なのでそのまま
    a = im('before', n, 'table').crop(bx); b = im('after', n, 'table').crop(bx)
    pair(a.resize((a.width * z, a.height * z), Image.LANCZOS), b.resize((b.width * z, b.height * z), Image.LANCZOS), f'cmp_{n}_table_small_x2.png')
    # 表の滴の中央の色（5×5 の平均）
    for t in ('before', 'after'):
        img = im(t, n, 'table').convert('RGB'); out = []
        for x, y, d in drops:
            cx, cy = int((x + d / 2 - x0) * s), int((y + d / 2 - y0) * s)
            px = [img.getpixel((cx + i, cy + j)) for i in range(-2, 3) for j in range(-2, 3)]
            c = tuple(round(sum(p[k] for p in px) / len(px)) for k in range(3))
            hh, ss, vv = colorsys.rgb_to_hsv(*[v / 255 for v in c])
            out.append({'d': d, 'rgb': c, 'hue': round(hh * 360), 'sat': round(ss, 3)})
        res[f'{n}_{t}'] = out
json.dump(res, open(os.path.join(D, 'colors.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in res.items():
    print(k, [(o['d'], o['rgb'], o['hue'], o['sat']) for o in v])
