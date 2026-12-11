# 試作68：トップの紙（water.js で焼いている繊維と凹凸）を、About のモーダル・本文の紙に使う「陰の画」に書き出す → public/paper/
# トップの紙と同じ式で、紙の色に掛ける陰（shade、1 = そのまま）を出す：
#   紙B：shade = .985 − .03·max(−lit, 0) + .015·sheen − .012·繊維（蝋の温かさは CSS の紙の色で）
#   紙A：shade = 1 − .42·(.06·(1 − h) + .1·max(−lit, 0)) + .42·.02·max(lit, 0) − .012·繊維
# 焼いた模様は 1024px で繰り返すので、512px に縮めても繰り返す（細かい繊維は少しやわらぐ）。画面では 512px の大きさで敷く。
# 陰は 1 − shade を K 倍してグレーに（白 = 陰なし）。CSS では乗算で、強さは不透明度で決める（強さを後から変えられる）。
# 専用の一時プロファイルのヘッドレス Chromium。python -X utf8 tools/paper68.py
import os, base64, io
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, '..', 'public', 'paper')
os.makedirs(out, exist_ok=True)
JS = '''(kind) => { const { px, size } = window.__water.paperPixels(kind, 1024); let s = ''; const B = 32768;
  for (let i = 0; i < px.length; i += B) s += String.fromCharCode.apply(null, px.subarray(i, i + B)); return btoa(s); }'''
K = 8.0   # 陰の強調（1 − shade の最大はおよそ .04〜.06 → グレーで 0.3〜0.5 ほど）
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11'])
    page = b.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:5210/?paper=b')
    page.wait_for_function('window.__water && window.__load && window.__load.reveal', timeout=60000)
    for kind, name in ((1, 'b'), (0, 'a')):
        raw = np.frombuffer(base64.b64decode(page.evaluate(JS, kind)), np.uint8).reshape(1024, 1024, 4)[::-1].astype(np.float64) / 255
        h, lit, fib = raw[..., 0], raw[..., 1] * 2 - 1, raw[..., 3]
        if kind == 1:
            t = np.clip((lit - .15) / .75, 0, 1); sheen = t * t * (3 - 2 * t)
            shade = .985 - .03 * np.maximum(-lit, 0) + .015 * sheen - .012 * fib
            shade = shade / .985
        else:
            pp = .42
            shade = 1 - pp * (.06 * (1 - h) + .1 * np.maximum(-lit, 0)) + pp * .02 * np.maximum(lit, 0) - .012 * fib
        if kind == 1:
            # 紙B は蝋で平らなので、陰は繊維だけでほぼ平ら。小さな紙片では単色に見えるので、紙の地合いのむら（ごく低い周波数）を足す。
            # 繰り返しの継ぎ目が出ないよう、周波数の上でぼかした乱数（1024 で繰り返す）。むらの幅は ±.006（繊維の陰と同じくらい）
            rng = np.random.default_rng(68)
            n = rng.standard_normal((1024, 1024))
            fy = np.fft.fftfreq(1024)[:, None]; fx = np.fft.fftfreq(1024)[None, :]
            m = np.real(np.fft.ifft2(np.fft.fft2(n) * np.exp(-(fx ** 2 + fy ** 2) / (2 * (1 / 90) ** 2))))
            m2 = np.real(np.fft.ifft2(np.fft.fft2(n) * np.exp(-(fx ** 2 + fy ** 2) / (2 * (1 / 22) ** 2))))
            m = m / m.std() * .004 + m2 / m2.std() * .002
            shade = shade - np.abs(m) - .003
        g = np.clip(1 - (1 - shade) * K, 0, 1)
        im = Image.fromarray((g * 255 + .5).astype(np.uint8), 'L').resize((512, 512), Image.LANCZOS)
        dst = os.path.join(out, f'paper-{name}-shade-512.jpg')
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=88, optimize=True)
        open(dst, 'wb').write(buf.getvalue())
        a = np.asarray(im, float)
        print(dst, len(buf.getvalue()), 'bytes', 'gray min/mean/std', a.min(), round(a.mean(), 1), round(a.std(), 2))
    b.close()
