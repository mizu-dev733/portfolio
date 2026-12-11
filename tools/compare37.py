# 試作 37：試作36（上／左）と試作37（下／右）を並べる。大きい滴は 2 倍の拡大も。python -X utf8 tools/compare37.py
import os, json
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto37')
SC = {'pc1440': 1, 'pc1920': 1, 'sp390': 2}


def pair(A, B, out, vertical=True, label=('proto36', 'proto37')):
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


log = json.load(open(os.path.join(D, 'log_after.json'), encoding='utf-8'))
for n, s in SC.items():
    pair(im('before', n, 'big'), im('after', n, 'big'), f'cmp_{n}_big.png')
    pair(im('before', n, 'hello'), im('after', n, 'hello'), f'cmp_{n}_hello.png', vertical=False)
    # 大きい滴（直径 150px 以上）1 つを 2 倍（スマホは撮影が 2 倍なのでそのまま）
    drops = log[f'{n}_shots']['big_drops']; x0, y0 = log[f'{n}_shots']['big_box']
    x, y, d = [q for q in drops if q[2] >= 150][0]
    bx = (int((x - x0 - 14) * s), int((y - y0 - 14) * s), int((x + d - x0 + 14) * s), int((y + d - y0 + 14) * s))
    z = 2 if s == 1 else 1
    a = im('before', n, 'big').crop(bx); b = im('after', n, 'big').crop(bx)
    pair(a.resize((a.width * z, a.height * z), Image.LANCZOS), b.resize((b.width * z, b.height * z), Image.LANCZOS), f'cmp_{n}_big_x2.png', vertical=False)
    # 景色を左右に振ったとき（試作37 のみ）：左・右
    l = im('after', n, 'big_L').crop(bx); r = im('after', n, 'big_R').crop(bx)
    pair(l.resize((l.width * z, l.height * z), Image.LANCZOS), r.resize((r.width * z, r.height * z), Image.LANCZOS), f'after_{n}_big_x2_pointerLR.png', vertical=False, label=('pointer left', 'pointer right'))
print('ok')
