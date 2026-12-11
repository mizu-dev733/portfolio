# 試作 4 のスクショ・動画・fps（専用の一時プロファイルのヘッドレス Chromium）
# python -X utf8 tools/capture4.py [base_url] [pc,sp]
import sys, os, json, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5210/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'shots', 'proto4')
os.makedirs(OUT, exist_ok=True)
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
log = {}


def scroll_to(page, y, steps=40, wait=30, mobile=False):
    # Lenis があればその慣性で（実際のホイールと同じ動き）、なければ少しずつ
    dur = steps * wait / 1000
    has = page.evaluate('!!window.__lenis')
    if has:
        page.evaluate(f'window.__lenis.scrollTo({y}, {{ duration: {dur}, easing: (t) => 1 - Math.pow(1 - t, 3) }})')
        page.wait_for_timeout(int(dur * 1000) + 60)
        return
    cur = page.evaluate('scrollY')
    d = (y - cur) / steps
    for _ in range(steps):
        page.evaluate(f'window.scrollBy(0, {d})')
        page.wait_for_timeout(wait)


def run(p, name, vw, vh, mobile=False, video=False):
    b = p.chromium.launch(headless=True, args=ARGS)
    vdir = os.path.join(OUT, '_v')
    ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=3 if mobile else 1,
                        is_mobile=mobile, has_touch=mobile,
                        record_video_dir=vdir if video else None,
                        record_video_size={'width': vw, 'height': vh} if video else None)
    page = ctx.new_page()
    errs = []
    page.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until='commit')
    # ローディング（初回）：0.5 / 0.9 / 1.3 / 1.8 秒
    t = 0
    for k, ms in enumerate([500, 900, 1300, 1800]):
        page.wait_for_timeout(ms - t); t = ms
        page.screenshot(path=f'{OUT}/{name}_00_loading_{k}.png')
    page.mouse.move(vw * 0.5, vh * 0.5)
    page.wait_for_timeout(600)
    page.screenshot(path=f'{OUT}/{name}_01_hero_open.png')
    page.wait_for_timeout(4200)
    page.screenshot(path=f'{OUT}/{name}_02_hero.png')
    fps = {}
    fps['hero_idle'] = page.evaluate('window.__fps()')
    scroll_to(page, vh * 1.1, mobile=mobile)
    fps['scroll'] = page.evaluate('window.__fps()')
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{OUT}/{name}_03_about.png')
    # Works：紙に 1 滴 → 画面いっぱい → 中央に作品名
    top = page.evaluate("document.querySelector('#works').offsetTop")
    span = page.evaluate("document.querySelector('#works').offsetHeight - innerHeight")
    scroll_to(page, top + 2, mobile=mobile)
    page.wait_for_timeout(900)
    page.screenshot(path=f'{OUT}/{name}_04_works_0.png')
    for k, f in enumerate([0.12, 0.25, 0.4, 0.62]):
        scroll_to(page, top + span * f, steps=14, mobile=mobile)
        page.wait_for_timeout(700)
        page.screenshot(path=f'{OUT}/{name}_05_works_{k+1}.png')
    fps['works'] = page.evaluate('window.__fps()')
    page.wait_for_timeout(1400)
    page.screenshot(path=f'{OUT}/{name}_06_works_card.png')
    # 実装の実績
    rtop = page.evaluate("document.querySelector('#record').offsetTop")
    scroll_to(page, rtop + vh * 0.2, steps=30, mobile=mobile)
    page.wait_for_timeout(1200)
    page.screenshot(path=f'{OUT}/{name}_07_record.png')
    page.screenshot(path=f'{OUT}/{name}_07_record_full.png', full_page=False, clip=page.evaluate("(()=>{const r=document.querySelector('#record').getBoundingClientRect();return {x:0,y:Math.max(r.top,0),width:innerWidth,height:Math.min(r.height, innerHeight)}})()"))
    # Lab
    ltop = page.evaluate("document.querySelector('#lab').offsetTop")
    scroll_to(page, ltop - vh * 0.1, steps=30, mobile=mobile)
    page.wait_for_timeout(2600)
    page.screenshot(path=f'{OUT}/{name}_10_lab.png')
    fps['lab'] = page.evaluate('window.__fps()')
    # お問い合わせ＋フッター
    ctop = page.evaluate("document.querySelector('#contact').offsetTop")
    scroll_to(page, ctop, steps=30, mobile=mobile)
    page.wait_for_timeout(500)
    page.screenshot(path=f'{OUT}/{name}_11_contact_land.png')
    page.wait_for_timeout(2200)
    page.screenshot(path=f'{OUT}/{name}_12_contact.png')
    fps['contact'] = page.evaluate('window.__fps()')
    log_beads = [page.evaluate('window.__beads()')]
    box = page.evaluate("(()=>{const r=document.getElementById('contact-word').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    # ポインタで滴を押す：滴ごとに横からなでる
    ct = page.evaluate("(()=>{const c=document.getElementById('contact-top').getBoundingClientRect();return [c.left,c.top]})()")
    for bx, by, br in page.evaluate('window.__beads()')[:4]:
        for i in range(22):
            page.mouse.move(ct[0] + bx - 70 + i * 4.5, ct[1] + by + 3)
            page.wait_for_timeout(16)
        page.wait_for_timeout(350)
    page.wait_for_timeout(600)
    page.screenshot(path=f'{OUT}/{name}_13_contact_push.png')
    # 紙の上と文字の上をクリック
    page.mouse.click(box[0] + box[2] * 0.5, box[1] - 40)
    page.wait_for_timeout(500)
    sp = page.evaluate("(()=>{const c=document.getElementById('contact-top').getBoundingClientRect();return [c.left,c.top]})()")
    page.wait_for_timeout(1800)
    page.screenshot(path=f'{OUT}/{name}_14_contact_after.png')
    log_beads.append(page.evaluate('window.__beads()'))
    fps['contact_push'] = page.evaluate('window.__fps()')
    log.setdefault('beads', {})[name] = log_beads
    gl = page.evaluate("""()=>{const c=document.createElement('canvas').getContext('webgl2');if(!c)return 'none';
      const e=c.getExtension('WEBGL_debug_renderer_info');return e?c.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}""")
    log[name] = {'fps': fps, 'renderer': gl, 'errors': errs[:10]}
    vpath = page.video.path() if video else None
    ctx.close(); b.close()
    if vpath:
        shutil.move(vpath, f'{OUT}/{name}.webm')
        # お問い合わせだけの短い動画（最後の 14 秒）
        import subprocess
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-sseof', '-14', '-i', f'{OUT}/{name}.webm',
                        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', f'{OUT}/contact_{name}.mp4'], check=False)


with sync_playwright() as p:
    which = sys.argv[2] if len(sys.argv) > 2 else 'pc,sp'
    jobs = [('pc', 1440, 900, False, True), ('sp', 390, 844, True, True)]
    for j in jobs:
        if j[0] in which.split(','):
            run(p, *j)
    shutil.rmtree(os.path.join(OUT, '_v'), ignore_errors=True)
print(json.dumps(log, ensure_ascii=False, indent=1))
