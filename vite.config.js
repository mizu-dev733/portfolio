import { defineConfig } from 'vite';
import { resolve } from 'node:path';
import { readdirSync, rmSync } from 'node:fs';
// 公開用：public に残している前の試作の画（部屋の v2〜v9・前の机の画など）は dist に入れない。public からは消さない（戻すとき用）。
// 今使っている画は other-side.js の ROOM・env.js の ENV_URL・desk-page.js（desk53/）・index.html・about.css。
const OLD_ASSETS = [
  'desk',                                     // 前の机の画（今は desk53/）
  'paper/paper-a-shade-512.jpg',
  'works/dappled-light-seats.jpg', 'works/jinko-lexis.jpg', 'works/portfolio-room.jpg', 'works/portfolio.jpg', 'works/watercolor.jpg',
  'works/jinko.png', 'works/lab-index.jpg', 'works/portfolio-top.jpg',   // 12/11：WebP（.webp）に置き換えた元の画
];
const KEEP_ENV = /^room-blender-v10-day(-512|-4k|-8k)?\.webp$/;   // 部屋の画は v10 の昼だけ
const dropOld = () => ({
  name: 'drop-old-assets', apply: 'build',
  closeBundle() {
    const out = resolve(__dirname, 'dist');
    for (const p of OLD_ASSETS) rmSync(resolve(out, p), { recursive: true, force: true });
    for (const f of readdirSync(resolve(out, 'env'))) if (!KEEP_ENV.test(f)) rmSync(resolve(out, 'env', f), { force: true });
  },
});
// 試作44：About を別ページ（/about/）に。2 ページの MPA
export default defineConfig({
  server: { host: '127.0.0.1', port: 5210, strictPort: true },
  plugins: [dropOld()],
  build: { rollupOptions: { input: { main: resolve(__dirname, 'index.html'), about: resolve(__dirname, 'about/index.html') } } },
});
