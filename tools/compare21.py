# 試作 21：試作20（左）と試作21（右）の紙B を同じ場面で並べる → shots/proto21/cmp_<size>.png
#          「View ↗」の前（左）と後（右）→ shots/proto21/view_cmp.png
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto21')
P20 = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto20')


def pair(a, b, w, la, lb):
    ia, ib = Image.open(a).convert('RGB'), Image.open(b).convert('RGB')
    h = max(round(ia.height * w / ia.width), round(ib.height * w / ib.width))
    row = Image.new('RGB', (w * 2 + 8, h + 26), (255, 255, 255))
    row.paste(ia.resize((w, round(ia.height * w / ia.width)), Image.LANCZOS), (0, 26))
    row.paste(ib.resize((w, round(ib.height * w / ib.width)), Image.LANCZOS), (w + 8, 26))
    d = ImageDraw.Draw(row)
    d.text((6, 6), la, fill=(0, 0, 0)); d.text((w + 14, 6), lb, fill=(0, 0, 0))
    return row


def sheet(rows, path):
    s = Image.new('RGB', (max(r.width for r in rows), sum(r.height + 8 for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        s.paste(r, (0, y)); y += r.height + 8
    s.save(path); print('saved', path, s.size)


for name, w in (('pc1440', 720), ('pc1920', 720), ('sp390', 300)):
    rows = []
    for sc in ('hero', 'sayhello', 'sayhello_moved'):
        a, b = f'{P20}/{name}_b_{sc}.png', f'{OUT}/{name}_b_{sc}.png'
        if os.path.exists(a) and os.path.exists(b):
            rows.append(pair(a, b, w, f'{name}  {sc}   proto 20', 'proto 21'))
    if rows: sheet(rows, f'{OUT}/cmp_{name}.png')
sheet([pair(f'{OUT}/view_before_{p}.png', f'{OUT}/view_after_{p}.png', 520, f'paper {p.upper()}  View  before', 'after') for p in ('a', 'b')], f'{OUT}/view_cmp.png')
