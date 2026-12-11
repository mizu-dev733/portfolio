# 試作55：フレーム時間のグラフ（capture55.py の log_before.json・log_after.json の frames）→ shots/proto55/frames.html と frames_*.png
# 横：押してからの時間（秒）、縦：1 コマの間隔（ms）。16.7ms・20ms・33ms に線。段（転換・About の入り・About・戻りの寄り・トップ）で色分け
import json, os, html
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'shots', 'proto55')
B = json.load(open(f'{OUT}/log_before.json', encoding='utf-8'))
A = json.load(open(f'{OUT}/log_after.json', encoding='utf-8'))
COL = {'trip': '#2f6fb5', 'enter': '#c2571a', 'about': '#7a5bb5', 'leave': '#2e8b57', 'top': '#888'}
NAME = {'trip': '転換（行き・戻り）', 'enter': 'About の入り', 'about': 'About', 'leave': '戻りの寄り', 'top': 'トップ'}
W, H, PL, PB = 900, 190, 44, 26
YMAX = 120


def chart(frames, title):
    if not frames:
        return f'<p class="na">{html.escape(title)}：記録なし</p>'
    tmax = max(f[0] for f in frames) / 1000 + 0.2
    sx = lambda t: PL + (W - PL - 8) * t / tmax
    sy = lambda v: 8 + (H - PB - 8) * (1 - min(v, YMAX) / YMAX)
    g = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{html.escape(title)}">']
    for v, lab in ((16.7, '16.7'), (20, '20'), (33.3, '33'), (100, '100')):
        g.append(f'<line x1="{PL}" x2="{W - 8}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" class="{"g20" if v == 20 else "g"}"/><text x="{PL - 6}" y="{sy(v) + 4:.1f}" class="ax" text-anchor="end">{lab}</text>')
    for t in range(0, int(tmax) + 1, 2):
        g.append(f'<text x="{sx(t):.1f}" y="{H - 8}" class="ax" text-anchor="middle">{t}s</text>')
    for t, ph, d in frames:
        x = sx(t / 1000)
        g.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{sy(0):.1f}" y2="{sy(d):.1f}" stroke="{COL.get(ph, "#888")}" stroke-width="{2.2 if d > 20 else 1.1}"/>')
        if d > YMAX:
            g.append(f'<text x="{x + 3:.1f}" y="18" class="pk">{d:.0f}</text>')
    g.append('</svg>')
    return f'<h3>{html.escape(title)}</h3>' + ''.join(g)


def summary(log, key):
    rs = log.get(key, {}).get('rounds', [])
    return [(r['i'], r['entry'], r['via'], r['stats'].get('all', {}).get('worst'), r['stats'].get('all', {}).get('fps')) for r in rs]


parts = []
for key, lab in (('perf_pc1440_a', 'PC 1440・紙A'), ('perf_pc1440_b', 'PC 1440・紙B'), ('perf_sp390_a', 'スマホ 390（CPU 4 倍遅く）・紙A'), ('perf_sp390_b', 'スマホ 390（CPU 4 倍遅く）・紙B')):
    sec = [f'<section id="{key}"><h2>{lab}</h2>']
    for i in range(3):
        for tag, log in (('前', B), ('後', A)):
            rs = log.get(key, {}).get('rounds', [])
            if i >= len(rs): continue
            r = rs[i]
            via = {'more': '3 文の下の More about me', 'hello': 'フッターの About（Say hello）'}[r['entry']]
            back = '戻る（ブラウザ）' if r['via'] == 'back' else '戻る（Portfolio）'
            a = r['stats'].get('all', {})
            sec.append(chart(r.get('frames'), f'{tag}：{i + 1} 回目　{via} → About → {back}　最悪 {a.get("worst")}ms・平均 {a.get("fps")}fps・20ms 超え {a.get("over20")} コマ'))
    sec.append('</section>')
    parts.append(''.join(sec))

leg = ''.join(f'<span><i style="background:{c}"></i>{NAME[k]}</span>' for k, c in COL.items())
doc = f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><title>試作55 フレーム時間</title><style>
body{{font:13px/1.6 "Yu Gothic UI","Yu Gothic",sans-serif;margin:24px;color:#222;background:#fff}} h1{{font-size:16px}} h2{{font-size:14px;margin:28px 0 4px}} h3{{font-size:12px;font-weight:500;margin:10px 0 0;color:#444}}
.g{{stroke:#ddd}} .g20{{stroke:#d33;stroke-dasharray:4 3}} .ax{{font-size:10px;fill:#888}} .pk{{font-size:10px;fill:#d33}} .leg span{{margin-right:14px}} .leg i{{display:inline-block;width:10px;height:10px;margin-right:4px;vertical-align:-1px}}
</style></head><body><h1>試作55：転換のフレーム時間（1 コマの間隔。前＝試作54、後＝試作55）</h1><p class="leg">{leg}　赤の点線＝20ms</p>{''.join(parts)}</body></html>'''
open(f'{OUT}/frames.html', 'w', encoding='utf-8').write(doc)

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={'width': 960, 'height': 800})
    pg.goto('file:///' + os.path.abspath(f'{OUT}/frames.html').replace('\\', '/'))
    for key in ('perf_pc1440_a', 'perf_pc1440_b', 'perf_sp390_a', 'perf_sp390_b'):
        el = pg.locator(f'#{key}')
        if el.count(): el.screenshot(path=f'{OUT}/frames_{key[5:]}.png')
    b.close()
print('ok')
