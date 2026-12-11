# 試作 20：試作19 の紙B（左）と試作20 の紙B（右）を同じ場面で並べる → shots/proto20/cmp_<size>.png
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto20')
P19 = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto19')
SCENES = ['load2_bead', 'hero', 'stroke', 'stroke2_roll', 'works_switch', 'sayhello', 'wipe2_full']
for name, w in (('pc1440', 720), ('pc1920', 720), ('sp390', 300)):
    rows = []
    for sc in SCENES:
        a, b = f'{P19}/{name}_b_{sc}.png', f'{OUT}/{name}_b_{sc}.png'
        if not (os.path.exists(a) and os.path.exists(b)):
            continue
        ia, ib = Image.open(a).convert('RGB'), Image.open(b).convert('RGB')
        h = round(ia.height * w / ia.width)
        row = Image.new('RGB', (w * 2 + 8, h + 26), (255, 255, 255))
        row.paste(ia.resize((w, h), Image.LANCZOS), (0, 26))
        row.paste(ib.resize((w, h), Image.LANCZOS), (w + 8, 26))
        d = ImageDraw.Draw(row)
        d.text((6, 6), f'{name}  {sc}   proto 19', fill=(0, 0, 0))
        d.text((w + 14, 6), 'proto 20', fill=(0, 0, 0))
        rows.append(row)
    if not rows:
        continue
    sheet = Image.new('RGB', (rows[0].width, sum(r.height + 8 for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height + 8
    sheet.save(f'{OUT}/cmp_{name}.png')
    print('saved', name, sheet.size)
