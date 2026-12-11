# 試作 22：試作21（左／上）と試作22（右／下）を並べる。python -X utf8 tools/compare22.py
import os
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto22')
def pair(a, b, out, label=('proto21', 'proto22'), vertical=False, scale=1.0):
    A = Image.open(os.path.join(D, a)).convert('RGB'); B = Image.open(os.path.join(D, b)).convert('RGB')
    if scale != 1: A = A.resize((int(A.width * scale), int(A.height * scale)), Image.LANCZOS); B = B.resize((int(B.width * scale), int(B.height * scale)), Image.LANCZOS)
    if vertical:
        W = max(A.width, B.width); C = Image.new('RGB', (W, A.height + B.height + 60), (255, 255, 255)); C.paste(A, (0, 28)); C.paste(B, (0, A.height + 58))
        d = ImageDraw.Draw(C); d.text((6, 8), label[0], fill=(200, 0, 0)); d.text((6, A.height + 38), label[1], fill=(200, 0, 0))
    else:
        H = max(A.height, B.height); C = Image.new('RGB', (A.width + B.width + 20, H + 28), (255, 255, 255)); C.paste(A, (0, 28)); C.paste(B, (A.width + 20, 28))
        d = ImageDraw.Draw(C); d.text((6, 8), label[0], fill=(200, 0, 0)); d.text((A.width + 26, 8), label[1], fill=(200, 0, 0))
    C.save(os.path.join(D, out))
for n in ('pc1440', 'pc1920', 'sp390'):
    pair(f'before_{n}_b_table.png', f'after_{n}_b_table.png', f'cmp_{n}_table.png', vertical=True)
    pair(f'before_{n}_b_hero_drops.png', f'after_{n}_b_hero_drops.png', f'cmp_{n}_hero.png', vertical=True)
    pair(f'before_{n}_b_hello.png', f'after_{n}_b_hello.png', f'cmp_{n}_hello.png')
    pair(f'works_before_{n}_b_2.png', f'works_after_{n}_b_2.png', f'cmp_{n}_works_edge.png', vertical=n != 'sp390')
# 小さい滴の拡大（1440 の表、直径 40〜90 の所を 2 倍）
for t in ('before', 'after'):
    im = Image.open(os.path.join(D, f'{t}_pc1440_b_table.png'))
    im.crop((20, 80, 420, 260)).resize((800, 360), Image.LANCZOS).save(os.path.join(D, f'_zoom_{t}.png'))
pair('_zoom_before.png', '_zoom_after.png', 'cmp_pc1440_table_small_x2.png', vertical=True)
for t in ('before', 'after'): os.remove(os.path.join(D, f'_zoom_{t}.png'))
