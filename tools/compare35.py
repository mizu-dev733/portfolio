# 試作 35：before / after を左右に並べたまとめ → shots/proto35/cmp_<name>.png
import os, glob
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto35')
names = sorted({os.path.basename(f)[7:-4] for f in glob.glob(f'{D}/before_*.png')})
for n in names:
    a, b = Image.open(f'{D}/before_{n}.png'), Image.open(f'{D}/after_{n}.png')
    W, H = a.width + b.width + 60, max(a.height, b.height) + 50
    im = Image.new('RGB', (W, H), (255, 255, 255)); d = ImageDraw.Draw(im)
    d.text((10, 10), 'before (proto34)', fill=(120, 0, 0)); d.text((a.width + 50, 10), 'after (proto35)', fill=(0, 90, 0))
    im.paste(a, (10, 40)); im.paste(b, (a.width + 50, 40)); im.save(f'{D}/cmp_{n}.png')
print(names)
