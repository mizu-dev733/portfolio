# 試作 39 の比較：円の試し塗り（試作38＝before と after）を 0.8 / 2.5 / 5 / 9 秒で並べ、右にページの表現（見出しの所）を添える
# python -X utf8 tools/compare39.py → shots/proto39/cmp_<size>_<paper>.png
import os
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto39')
TS = ['0.8', '2.5', '5.0', '9.0']
for size in ('pc1440', 'sp390'):
    for paper in ('a', 'b'):
        rows = []
        for tag in ('before', 'after'):
            ims = [Image.open(f'{D}/{tag}_{size}_{paper}_sw_{t}s.png') for t in TS]
            ims = [i.resize((i.width * 2, i.height * 2), Image.LANCZOS) for i in ims]
            rows.append(ims)
        w, h = rows[0][0].size
        pg = Image.open(f'{D}/after_{size}_{paper}_page.png')
        pg = pg.resize((int(pg.width * h * 2 / pg.height), h * 2), Image.LANCZOS)
        o = Image.new('RGB', (110 + w * 4 + 20 + pg.width, 30 + h * 2), 'white')
        dr = ImageDraw.Draw(o)
        for r, (tag, ims) in enumerate(zip(('proto38', 'proto39'), rows)):
            dr.text((8, 30 + r * h + h // 2), tag, fill='black')
            for k, im in enumerate(ims):
                o.paste(im, (110 + k * w, 30 + r * h))
        for k, t in enumerate(TS): dr.text((110 + k * w + 8, 8), f'{t}s', fill='black')
        o.paste(pg, (110 + w * 4 + 20, 30)); dr.text((110 + w * 4 + 28, 8), 'page (same paper)', fill='black')
        o.save(f'{D}/cmp_{size}_{paper}.png')
