# 試作59：右のモニターに映るページの滴・にじみ（Say hello から About へ入ったとき）の拡大 → shots/proto59/monitor_drop_<tag>_<a|b>.png
# python -X utf8 tools/mon59.py <tag> [papers=a,b]
import sys, os, types
here = os.path.dirname(os.path.abspath(__file__))
c5 = types.ModuleType('c5')
_src = open(os.path.join(here, 'capture55.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('with sync_playwright() as p:')].replace("PARTS = sys.argv", "PARTS = []  # sys.argv")
c5.__dict__['__file__'] = os.path.join(here, 'capture55.py')
exec(compile(_src, 'capture55.py', 'exec'), c5.__dict__)
from playwright.sync_api import sync_playwright
from PIL import Image
tag = sys.argv[1]; papers = sys.argv[2].split(',') if len(sys.argv) > 2 else ['a', 'b']
OUT = os.path.join(here, '..', 'shots', 'proto59')
with sync_playwright() as p:
    for paper in papers:
        b, ctx, page, errs = c5.ctx_for(p, 'pc1440')
        page.goto(f'http://127.0.0.1:5210/?paper={paper}', wait_until='commit'); c5.top_ready(page)
        c5.to_foot(page)
        c5.click(page, '.cf-list a[href="/about/"]', False); c5.about_ready(page)
        page.mouse.move(5, 5); page.wait_for_timeout(800)
        f = f'{OUT}/monitor_full_{tag}_{paper}.png'
        page.screenshot(path=f)
        box = page.evaluate("(() => { const b = document.querySelector('.ab-obj[data-sec=top]'); return [parseFloat(b.style.getPropertyValue('--x')), parseFloat(b.style.getPropertyValue('--y'))]; })()")
        x, y = box
        im = Image.open(f).crop((int(x - 110), int(y - 60), int(x + 110), int(y + 70)))
        im.resize((im.width * 4, im.height * 4), Image.LANCZOS).save(f'{OUT}/monitor_drop_{tag}_{paper}.png')
        print(paper, box, errs[:3], flush=True)
        ctx.close(); b.close()
