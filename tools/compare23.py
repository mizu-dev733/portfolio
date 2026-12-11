# 試作 23：試作22（上／左）と試作23（下／右）を並べ、表の滴の中央の色を測る。python -X utf8 tools/compare23.py
import os, json, colorsys
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto23')
def pair(a, b, out, label=('proto22', 'proto23'), vertical=False):
    A = Image.open(os.path.join(D, a)).convert('RGB'); B = Image.open(os.path.join(D, b)).convert('RGB')
    if vertical:
        W = max(A.width, B.width); C = Image.new('RGB', (W, A.height + B.height + 60), (255, 255, 255)); C.paste(A, (0, 28)); C.paste(B, (0, A.height + 58))
        d = ImageDraw.Draw(C); d.text((6, 8), label[0], fill=(200, 0, 0)); d.text((6, A.height + 38), label[1], fill=(200, 0, 0))
    else:
        H = max(A.height, B.height); C = Image.new('RGB', (A.width + B.width + 20, H + 28), (255, 255, 255)); C.paste(A, (0, 28)); C.paste(B, (A.width + 20, 28))
        d = ImageDraw.Draw(C); d.text((6, 8), label[0], fill=(200, 0, 0)); d.text((A.width + 26, 8), label[1], fill=(200, 0, 0))
    C.save(os.path.join(D, out))
for n in ('pc1440', 'sp390'):
    pair(f'before_{n}_b_table.png', f'after_{n}_b_table.png', f'cmp_{n}_table.png', vertical=True)
    pair(f'before_{n}_b_hero_drops.png', f'after_{n}_b_hero_drops.png', f'cmp_{n}_hero.png', vertical=True)
    pair(f'before_{n}_b_hello.png', f'after_{n}_b_hello.png', f'cmp_{n}_hello.png')
    pair(f'before_{n}_b_hero.png', f'after_{n}_b_hero.png', f'cmp_{n}_fv.png', vertical=n == 'pc1440')
    pair(f'before_{n}_b_hero.png', f'after_{n}_a_hero.png', f'cmp_{n}_fv_a.png', label=('proto22 B', 'proto23 A'), vertical=n == 'pc1440')
# 小さい滴の 2 倍（表・FV）
def zoom2(src, box, out):
    for t in ('before', 'after'):
        im = Image.open(os.path.join(D, f'{t}_{src}.png')); c = im.crop(box)
        c.resize((c.width * 2, c.height * 2), Image.LANCZOS).save(os.path.join(D, f'_z_{t}.png'))
    pair('_z_before.png', '_z_after.png', out, vertical=True)
    for t in ('before', 'after'): os.remove(os.path.join(D, f'_z_{t}.png'))
zoom2('pc1440_b_table', (20, 80, 420, 260), 'cmp_pc1440_table_small_x2.png')
zoom2('sp390_b_table', (20, 160, 420, 400), 'cmp_sp390_table_small_x2.png')
im = Image.open(os.path.join(D, 'after_pc1440_b_hero_drops.png')); w, h = im.size
zoom2('pc1440_b_hero_drops', (0, 0, min(w, 520), h), 'cmp_pc1440_hero_small_x2.png')
# 表の滴の中央の色（5×5 の平均）
res = {}
for n, s in (('pc1440', 1), ('sp390', 2)):
    for t in ('before', 'after'):
        log = json.load(open(os.path.join(D, f'log_{t}.json'), encoding='utf-8'))
        drops = log[f'{n}_b_shots']['table_drops']; x0 = drops[0][0] - 40; y0 = drops[0][1] + drops[0][2] / 2 - 140
        im = Image.open(os.path.join(D, f'{t}_{n}_b_table.png')).convert('RGB'); out = []
        for x, y, d in drops:
            cx, cy = int((x + d / 2 - x0) * s), int((y + d / 2 - y0) * s)
            px = [im.getpixel((cx + i, cy + j)) for i in range(-2, 3) for j in range(-2, 3)]
            c = tuple(round(sum(p[k] for p in px) / len(px)) for k in range(3))
            hh, ss, vv = colorsys.rgb_to_hsv(*[v / 255 for v in c])
            out.append({'d': d, 'rgb': c, 'hue': round(hh * 360), 'sat': round(ss, 3)})
        res[f'{n}_{t}'] = out
json.dump(res, open(os.path.join(D, 'colors.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in res.items(): print(k, [(o['d'], o['rgb'], o['hue'], o['sat']) for o in v])
