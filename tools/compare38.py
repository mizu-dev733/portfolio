# 試作 38：capture38.py の lab の拡大スクショを、5 つそれぞれ「上＝試作37／下＝試作38、左→右＝時間」に並べる
# python -X utf8 tools/compare38.py [sizes=pc1440,sp390]
import sys, os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto38')
SEL = sys.argv[1].split(',') if len(sys.argv) > 1 else ['pc1440', 'sp390']
TS = ['0.6s', '3.5s', '7.5s', '11s', '20s']
KS = {'edge': '1 縁が濃くなる', 'dry': '2 乾くと明るく', 'gran': '3 粒状化', 'bloom': '4 にじみの花', 'wiw': '5 濡れた紙', 'wod': '5 乾いた紙'}
SRC = {'dry': 'edge'}
try:
    from PIL import ImageFont
    FONT = ImageFont.truetype('C:/Windows/Fonts/meiryo.ttc', 15)
except Exception:
    FONT = None

for n in SEL:
    rows = []
    for k, label in KS.items():
        src = SRC.get(k, k)
        b = [Image.open(f'{OUT}/before_{n}_{src}_{t}.png').convert('RGB') for t in TS]
        a = [Image.open(f'{OUT}/after_{n}_{src}_{t}.png').convert('RGB') for t in TS]
        w, h = a[0].size
        sc = 2 if k in ('gran',) else 1
        if sc > 1:   # 粒状化は中央を 2 倍に
            box = (w // 4, h // 4, w // 4 + w // 2, h // 4 + h // 2)
            b = [im.crop(box).resize((w, h), Image.NEAREST) for im in b]
            a = [im.crop(box).resize((w, h), Image.NEAREST) for im in a]
        S = Image.new('RGB', (w * len(TS) + 110, h * 2 + 26), 'white')
        d = ImageDraw.Draw(S)
        d.text((4, 4), label + ('（中央を 2 倍）' if sc > 1 else ''), fill=(0, 0, 0), font=FONT)
        for j, t in enumerate(TS):
            d.text((110 + j * w + 4, 4), t, fill=(120, 0, 0), font=FONT)
            S.paste(b[j], (110 + j * w, 26)); S.paste(a[j], (110 + j * w, 26 + h))
        d.text((4, 26 + h // 2), '試作37', fill=(0, 0, 0), font=FONT)
        d.text((4, 26 + h + h // 2), '試作38', fill=(0, 0, 0), font=FONT)
        S.save(f'{OUT}/cmp_{n}_{k}.png')
        rows.append(S)
    W = max(r.size[0] for r in rows)
    A = Image.new('RGB', (W, sum(r.size[1] + 8 for r in rows)), 'white')
    y = 0
    for r in rows:
        A.paste(r, (0, y)); y += r.size[1] + 8
    A.save(f'{OUT}/cmp_{n}_all.png')
    print(n, A.size)
