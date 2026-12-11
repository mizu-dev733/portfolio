# 試作 24 の前後比較（上：試作23／下：試作24）→ shots/proto24/cmp_*.png
import os
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto24')
for size in ('pc1440', 'sp390'):
    for paper in ('a', 'b'):
        for spot in ('hello', 'other'):
            a = Image.open(f'{D}/before_{size}_{paper}_{spot}.png').convert('RGB')
            b = Image.open(f'{D}/after_{size}_{paper}_{spot}.png').convert('RGB')
            if size == 'sp390':
                out = Image.new('RGB', (a.width + b.width + 20, max(a.height, b.height)), 'white')
                out.paste(a, (0, 0)); out.paste(b, (a.width + 20, 0))
            else:
                out = Image.new('RGB', (a.width, a.height + b.height + 20), 'white')
                out.paste(a, (0, 0)); out.paste(b, (0, a.height + 20))
            out.save(f'{D}/cmp_{size}_{paper}_{spot}.png')
