# 12/11：ローディングの動画（スマホは回線を絞る）。shots/loader/video に webm と連番シートを残す
import sys, os, glob, time
from playwright.sync_api import sync_playwright
ARGS = ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=d3d11', '--enable-unsafe-swiftshader']
SLOW = {'offline': False, 'latency': 150, 'downloadThroughput': 1.6 * 1024 * 1024 / 8, 'uploadThroughput': 750 * 1024 / 8}
out = 'shots/loader/video'
os.makedirs(out, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=ARGS)
    for w,h,mob,paper in [(390,844,True,'b'),(390,844,True,'a'),(1440,900,False,'b')]:
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=mob, has_touch=mob, record_video_dir=out, record_video_size={'width': w if w<1000 else 960, 'height': h if w<1000 else 600})
        page = ctx.new_page()
        if mob:
            cdp = ctx.new_cdp_session(page); cdp.send('Network.enable'); cdp.send('Network.emulateNetworkConditions', SLOW)
        page.goto(f'http://127.0.0.1:5211/?paper={paper}', wait_until='commit')
        page.wait_for_function('window.__load && window.__load.reveal', timeout=30000)
        page.wait_for_timeout(2500)
        v = page.video; ctx.close()
        os.replace(v.path(), f'{out}/{w}_{paper}.webm')
    b.close()
