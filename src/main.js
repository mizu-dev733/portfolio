import Lenis from 'lenis';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { Water } from './water.js';
import { WorksGL } from './works-gl.js';
import { InkWipe } from './ink-wipe.js';
import { Beads } from './beads.js';
import { envImage } from './env.js';
import { deskPage, deskWarm } from './desk-page.js';
import { DESK_TILES } from './desk-tiles.js';
import { Swatches } from './swatch.js';
import { shell, loadRoom } from './shell.js';
import { register } from './app.js';
import { startDive, DIVE } from './dive.js';

gsap.registerPlugin(ScrollTrigger);

const root = document.documentElement;
const params = new URLSearchParams(location.search);
const EASE = 'power4.out'; // ≒ cubic-bezier(.22,1,.36,1)
const mobile = matchMedia('(max-width: 767px), (pointer: coarse)').matches;
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
// 試作53：About の部屋（three.js）のチャンクは、モジュールを読み終えてすぐ取りに行っていた。
// 12/11（表示の速さ）：ローディングでは待たず、トップが出たあとに用意する（prepareRoom。押す気配か、出てから少し経ったら）

// ---- 動き：OS の「視差効果を減らす」か ?motion=off のときだけ止める（切り替えの表示はなし） ----
const state = {
  motion: params.get('motion') === 'off' || (reduced && params.get('motion') !== 'on') ? 'off' : 'on',
};

// ---- 紙：A＝コールドプレスの水彩紙（藍がにじむ）／B＝蝋引き紙（Say hello では水がはじかれて滴になる） ----
// ?paper=a|b がいちばん強い。選んだ紙は覚える（読めない・書けないときは B のまま動く）
// 試作59：紙B が標準（みずさん 12/10）。紙A は選んだ人だけ（覚えている A はそのまま）
state.paper = (() => {
  const q = params.get('paper');
  if (q === 'a' || q === 'b') return q;
  try { return localStorage.getItem('pf-paper') === 'a' ? 'a' : 'b'; } catch { return 'b'; }
})();

// 試作54：About にいる間（トップの #swup は取っておいて外してある）は描かない・受けない
let active = true;

let water = null;
try {
  water = new Water(document.getElementById('water'), { mobile });
  if (state.paper === 'b') water.setKind(1);
} catch (e) {
  console.warn('[water] off:', e.message);
  document.getElementById('water').remove();
}

// ---- 紙B：にじみは一切出さず、水は玉になる（beads.js）。紙A のときは作らない ----
let beads = null;
let beadsFailed = false;
// 紙B の滴の大きさ：紙A のにじみの粒（water.drop(r) が広がりきった 1 つのシミ）と同じ見た目にする
// 試作19 で測定：シミの直径 ≈ 2·r·画面の高さ（縦長は water.js と同じく縮める）→ 滴の半径 = r·画面の高さ
const grainR = (f) => f * innerHeight * Math.min(1, (innerWidth / innerHeight) * 1.6);
const rnd = (a, b) => a + Math.random() * (b - a);
const isB = () => state.paper === 'b';
function ensureBeads() {
  if (beads || beadsFailed) return beads;
  try {
    beads = new Beads({ mobile });
    // 紙の切り替えとリンクの所には滴を入れない（覆って見えなく・押しにくくならないように。試作29）
    beads.keepEls = [
      ...[...document.querySelectorAll('.paper-switch')].map((el) => ({ el, pad: 18 })),
      ...[...document.querySelectorAll('.work-link, .cf-name a, .cf-mail, .cf-list a')].map((el) => ({ el, pad: 10 })),
      ...[...document.querySelectorAll('.top-about')].map((el) => ({ el, pad: 12 })),   // 試作62：右上の About
    ];
    beads.still = state.motion === 'off';
    if (water) { const pp = water.paperPixels(1); beads.setPaper(pp.px, pp.size); }
    sceneHero();
  } catch (e) {
    beadsFailed = true;
    console.warn('[beads] off:', e.message);
  }
  return beads;
}
// 要素の文字を 1 文字ずつ、画面の上の実際の位置（＋ dx, dy）に描く（canvas の字間に頼るとずれるため）
function drawText(x, el, dx, dy) {
  const cs = getComputedStyle(el);
  x.fillStyle = '#111';
  x.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
  x.textBaseline = 'middle';
  x.textAlign = 'left';
  const fs = parseFloat(cs.fontSize);
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const t = n.textContent;
    for (let i = 0; i < t.length; i++) {
      if (!t[i].trim()) continue;
      const rg = document.createRange();
      rg.setStart(n, i); rg.setEnd(n, i + 1);
      const r = rg.getBoundingClientRect();
      x.fillText(t[i], r.left + dx, r.top + dy + r.height / 2 + fs * 0.04);
    }
  }
}
// 紙の色からの暗さ（#111 の墨を 1 とした割合）。灰色の文字や罫線は、墨をその割合だけ薄く描く
const inkA = (col) => {
  const m = col.match(/[\d.]+/g);
  if (!m) return 0;
  const [r, g, b, a = 1] = m.map(Number);
  const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return Math.max(0, Math.min(1, (250 - L) / (250 - 17))) * a;
};
// 区画の中の文字（1 文字ずつ、それぞれの字体・色で）と罫線（下線・上線）を、画面の位置＋(dx, dy) に描く
function paintBlock(x, el, dx, dy) {
  x.fillStyle = '#111';
  x.textBaseline = 'middle';
  x.textAlign = 'left';
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const pe = n.parentElement;
    const th = pe && pe.closest('thead');   // スマホでは表の見出しを見えなくしている（1px に切り抜き）
    if (!pe || (th && th.getBoundingClientRect().height < 2)) continue;
    const t = n.textContent;
    if (!t.trim()) continue;
    const cs = getComputedStyle(pe);
    if (cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    x.globalAlpha = inkA(cs.color);
    x.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    const fs = parseFloat(cs.fontSize);
    for (let i = 0; i < t.length; i++) {
      if (!t[i].trim()) continue;
      const rg = document.createRange();
      rg.setStart(n, i); rg.setEnd(n, i + 1);
      const r = rg.getBoundingClientRect();
      if (r.width < 0.5) continue;
      x.fillText(t[i], r.left + dx, r.top + dy + r.height / 2 + fs * 0.04);
    }
  }
  [el, ...el.querySelectorAll('*')].forEach((e) => {
    const cs = getComputedStyle(e);
    const r = e.getBoundingClientRect();
    if (r.width < 2) return;
    // 外部リンクの矢印（.arr の SVG：viewBox 10×10 の線）も同じ位置・太さで描く（試作35）
    if (e.classList.contains('arr')) {
      const k = r.width / 10, ox = r.left + dx, oy = r.top + dy;
      x.globalAlpha = inkA(cs.color);
      x.strokeStyle = '#111'; x.lineWidth = parseFloat(cs.strokeWidth) || 1.35; x.lineCap = 'butt'; x.lineJoin = 'miter';
      x.beginPath();
      x.moveTo(ox + k, oy + 9 * k); x.lineTo(ox + 9 * k, oy + k);
      x.moveTo(ox + 2.6 * k, oy + k); x.lineTo(ox + 9 * k, oy + k); x.lineTo(ox + 9 * k, oy + 7.4 * k);
      x.stroke();
      return;
    }
    const bb =parseFloat(cs.borderBottomWidth), bt = parseFloat(cs.borderTopWidth);
    if (bb > 0 && cs.borderBottomStyle !== 'none') { x.globalAlpha = inkA(cs.borderBottomColor); x.fillRect(r.left + dx, r.bottom - bb + dy, r.width, bb); }
    if (bt > 0 && cs.borderTopStyle !== 'none') { x.globalAlpha = inkA(cs.borderTopColor); x.fillRect(r.left + dx, r.top + dy, r.width, bt); }
    // ::after の文字（スマホの Pages の「P」など）：本文の最後の字の右に続けて描く
    const ac = getComputedStyle(e, '::after');
    const m = /^"(.+)"$/.exec(ac.content);
    if (m && e.lastChild && e.lastChild.nodeType === 3 && e.lastChild.textContent.trim()) {
      const rg = document.createRange();
      rg.selectNodeContents(e.lastChild);
      const lr = rg.getBoundingClientRect();
      x.globalAlpha = inkA(ac.color);
      x.font = `${ac.fontWeight} ${ac.fontSize} ${ac.fontFamily}`;
      x.fillText(m[1], lr.right + dx, lr.top + dy + lr.height / 2 + parseFloat(ac.fontSize) * 0.04);
    }
  });
  x.globalAlpha = 1;
}
// About・Client work・フッターの文字と罫線を描き直して渡す（滴の下で虫眼鏡のように拡大して透けるように）
const BLOCKS = ['.intro', '.record-head', '.record-table', '.cf-1', '.cf-3', '.cf-copy'];
// 12/11（表示の速さ）：画面の下の方の文字（表・フッター）を描き直すのは重い（スマホで 1 回 60ms ほど）。
//   ページが出る所で 3 回続けて呼ばれていたので、手が空いた時に 1 回にまとめる（滴がそこへ届く前には描き終わる）
let blocksQ = false;
function sceneBlocks() {
  if (!beads || blocksQ) return;
  blocksQ = true;
  (window.requestIdleCallback || ((f) => setTimeout(f, 100)))(() => { blocksQ = false; sceneBlocksNow(); }, { timeout: 1000 });
}
function sceneBlocksNow() {
  if (!beads) return;
  const PAD = 14;
  beads.setBlocks(BLOCKS.map((q) => document.querySelector(q)).filter(Boolean).map((el) => ({
    el, pad: PAD,
    draw: (x) => { const r = el.getBoundingClientRect(); paintBlock(x, el, PAD - r.left, PAD - r.top); },
  })));
}
// ファーストビューの見出しを描き直して渡す（滴の下で拡大して透けるように。小さな文字も一緒に）
function sceneHero() {
  if (!beads) return;
  const hero = document.getElementById('hero');
  const fill = document.querySelector('.hero-title .ink-fill');
  const top = hero.getBoundingClientRect().top + window.scrollY;
  const h = hero.offsetHeight;
  beads.setScene(top + h, (x) => {
    drawText(x, fill, 0, window.scrollY);
    hero.querySelectorAll('.hero-role, .hero-place, .hero-scroll, .ps-hero').forEach((el) => paintBlock(x, el, 0, window.scrollY));
  });
  sceneBlocks();
  // 大きな滴の上限（紙A のいちばん大きなにじみの粒ほど）
  beads.maxR = Math.max(24, grainR(0.15));
}

function applyState() {
  root.classList.toggle('still', state.motion === 'off');
  if (water) water.still = state.motion === 'off';
  if (beads) beads.still = state.motion === 'off';
}

// ---- 慣性スクロール（重め） ----
let lenis = null;
function setMotion() {
  const on = state.motion === 'on';
  if (on && !lenis) {
    lenis = new Lenis({ duration: 1.1, wheelMultiplier: 0.7, touchMultiplier: 1 });
    lenis.on('scroll', ScrollTrigger.update);
    window.__lenis = lenis;
  } else if (!on && lenis) {
    lenis.destroy();
    lenis = null;
  }
  ScrollTrigger.refresh();
}
gsap.ticker.add((t) => lenis && lenis.raf(t * 1000));
gsap.ticker.lagSmoothing(0);

// ---- 冒頭：水が見出しを染める ----
let introTl = null;
function intro(delay = 0.35) {
  if (introTl) introTl.kill();
  if (isB()) { introB(delay); return; }
  const el = document.querySelector('.hero-title');
  const fill = el.querySelector('.ink-fill');
  const r = el.getBoundingClientRect();
  const ox = 0.3, oy = 0.55;
  fill.style.setProperty('--ox', `${ox * 100}%`);
  fill.style.setProperty('--oy', `${oy * 100}%`);
  if (state.motion === 'off' || !water) {
    fill.style.setProperty('--r', '200%');
    if (water) {
      for (let i = 0; i < 8; i++) {
        water.drop(r.left + r.width * (0.1 + Math.random() * 0.8), r.top + r.height * (0.2 + Math.random() * 0.6), 0.06 + Math.random() * 0.07, 0, 0.14 + Math.random() * 0.12);
      }
    }
    return;
  }
  const o = { r: 0 };
  introTl = gsap.timeline({ delay });
  introTl.to(o, {
    r: 200, duration: 2.8, ease: 'power2.inOut',
    onUpdate: () => fill.style.setProperty('--r', `${o.r}%`),
  }, 0);
  // 大きな滴を数個：ふちに藍がたまって、紙の目にしみる
  const cx = r.left + r.width * ox;
  const cy = r.top + r.height * oy;
  const drops = mobile ? 6 : 9;
  for (let i = 0; i < drops; i++) {
    const t = i / drops;
    introTl.call(() => {
      const ang = Math.random() * Math.PI * 2;
      const d = 0.15 + t * 0.7;
      const x = cx + Math.cos(ang) * r.width * d * 0.6;
      const y = cy + Math.sin(ang) * r.height * d * 0.55;
      water && water.drop(x, y, 0.1 + (1 - t) * 0.08 + Math.random() * 0.04, 1.2, 0.3 + Math.random() * 0.22);
    }, null, 0.05 + t * 2.0);
  }
  // 澄んだ水を二滴：顔料が押し出されて「にじみの花」になる
  introTl.call(() => water && water.drop(cx + r.width * 0.1, cy - r.height * 0.08, 0.07, 1.4, 0.0), null, 2.6);
  introTl.call(() => water && water.drop(cx - r.width * 0.12, cy + r.height * 0.1, 0.05, 1.2, 0.0), null, 3.1);
}

// 紙B：見出しはにじまずにそのまま現れ、上に藍の水の滴がぽつぽつと落ちて乗る（後ろの文字を映す）
// 落ちた滴は弾んで丸くなり、近いものはくっつく。ページを動かしても紙と一緒に残る
function heroSpots() {
  const el = document.querySelector('.hero-title');
  const r = el.getBoundingClientRect();
  const y = window.scrollY;
  // 文字の上の、だいたい決まった所（毎回少しずつずらす）。大きさは紙A のにじみの粒と同じくらい。数は少なく
  const P = mobile
    ? [[0.76, 0.26, 0.065], [0.84, 0.86, 0.035]]   // スマホは見出しが狭いので 2 つ（ローディングの 1 滴が左に残る）
    : [[0.58, 0.32, 0.095], [0.82, 0.74, 0.07], [0.16, 0.8, 0.055]];   // 試作65：小さくて目立たない 1 つ（0.4, 0.62, 0.03）を外した（みずさん 12/11「若干減らしたい」）
  return P.map(([u, v, k]) => [r.left + r.width * (u + (Math.random() - 0.5) * 0.04), y + r.top + r.height * (v + (Math.random() - 0.5) * 0.06), grainR(k) * rnd(0.9, 1.1)]);
}
function introB(delay) {
  const fill = document.querySelector('.hero-title .ink-fill');
  fill.style.setProperty('--r', '200%');
  if (!ensureBeads()) return;
  const spots = heroSpots();
  if (state.motion === 'off') {
    spots.forEach(([x, y, r]) => beads.add(x, y, r, { land: false }));
    return;
  }
  introTl = gsap.timeline({ delay });
  spots.forEach(([x, y, r], i) => introTl.call(() => beads.add(x, y, r), null, 0.15 + i * 0.28 + Math.random() * 0.08));
}

const clamp01 = (v) => Math.min(1, Math.max(0, v));

// ---- 作品：1 画面 1 作品。次の作品は枠の中央から、紙に落ちた水のように染み出して広がる ----
// 画像は WebGL のテクスチャにしてシェーダーで入れ替える（works-gl.js）。水際で画が流れ、色が少しずれる。
// WebGL が使えないときは、試作 5 の「小さな窓から広がる」clip-path に戻す。左の文字は広がりと同時ににじんで入れ替わる。
// 試作53：can＝その作品で「何ができると分かるか」の一行（技術のラベル・作品の説明 note とは別。みずさん 12/10）
//   試作73：作品名の下の一行（can）は全作品で外した（みずさん 12/11「ここの『思いついた動きを、』みたいなところ要らない。全作品」）
const WORKS = [
  { title: '人口のかたち', note: '日本の人口 150 年を粒で見せるデータ作品', year: '2026', role: '企画・データ・デザイン・実装', tech: 'Vite / Canvas 2D / Python / Cloudflare', url: 'https://jinko-no-katachi.iegoto.workers.dev/' },
  // Lab は小さな作品を集めた一覧ページそのものを 1 作品として見せる
  { title: 'Lab', note: '小さな Web の作品を集めた作品集', year: '2026', role: 'デザイン・実装', tech: 'Astro / GSAP / Lenis / Cloudflare', url: 'https://lab-2fs.pages.dev/' },
  // 試作58：Watercolor（Lab の未公開の枝にある）をやめ、このサイト自身に（紙A の水彩もこのサイトに入っている。みずさん 12/10）。
  //   押すと About の部屋へ（More about me と同じ転換。新しいタブではなく swup で）。room：同じサイトの中へ行く作品
  { title: 'Portfolio', note: '水野なので、水。紙と滴の向こうの部屋へ。', year: '2026', role: '企画・デザイン・実装', tech: 'Vite / WebGL2（GLSL）/ Three.js / GSAP / Lenis / swup / Blender', url: '/about/', room: true },
];
// 試作58：作品へのリンクの行き先。外の作品は新しいタブ、このサイト（room）は swup で About へ（target を外す＝swup が受ける）。矢印は → に（is-room）
function setWorkLink(a, w) {
  a.href = w.url;
  a.classList.toggle('is-room', !!w.room);
  if (w.room) { a.removeAttribute('target'); a.removeAttribute('rel'); a.setAttribute('data-room', ''); }
  else { a.target = '_blank'; a.rel = 'noopener'; a.removeAttribute('data-room'); }
}
// 小さな窓の位置（枠の中の割合、中心）と大きさ：どの切り替えも枠の中央から
const FROM = [0.5, 0.5, 0.24];
const worksEl = document.getElementById('works');
const frameEl = document.getElementById('works-frame');
const figs = [...frameEl.querySelectorAll('.wf')];
const imgs = figs.map((f) => f.querySelector('img'));
const linkEl = document.getElementById('work-link');
let worksGL = null;
try {
  const cv = document.createElement('canvas');
  cv.className = 'wf-gl';
  cv.setAttribute('aria-hidden', 'true');
  frameEl.appendChild(cv);
  worksGL = new WorksGL(cv, imgs, { mobile });
  frameEl.classList.add('gl');
} catch (e) {
  console.warn('[works-gl] off:', e.message);
  frameEl.querySelector('.wf-gl')?.remove();
}
let scrollVel = 0;     // スクロール速度（なめらかに）
let worksVisible = true;
ScrollTrigger.create({ trigger: '#works', start: 'top bottom', end: 'bottom top', onToggle: (self) => { worksVisible = self.isActive; } });
worksEl.style.setProperty('--n', WORKS.length);
let worksT = 0;        // 目標（スクロール）
let worksS = 0;        // 表示（重く追う）
ScrollTrigger.create({
  trigger: worksEl, start: 'top top', end: 'bottom bottom',
  onUpdate: (self) => { worksT = self.progress * (WORKS.length - 1); },
});

// 文字はスクロールに合わせて、画の水の広がり（p）と同時ににじんで入れ替える（案 1）
// 古い文字：紙に水が落ちたインクのように、ぼけながら少し広がって薄れる。新しい文字：ぼけた所からくっきり（乾く）
// 上の行から少しずつずらし（≒ 0.05 秒）、画の広がりの中ほどで古い→新しいが入れ替わる。逆スクロールはそのまま戻る
// 広がりは letter-spacing ではなく scale（レイアウトを動かさない）。ぼかしはスマホで弱く、値が変わったときだけ書く
const INK_BLUR = mobile ? 3.5 : 6;
const INK_WIN = 0.3;     // 1 行がにじんで入れ替わる幅（p の中で）
const INK_STAG = 0.03;   // 行ごとのずれ
const INK_MID = 0.4;     // 画の水が枠の半分ほどを覆うあたり（works-gl.js の広がりは smoothstep で、p≈0.4 で半分）
const inkLines = [
  [document.getElementById('work-no'), ...document.querySelectorAll('#works-meta .roll')],
].flat().map((el) => {
  const f = el.dataset.f || 'no';
  const a = el.firstElementChild;
  const b = document.createElement('span');
  b.setAttribute('aria-hidden', 'true');
  el.appendChild(b);
  return { el, f, a, b, k: f === 'no' ? 0 : ['title', 'note', 'year', 'role', 'tech'].indexOf(f), key: '' };
});
const linkLine = { el: linkEl, k: 6, key: '' };
const INK_START = INK_MID - (INK_WIN + INK_STAG * 6) / 2;
const workText = (j, f) => (f === 'no' ? String(j + 1).padStart(2, '0') : WORKS[j][f]);
const smooth = (x) => x * x * (3 - 2 * x);
// 古い文字（o：0→1 で消える）と新しい文字（m：0→1 で現れる）のスタイル
// 紙B：ぼかさない。水の向こうを見るように、縦に少し伸びて流れて入れ替わる
function inkOut(st, o) {
  if (o <= 0) { st.opacity = ''; st.filter = ''; st.transform = ''; return; }
  if (isB()) {
    st.opacity = (1 - o).toFixed(3); st.filter = '';
    st.transform = `translateY(${(o * 0.18).toFixed(3)}em) scale(1, ${(1 + 0.22 * o).toFixed(3)})`;
    return;
  }
  st.opacity = (1 - o).toFixed(3);
  st.filter = `blur(${(o * INK_BLUR).toFixed(1)}px)`;
  st.transform = `scale(${(1 + 0.07 * o).toFixed(3)}, ${(1 + 0.03 * o).toFixed(3)})`;
}
function inkIn(st, m) {
  if (m >= 1) { st.opacity = ''; st.filter = ''; st.transform = ''; return; }
  if (isB()) {
    st.opacity = m.toFixed(3); st.filter = '';
    st.transform = `translateY(${(-(1 - m) * 0.18).toFixed(3)}em) scale(1, ${(1 + 0.22 * (1 - m)).toFixed(3)})`;
    return;
  }
  st.opacity = m.toFixed(3);
  st.filter = `blur(${((1 - m) * INK_BLUR * 0.8).toFixed(1)}px)`;
  st.transform = `scale(${(1 + 0.04 * (1 - m)).toFixed(3)})`;
}
// 大きな画のリンク：行き先は、水の広がりが枠の半分を越えたら次の作品へ（より多く見えている方）
const hitEl = document.getElementById('wf-hit');
const cursorEl = document.getElementById('wf-cursor');
// 紙B：作品の画（リンク）の上には水滴を乗せない。画面に出ている画の四角（画面 px）
function artRect() {
  const r = hitEl.getBoundingClientRect();
  return r.bottom > 0 && r.top < innerHeight && r.width > 0 ? r : null;
}
function overArt(x, y) {
  const r = artRect();
  return !!r && x > r.left && x < r.right && y > r.top && y < r.bottom;
}
let hitJ = 0;
function setHit(j) {
  if (j === hitJ) return;
  hitJ = j;
  setWorkLink(hitEl, WORKS[j]);
  hitEl.setAttribute('aria-label', WORKS[j].room ? `${WORKS[j].title}：このサイトの About へ` : `${WORKS[j].title} を開く（新しいタブ）`);
}
// マウスのときだけ、小さな「View ↗」がポインタに少し遅れて付いてくる。キーボードのフォーカスでは枠の中央に出す
{
  const still = () => state.motion === 'off';
  // 位置は CSS の translate だけで動かす（GSAP の x/y だと、出てくるときの scale を transform に取り込んで小さいまま残るため）
  const pos = { x: 0, y: 0 };
  const put = () => { cursorEl.style.translate = `${pos.x}px ${pos.y}px`; };
  const toX = gsap.quickTo(pos, 'x', { duration: 0.6, ease: 'power3', onUpdate: put });
  const toY = gsap.quickTo(pos, 'y', { duration: 0.6, ease: 'power3', onUpdate: put });
  const place = (x, y, now) => {
    x -= cursorEl.offsetWidth / 2; y -= cursorEl.offsetHeight / 2;
    if (now || still()) { toX(x, x); toY(y, y); put(); } else { toX(x); toY(y); }
  };
  const local = (e) => { const r = hitEl.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  hitEl.addEventListener('pointerenter', (e) => {
    if (e.pointerType !== 'mouse') return;
    place(...local(e), true);
    hitEl.classList.add('hover');
  });
  hitEl.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') place(...local(e)); });
  hitEl.addEventListener('pointerleave', () => hitEl.classList.remove('hover'));
  hitEl.addEventListener('focus', () => { if (hitEl.matches(':focus-visible')) place(hitEl.clientWidth / 2, hitEl.clientHeight / 2, true); });
}

let shown = 0;     // 今くっきり見えている作品（主に確認用）
let inkI = -1;
function inkWorks(i, p) {
  if (i !== inkI) {
    inkI = i;
    for (const L of inkLines) { L.a.textContent = workText(i, L.f); L.b.textContent = workText(i + 1, L.f); L.key = ''; }
  }
  for (const L of [...inkLines, linkLine]) {
    const q = clamp01((p - INK_START - L.k * INK_STAG) / INK_WIN);
    const o = smooth(clamp01(q / 0.6));          // 古い：前半で消える
    const m = smooth(clamp01((q - 0.4) / 0.6));  // 新しい：後半で現れる（少し重ねる）
    const key = o.toFixed(3) + m.toFixed(3);
    if (key === L.key) continue;
    L.key = key;
    if (L === linkLine) {
      // View は文字が同じなので 1 つの要素で消えて→現れる。行き先は中央で替える
      if (q < 0.5) inkOut(L.el.style, o); else inkIn(L.el.style, m);
      setWorkLink(L.el, WORKS[q < 0.5 ? i : i + 1]);
      continue;
    }
    inkOut(L.a.style, o);
    inkIn(L.b.style, m);
    L.a.toggleAttribute('aria-hidden', q >= 0.5);
    L.b.toggleAttribute('aria-hidden', q < 0.5);
  }
  shown = p >= 0.5 ? i + 1 : i;
  setHit(p < INK_MID ? i : i + 1);
}
const segEase = (f) => clamp01((f - 0.12) / 0.7);   // 区間の頭と終わりは止まって見せる
const inOut = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
let lastDropSeg = -1;
let lastI = -1, lastP = -1;
window.__works = () => ({ t: worksT, s: worksS, shown });
function updateWorks() {
  const n = WORKS.length;
  worksS += (worksT - worksS) * (state.motion === 'off' ? 1 : 0.08);
  if (Math.abs(worksT - worksS) < 1e-4) worksS = worksT;
  const s = Math.min(Math.max(worksS, 0), n - 1);
  const i = Math.min(Math.floor(s), n - 2);
  const p = state.motion === 'off' ? Math.round(clamp01(s - i)) : segEase(s - i);
  inkWorks(i, p);
  if (worksGL) {
    if (!worksVisible) return;
    const [ox, oy] = FROM;
    const v = state.motion === 'off' ? 0 : scrollVel;
    worksGL.render(i, p, v, [ox, oy], performance.now() / 1000);
    dropsAtEdge(i, p);
    return;
  }
  if (i === lastI && Math.abs(p - lastP) < 1e-4) return;
  lastI = i; lastP = p;
  const e = inOut(p);
  const [cx, cy, sz] = FROM;
  figs.forEach((f, k) => {
    if (k < i) { f.style.visibility = 'hidden'; return; }
    if (k > i + 1) { f.style.visibility = 'hidden'; return; }
    f.style.visibility = 'visible';
    if (k === i) {
      // 今の作品：奥へ少し沈み、暗くなる
      f.style.clipPath = 'none';
      imgs[k].style.transform = `scale(${1 + 0.06 * e})`;
      f.style.setProperty('--dim', (0.45 * e).toFixed(3));
      return;
    }
    // 次の作品：小さな窓（縦長）から枠いっぱいへ。中の画は大きめから等倍へ
    const w0 = sz, h0 = sz * 1.5;
    const l = (cx - w0 / 2) * (1 - e), r = (1 - cx - w0 / 2) * (1 - e);
    const t = (cy - h0 / 2) * (1 - e), b = (1 - cy - h0 / 2) * (1 - e);
    f.style.clipPath = p <= 0 ? 'inset(50% 50% 50% 50%)' : `inset(${(t * 100).toFixed(2)}% ${(r * 100).toFixed(2)}% ${(b * 100).toFixed(2)}% ${(l * 100).toFixed(2)}%)`;
    imgs[k].style.transform = `scale(${1.32 - 0.32 * e})`;
    f.style.setProperty('--dim', '0');
  });
  dropsAtEdge(i, p);
}
// 広がりきるころ、枠のまわりの紙にも藍が少しにじむ
// 紙B：にじまず、枠の外へ小さな水滴が跳ねて残る
function dropsAtEdge(i, p) {
  if (isB() && state.motion === 'on' && p > 0.82 && p < 0.97 && lastDropSeg !== i) {
    lastDropSeg = i;
    if (!ensureBeads()) return;
    const r = frameEl.getBoundingClientRect();
    // 枠の外に 1 つ（紙A の縁のにじみの粒と同じくらいの大きさ）。画の上には乗せない。試作65：2 → 1
    const s0 = Math.floor(Math.random() * 4);
    for (let n = 0; n < 1; n++) {
      const side = (s0 + n * 2 + (Math.random() < 0.5 ? 1 : 0)) % 4;
      const R = grainR(rnd(0.03, 0.06));
      const u = 0.1 + Math.random() * 0.8;
      const px = side === 0 ? r.left - R - 10 : side === 1 ? r.right + R + 10 : r.left + r.width * u;
      const py = side === 2 ? r.top - R - 10 : side === 3 ? r.bottom + R + 10 : r.top + r.height * u;
      beads.add(px, py + window.scrollY, R);
    }
  }
  if (water && !isB() && state.motion === 'on' && p > 0.82 && p < 0.97 && lastDropSeg !== i) {
    lastDropSeg = i;
    const r = frameEl.getBoundingClientRect();
    for (let k = 0; k < 5; k++) {
      const side = k % 4;
      const u = 0.1 + Math.random() * 0.8;
      const px = side === 0 ? r.left - 6 : side === 1 ? r.right + 6 : r.left + r.width * u;
      const py = side === 2 ? r.top - 6 : side === 3 ? r.bottom + 6 : r.top + r.height * u;
      water.drop(px, py, 0.04 + Math.random() * 0.05, 0.9, 0.12 + Math.random() * 0.1);
    }
  }
  if (p < 0.2) lastDropSeg = -1;
}

// ---- お問い合わせ：Say hello のまわりに、藍の水彩のシミが乾いて残っている ----
const word = document.getElementById('contact-word');
let contactVisible = false;
let stained = false;
ScrollTrigger.create({
  trigger: '#contact', start: 'top bottom', end: 'bottom top',
  onToggle: (self) => {
    contactVisible = self.isActive;
    if (water) water.keep = self.isActive;   // 見えている間は跡を薄れさせない
  },
  onLeaveBack: () => { stained = false; },   // 上へ離れると跡は流れていくので、次に来たらまた置く
});
// 文字が見えたら、文字の右下と左上に顔料を置く（読みやすさを邪魔しないよう、文字の外側寄りに薄めに）
function stain() {
  const h = innerHeight;
  const k = mobile ? 0.75 : 1;
  // スクロール中でもずれないよう、置くたびに文字の位置を測り直す
  const at = (fn) => () => {
    const rg = document.createRange();
    rg.selectNodeContents(word);
    const rs = [...rg.getClientRects()];
    const first = rs[0], last = rs[rs.length - 1];
    fn(last.right - last.width * 0.06, last.bottom - last.height * 0.12,
      first.left + first.width * 0.02, first.top + first.height * 0.08);
  };
  const j = [0, 0, 0, 0].map(() => (Math.random() - 0.5) * h * 0.02);
  // 右下：大きめのシミをいくつか重ねて、形を不揃いに／左上：小さめ
  at((mx, my, lx, ly) => {
    water.drop(mx, my, 0.085 * k, 1.3, 0.26);
    water.drop(mx + h * 0.06 * k + j[0], my + h * 0.03 + j[1], 0.06 * k, 1.1, 0.2);
    water.drop(mx - h * 0.05 * k + j[2], my + h * 0.05 + j[3], 0.045 * k, 1.0, 0.18);
    water.drop(lx, ly, 0.045 * k, 1.0, 0.16);
  })();
  gsap.delayedCall(0.3, at((mx, my, lx, ly) => water.drop(lx - h * 0.035 * k, ly - h * 0.02, 0.025 * k, 0.9, 0.12)));
  gsap.delayedCall(0.6, at((mx, my) => water.drop(mx + h * 0.11 * k, my + h * 0.08, 0.016 * k, 0.8, 0.12)));
  // 乾きかけに澄んだ水を少し：にじみの花（バックラン）
  gsap.delayedCall(state.motion === 'off' ? 0 : 1.6, at((mx, my) => water.drop(mx + h * 0.01, my + h * 0.015, 0.035 * k, 0.8, 0)));
}
function wordInView() {
  const r = word.getBoundingClientRect();
  return r.bottom < innerHeight * 0.85 + 1 && r.bottom > 0;
}
// 文字が見えてきたら：紙A は顔料のシミ、紙B ははじかれた水滴がぽとりと落ちる
function arrive() {
  if (state.paper === 'b') { landDrop(); return; }
  if (stained || !water) return;
  stained = true;
  stain();
}
ScrollTrigger.create({
  trigger: word, start: 'bottom 85%',
  // 試作53：一拍あとに（下の方で開き直したときは作った直後に呼ばれ、下の Say hello の滴（helloB）がまだ用意されていなかった）
  onEnter: () => Promise.resolve().then(arrive),
});

// ---- 紙B：はじかれた大きな 1 滴。ほかの滴と同じ beads.js の滴（pin）で、動きだけここで決める ----
const contactTop = document.getElementById('contact-top');
let helloB = null;   // beads の中の Say hello の滴
function ensureDrop() {
  if (!ensureBeads()) return null;
  if (!helloB || !beads.list.includes(helloB)) {
    helloB = beads.add(0, 0, 1, { land: false, pin: true });
    helloB.irr = 0.09;   // 大きな滴なので、蝋の上で縁が引っかかっていびつ（ほかの大きな滴と同じくらい）
    helloB.s = 0;
  }
  layoutDrop();
  return helloB;
}
const bead = window.__bead = { x: 0, y: 0, tx: 0, ty: 0, vx: 0, vy: 0, r: 0, scale: 0, wob: [0, 0, 0], wv: [0, 0, 0], ph: 0, sx: 0, sy: 0, landed: false };
function layoutDrop() {
  if (!beads || !isB()) return;
  const r = contactTop.getBoundingClientRect();
  // 滴の中で屈折して映る Say hello の文字（ページの上の実際の位置に 1 文字ずつ）
  beads.setScene2({ left: r.left, top: r.top + window.scrollY, width: r.width, height: r.height },
    (x) => drawText(x, word, -r.left, -r.top));
  // 大きめ：PC は区画の高さの 3 割ほど、スマホは幅の 2 割弱（試作81：Say hello を 1 行にして文字が低くなったので 0.23 → 0.17）
  bead.r = Math.min(r.height * (mobile ? 0.2 : 0.3), r.width * (mobile ? 0.17 : 0.14));
  // 文字の上に乗る：文字の外形の中心（スマホは左寄せ＝試作40。PC は区画の中央と同じ）
  const rg = document.createRange();
  rg.selectNodeContents(word);
  const tb = rg.getBoundingClientRect();
  bead.tx = tb.width ? tb.left + tb.width / 2 - r.left : r.width * 0.5;
  bead.ty = tb.height ? tb.top + tb.height / 2 - r.top : r.height * 0.54;
  if (!bead.x) { bead.x = bead.tx; bead.y = bead.ty; }
}
function landDrop() {
  if (!ensureDrop() || bead.landed) return;
  bead.landed = true;
  if (state.motion === 'off') { bead.scale = 1; return; }
  // 小さく落ちて、表面張力で弾んで広がる
  gsap.fromTo(bead, { scale: 0.15 }, { scale: 1, duration: 1.8, ease: 'elastic.out(1, 0.42)' });
  bead.wv = [0.9, -0.6, 0.4];
}
const local = { x: -1, y: -1, in: false };
contactTop.addEventListener('pointermove', (e) => {
  const r = contactTop.getBoundingClientRect();
  local.x = e.clientX - r.left; local.y = e.clientY - r.top; local.in = true;
});
contactTop.addEventListener('pointerleave', () => { local.in = false; });
contactTop.addEventListener('pointerup', (e) => { if (e.pointerType !== 'mouse') local.in = false; });
function updateDrop(t, dt) {
  if (helloB) helloB.s = 0;
  if (!helloB || !beads || state.paper !== 'b' || !contactVisible) return;
  if (!beads.list.includes(helloB)) ensureDrop();
  if (state.motion === 'off') {
    bead.scale = 1;
    bead.x = bead.tx; bead.y = bead.ty; bead.wob = [0, 0, 0]; bead.sx = bead.sy = 0;
  } else if (tripping) {
    // 試作53：この滴に入り込んでいる間は止める（ポインタについていかない・揺れを静める）
    bead.vx = bead.vy = 0; bead.sx *= 0.8; bead.sy *= 0.8;
    for (let k = 0; k < 3; k++) { bead.wob[k] *= 0.85; bead.wv[k] = 0; }
  } else {
    // ポインタについてくる（ばね）。左右は画面の端近くまで大きく、上下は少しだけ。速いと揺れる。
    // 触っていないスマホでは、ゆっくり左右に転がり、スクロールの勢いでも少し押される
    const W = contactTop.clientWidth;
    const minX = bead.r * 1.3 + 8, maxX = W - bead.r * 1.3 - 8;
    let fx = bead.tx, fy = bead.ty;
    if (local.in) {
      fx = bead.tx + (local.x - bead.tx) * 0.92;
      fy = bead.ty + (local.y - bead.ty) * 0.12;
    } else if (mobile) {
      fx = bead.tx + Math.sin(t * 0.45) * W * 0.24 + scrollVel * W * 0.15;
    }
    fx = Math.min(maxX, Math.max(minX, fx));
    bead.vx += ((fx - bead.x) * 22 - bead.vx * 6.5) * dt;
    bead.vy += ((fy - bead.y) * 30 - bead.vy * 7) * dt;
    bead.x += bead.vx * dt; bead.y += bead.vy * dt;
    const sp = Math.hypot(bead.vx, bead.vy) / Math.max(bead.r, 1);
    for (let k = 0; k < 3; k++) {
      const kick = sp * (k === 0 ? 0.5 : 0.3) * dt * (Math.random() - 0.35);
      bead.wv[k] += (-bead.wob[k] * (110 + k * 70) - bead.wv[k] * 3.5) * dt + kick;
      bead.wob[k] = Math.max(-0.1, Math.min(0.1, bead.wob[k] + bead.wv[k] * dt));
    }
    bead.ph = t * 1.3;
    // 動く向きに少し伸びる（転がる水の重さ）。ポインタが近いと、そちらへ引かれる
    let px = Math.max(-1, Math.min(1, bead.vx / 900)) * bead.r * 0.1, py = 0;
    if (local.in) {
      const dx = local.x - bead.x, dy = local.y - bead.y;
      const d = Math.hypot(dx, dy);
      const pull = Math.max(0, 1 - d / (bead.r * 2.6)) * bead.r * 0.16;
      px += (d > 1 ? dx / d : 0) * pull; py += (d > 1 ? dy / d : 0) * pull;
    }
    bead.sx += (px - bead.sx) * 0.12;
    bead.sy += (py - bead.sy) * 0.12;
  }
  // beads の滴へ：位置はページの px、大きさは落ちたときの弾み、揺れと伸びはそのまま
  // 試作61：入り込んでいる間は位置を動かさない（ページを CSS で大きくしているので、測り直すと canvas の拡大と二重にずれていた）
  if (!(tripping && trip && trip.b === helloB && root.classList.contains('os-trip'))) {
    const cr = contactTop.getBoundingClientRect();
    helloB.x = cr.left + bead.x;
    helloB.y = cr.top + window.scrollY + bead.y;
  }
  helloB.r = bead.r;
  helloB.s = bead.scale;
  helloB.w = bead.wob[0] + 0.6 * bead.wob[1] + 0.006 * Math.sin(t * 1.7);
  helloB.ph = bead.ph;
  helloB.sx = bead.sx; helloB.sy = bead.sy;
}

// ---- 「Scroll」の 1 滴：スクロールし始めたらすっと消し、ファーストビューに戻ったらまた出す。消えている間は止める（試作33）----
{
  let stopT = 0;
  const scAway = () => {
    if (!active) return;
    const a = window.scrollY > 8;
    if (a === root.classList.contains('sc-away')) return;
    root.classList.toggle('sc-away', a);
    clearTimeout(stopT);
    if (a) stopT = setTimeout(() => root.classList.add('sc-stop'), 600);
    else root.classList.remove('sc-stop');
  };
  addEventListener('scroll', scAway, { passive: true });
  scAway();
}

// ---- 紙の切り替え（ファーストビューの右上と、フッター）：小さな円の試し塗り 2 つ（試作28）----
const paperBtns = [...document.querySelectorAll('.paper-switch button')];
const paperGroups = [...document.querySelectorAll('.paper-switch')];
let swatches = null;
try { swatches = new Swatches(paperGroups, { still: state.motion === 'off' }); if (params.has('debug')) window.__swatches = swatches; } catch (e) { console.warn('[swatch] off:', e.message); }
// 輪を付ける紙（2 か所とも同じ）。押した瞬間に先に移して、幕のあとは今の紙
function selPaper(p) {
  paperGroups.forEach((g) => { g.dataset.sel = p; g.dataset.show = p; });
}
function showPaper() {
  root.classList.toggle('paper-b', state.paper === 'b');
  paperBtns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.paper === state.paper)));
  selPaper(state.paper);
}
// 名前は小さく添えるだけ：なでている／フォーカスしている紙片の名前、離れたら今の紙
paperBtns.forEach((b) => {
  const g = b.closest('.paper-switch');
  const peek = () => { g.dataset.show = b.dataset.paper; };
  const back = () => { if (!wiping) g.dataset.show = state.paper; };
  b.addEventListener('pointerenter', peek); b.addEventListener('focus', peek);
  b.addEventListener('pointerleave', back); b.addEventListener('blur', back);
});
function setPaper(p) {
  if (p === state.paper) return;
  state.paper = p;
  try { localStorage.setItem('pf-paper', p); } catch { /* 覚えられなくても切り替えはできる */ }
  showPaper();
  if (water) {
    water.setKind(p === 'b' ? 1 : 0);
    // 紙B ににじみの跡は持ち込まない
    if (p === 'b') water.clear();
  }
  if (worksGL) worksGL.setWax(p === 'b');
  if (p === 'b') {
    document.querySelector('.hero-title .ink-fill').style.setProperty('--r', '200%');
    if (ensureBeads()) {
      beads.clear(); beads.sceneK = 1;
      if (window.scrollY < innerHeight) heroSpots().forEach(([x, y, r]) => beads.add(x, y, r, { land: state.motion === 'on' }));
    }
  } else if (beads) beads.clear();
  // Say hello に居れば、紙を新しくして、その紙の出し方でもう一度置く（ほかの場所のにじみはそのまま）
  stained = false;
  bead.landed = false;
  bead.scale = 0;
  if (p === 'b') ensureDrop();
  if (contactVisible) {
    if (water) water.clear();
    if (wordInView()) arrive();
  }
}
// 紙を替える：押したボタンのあたりから藍がにじんで画面を覆い、覆いきった所で紙を入れ替えて（跡も片付けて）、引くと新しい紙（試作26）
function switchPaper(p, btn) {
  if (p === state.paper || wiping) return;
  if (!lenis || state.motion === 'off') { setPaper(p); return; }
  if (p === 'b') warmB();
  // 押した円に輪が移り、円が少しふくらんで中で試し塗りがはじけ（一滴広がり）、その円から幕が広がる
  selPaper(p);
  if (swatches) swatches.press(p);
  btn.classList.add('is-press');
  gsap.delayedCall(0.2, () => btn.classList.remove('is-press'));
  wiping = true;
  gsap.delayedCall(0.26, () => {
    wiping = false;
    const r = btn.getBoundingClientRect();
    inkWipe(r.left + r.width / 2, r.top + r.height / 2, () => setPaper(p));
  });
}
// 紙B の滴のシェーダーは重いので、Waxed に触れた（押す前の）所で先に作っておく。幕の途中で止まらないように
function warmB() {
  if (isB() || state.motion === 'off') return;
  envImage().catch(() => {});
  ensureBeads();
}
paperBtns.filter((b) => b.dataset.paper === 'b').forEach((b) => ['pointerenter', 'pointerdown', 'focus'].forEach((t) => b.addEventListener(t, warmB)));
paperBtns.forEach((b) => b.addEventListener('click', () => switchPaper(b.dataset.paper, b)));
paperBtns.forEach((b) => b.addEventListener('keydown', (e) => {
  if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) return;
  e.preventDefault();
  const n = state.paper === 'a' ? 'b' : 'a';
  const t = b.parentElement.querySelector(`[data-paper="${n}"]`);
  // 幕は移った先の円から
  switchPaper(n, t);
  t.focus();
}));
showPaper();

// ---- 毎フレーム：スクロール速度で水を足す ----
let lastY = window.scrollY;
let brush = 0;
let brushAcc = 0;
let brushGap = 0.3;   // 紙B：スクロールで次の滴が落ちるまでの間隔（画面の高さに対して）
const pointer = { x: 0, y: 0, px: 0, py: 0, moved: false };
// 紙B：ポインタの速さ（滴を押して転がす）と、なでた道のり（一定ごとに滴が生まれる）
const bptr = { x: 0, y: 0, vx: 0, vy: 0, on: false, lx: null, ly: null, acc: 0, moved: false };
addEventListener('pointermove', (e) => {
  // 試し塗りの円の上では、ページの紙は反応しない（円の中だけが反応する）
  if (e.target.closest && e.target.closest('.ps-pair')) { bptr.lx = null; return; }
  pointer.x = e.clientX; pointer.y = e.clientY; pointer.moved = true; bptr.moved = true;
});
document.addEventListener('pointerleave', () => { bptr.on = false; bptr.lx = null; });
document.addEventListener('pointerup', (e) => { if (e.pointerType !== 'mouse') { bptr.on = false; bptr.lx = null; } });
// スクロールで生まれた滴は画面内に最大 SCROLL_BEADS_MAX 個。超えたら古いものから乾いて消える（画面が埋まらないように。試作23）
const SCROLL_BEADS_MAX = mobile ? 5 : 4;   // 試作65：8 → PC 4・スマホ 5
function capScrollBeads() {
  const top = window.scrollY, bot = top + innerHeight;
  const on = beads.list.filter((b) => b.fromScroll && !b.die && !b.pin && b.y + b.r > top && b.y - b.r < bot);
  if (on.length <= SCROLL_BEADS_MAX) return;
  on.sort((a, c) => c.age - a.age);
  for (let i = 0; i < on.length - SCROLL_BEADS_MAX; i++) on[i].die = true;
}
function stepBeads(dt, dy) {
  if (!beads) return;
  if (!isB()) { beads.render(window.scrollY, 0); return; }
  if (state.motion === 'on') {
    // なでる：通った所に小さな滴が生まれ、勢いのまま少し転がる。近くの滴は押されて転がり、触れるとくっつく
    const x = pointer.x, y = pointer.y;
    if (bptr.moved) {
      if (bptr.lx === null) { bptr.lx = x; bptr.ly = y; }
      bptr.on = true;
    }
    if (bptr.on) {
      const mx = x - bptr.lx, my = y - bptr.ly;
      bptr.vx += (mx / Math.max(dt, 1 / 120) - bptr.vx) * 0.4;
      bptr.vy += (my / Math.max(dt, 1 / 120) - bptr.vy) * 0.4;
      bptr.x = x; bptr.y = y;
      bptr.lx = x; bptr.ly = y;
      const d = Math.hypot(mx, my);
      if (d > 0.5 && !contactVisible) {
        bptr.acc += d;
        // 1 つずつが大きいので、間をあけて少なく
        const gap = grainR(mobile ? 0.13 : 0.15);
        if (bptr.acc > gap && !overArt(x, y) && !beads.inKeep(x, y, grainR(0.04))) {
          bptr.acc = 0;
          beads.add(x + (Math.random() - 0.5) * 10, y + window.scrollY + (Math.random() - 0.5) * 10, grainR(rnd(0.02, 0.04)), { vx: bptr.vx * 0.25, vy: bptr.vy * 0.25 });
        }
      }
    }
    bptr.moved = false;
    // スクロール：筆の代わりに、ときどき水の粒が紙に落ちて玉になる
    const speed = Math.abs(dy);
    if (speed > 2 && !contactVisible && !wiping) {
      brushAcc += speed / innerHeight;
      brush += speed / innerHeight;
      // 紙A の筆のにじみの粒と同じ大きさ（小 0.035〜0.06・ときどき大 0.08〜0.11）。
      // 1 画面ぶんのスクロールで 4〜5 個（試作23 で約 2 個から増やした）
      // 画の上に当たったら、画の外の紙の上で場所を探す（Works で数が減らないように）。見つからなければ次のフレームでもう一度
      if (brushAcc > brushGap) {
        const bx = 0.5 + 0.38 * Math.sin(brush * 1.7 + 0.6) * Math.cos(brush * 0.53);
        const by = dy > 0 ? 0.72 : 0.28;
        let px = (bx + (Math.random() - 0.5) * 0.14) * innerWidth, py = (by + (Math.random() - 0.5) * 0.1) * innerHeight;
        const R = grainR(0.11);
        const bad = (x, y) => overArt(x, y) || beads.inKeep(x, y, R);   // 画の上と、紙の切り替え・リンクの所は避ける
        for (let k = 0; k < 8 && bad(px, py); k++) {
          px = (0.06 + 0.88 * Math.random()) * innerWidth; py = (by + (Math.random() - 0.5) * 0.4) * innerHeight;
        }
        if (!bad(px, py)) {
          brushAcc = 0; brushGap = (mobile ? 0.21 : 0.26) + 0.12 * Math.random();   // 試作65：0.18〜0.28 → PC 0.26〜0.38（1 画面で 4〜5 個 → 3 個ほど）、スマホは少しだけ
          const b = beads.add(px, py + window.scrollY, grainR(Math.random() < 0.25 ? rnd(0.08, 0.11) : rnd(0.035, 0.06)));
          b.fromScroll = true;
          capScrollBeads();
        }
      }
    }
  }
  beads.avoid = artRect();
  beads.step(dt, window.scrollY, bptr.on ? bptr : null);
  if (!(tripping && trip && trip.ownBeads)) beads.render(window.scrollY);   // 試作61：水玉に入る間は tripFrame が同じコマの大きさで描く
}
const fpsEl = document.getElementById('fps');
if (params.has('debug')) fpsEl.hidden = false;   // 開発時だけ
const fps = { frames: 0, t0: performance.now(), value: 0 };
window.__fps = () => fps.value;
window.__water = water;
window.__beadsD = () => (beads ? beads.list.filter((b) => !b.die).map((b) => Math.round(b.r * 2)) : []);   // 確認用：今ある滴の直径（px）
window.__beadsObj = () => beads;   // 確認用：滴を置く（試作22 の比較スクショ）

function frame() {
  if (!active) return;
  const now = performance.now();
  fps.frames++;
  if (now - fps.t0 > 500) {
    fps.value = Math.round((fps.frames * 1000) / (now - fps.t0));
    fps.frames = 0; fps.t0 = now;
    if (!fpsEl.hidden) fpsEl.textContent = `${fps.value} fps · water ${water ? `${water.simW}×${water.simH}` : 'off'}`;
  }
  const y = window.scrollY;
  const dy = y - lastY;
  lastY = y;
  scrollVel += (Math.max(-1, Math.min(1, dy / 60)) - scrollVel) * 0.15;
  if (Math.abs(scrollVel) < 1e-3) scrollVel = 0;
  const tSec = now / 1000;
  const dt = Math.min((now - (frame.prev || now)) / 1000, 1 / 20);
  frame.prev = now;
  updateWorks();
  updateDrop(tSec, dt);
  stepBeads(dt, dy);

  if (water) {
    if (state.motion === 'on') {
      // スクロール速度 → 筆が紙をなぞる。止まれば水は増えず、乾いて止まる
      const speed = Math.abs(dy);
      const a = Math.min(speed / 28, 1);
      if (a > 0.03 && !contactVisible && !isB() && !wiping) {
        brush += speed / innerHeight;
        brushAcc += speed / innerHeight;
        // 一定の距離ごとに筆を置く：大小の滴が連なって、筆の跡になる
        const gap = 0.05 + 0.05 * Math.random();
        if (brushAcc > gap) {
          brushAcc = 0;
          const down = dy > 0;
          const bx = 0.5 + 0.36 * Math.sin(brush * 1.7 + 0.6) * Math.cos(brush * 0.53);
          const by = down ? 0.7 : 0.3;
          const jx = (Math.random() - 0.5) * 0.16;
          const jy = (Math.random() - 0.5) * 0.08;
          const big = Math.random() < 0.25;
          water.drop((bx + jx) * innerWidth, (by + jy) * innerHeight,
            (big ? 0.1 : 0.045) + 0.05 * a * Math.random(),
            0.7 + 0.7 * a,
            (0.1 + 0.26 * a) * (0.4 + Math.random() * 1.1));
        }
        if (Math.random() < 0.05 * a) {
          // 澄んだ水：乾きかけの所に落ちると、にじみの花（バックラン）になる
          water.drop(Math.random() * innerWidth, (0.2 + Math.random() * 0.6) * innerHeight, 0.03 + Math.random() * 0.03, 0.9, 0);
        }
      }
      // ポインタは補助：ほぼ澄んだ水
      if (pointer.moved) {
        const d = Math.hypot(pointer.x - pointer.px, pointer.y - pointer.py);
        // Say hello でもほかの場所と同じ藍の水（試作24：澄んだ水だけだと濡れた紙が暗くなるだけで灰色の帯に見えた）
        // 紙B の Say hello は水をはじくので、なでても紙は濡れない（滴が動くだけ）
        if (d > 3 && !isB()) water.drop(pointer.x, pointer.y, 0.014 + Math.min(d / 900, 0.02), 0.4, 0.03);
        pointer.px = pointer.x; pointer.py = pointer.y; pointer.moved = false;
      }
    }
    water.step(dy, y);
    water.render();
  }
}
gsap.ticker.add(frame);

let lastW = innerWidth, lastH = innerHeight;
let resizeLater = false;
addEventListener('resize', onResize);
function onResize() {
  if (!active) { resizeLater = true; return; }
  // スマホのアドレスバーの出入り程度では作り直さない（跡が消えるため）
  if (water && (innerWidth !== lastW || Math.abs(innerHeight - lastH) > 150)) {
    water.resize();
    lastW = innerWidth; lastH = innerHeight;
  }
  worksGL && worksGL.resize();
  if (beads) { beads.resize(); sceneHero(); }
  layoutDrop();
  ScrollTrigger.refresh();
}

// ---- 藍のにじみの幕：押した所から藍がにじんで画面を覆い、覆っている間に場面を替えて、乾くように薄れて現れる ----
// 試作26 から紙の切り替えに使う（ページ内のリンクは下の軽い動きに替えた）。紙A・紙B とも同じ藍の幕
let wipe = null;
let wiping = false;   // 幕・ページ内移動の間：スクロールを筆や滴に渡さない、重ねて押せない
function makeWipe() {
  if (!wipe) wipe = new InkWipe({ mobile });
  return wipe;
}
// 最初に押したときに止まらないよう、読み込みが落ち着いたらシェーダーを先に作っておく
function prepareWipe() {
  if (wipe || state.motion === 'off') return;
  makeWipe();
  wipe.start(0, 0);
  wipe.render(0, 0);
  wipe.hide();
}
function inkWipe(x, y, swap) {
  if (!wipe) makeWipe();
  wiping = true;
  lenis.stop();
  wipe.start(x, y);
  const o = { c: 0, d: 0 };
  const draw = () => wipe.render(o.c, o.d);
  const tl = gsap.timeline({
    onComplete: () => { wipe.hide(); wiping = false; lenis.start(); },
  });
  tl.to(o, { c: 1, duration: 0.6, ease: 'power2.out', onUpdate: draw })
    .call(swap)
    .to(o, { d: 1, duration: 0.7, ease: 'power1.inOut', onUpdate: draw }, '+=0.1');
}

// ---- ページ内のリンク：今の画面の文字がにじんで（ぼけて薄れて）消え、紙だけがなめらかに流れ、移った先の文字がにじみから現れる ----
// 試作26（案C）。幕で覆わず、1 秒前後で終わる。紙A・紙B とも同じ。
// ぼかすのは画面に見えている文字・画のかたまりだけ（ページ全体に filter をかけると重く、紙の乗算との重なりも変わるため）。
// 流れている間は main を見せない（途中の場面を通り過ぎるのを見せない）。スクロールは筆や滴に渡さない。
// これまでは Lenis がアンカーを受けておらず、ブラウザがそのまま一瞬で飛んでいた。ここで受ける。
// ハッシュは replaceState で書き換えるだけ（履歴を増やさないので、戻るでページ内を行き来しない）
const NAV_BLOCKS = '.hero > *, .intro > *, .works-pin > *, .record-head > *, .record-table, .contact-top > *, .contact-foot > *';
const NAV_BLUR = mobile ? 5 : 8;
const inView = () => [...document.querySelectorAll(NAV_BLOCKS)].filter((el) => {
  const r = el.getBoundingClientRect();
  return r.bottom > 0 && r.top < innerHeight && r.width > 0;
});
function navTo(target, hash) {
  wiping = true;
  const out = inView();
  const tl = gsap.timeline();
  tl.to(out, { opacity: 0, filter: `blur(${NAV_BLUR}px)`, duration: 0.3, ease: 'power1.in' })
    .call(() => {
      root.classList.add('nav-move');
      gsap.set(out, { clearProps: 'opacity,filter' });
      const y0 = window.scrollY;
      const dest = Math.min(target.getBoundingClientRect().top + y0, document.documentElement.scrollHeight - innerHeight);
      // 遠いほど少し長く（0.45〜0.65 秒）。紙の跡が流れて、移動したのが分かる
      const dur = 0.45 + 0.2 * Math.min(Math.abs(dest - y0) / (innerHeight * 6), 1);
      lenis.scrollTo(target, {
        duration: dur, force: true, lock: true,
        easing: (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
        onComplete: () => {
          ScrollTrigger.update();
          worksS = worksT;
          history.replaceState(history.state, '', hash);   // 試作54：swup の履歴の印は残す
          requestAnimationFrame(() => {
            const inn = inView();
            gsap.set(inn, { opacity: 0, filter: `blur(${NAV_BLUR}px)` });
            root.classList.remove('nav-move');
            gsap.to(inn, {
              opacity: 1, filter: 'blur(0px)', duration: 0.42, ease: 'power2.out', stagger: 0.03,
              clearProps: 'opacity,filter',
              onComplete: () => { wiping = false; },
            });
          });
        },
      });
    });
}
// 試作77：フッターの Index から Works・Client work・Top を外し（みずさん 12/11）、トップにページ内リンクがなくなったので、
// そのクリックを受ける処理は外した。navTo は About から戻るときの #付き（comeBack）で使う

// ---- 試作49：About へ。水（滴）に入り込む（three.js、src/other-side.js の drop） ----
// 紙B：画面に見えている滴のうち、大きめで中央に近いものに寄っていく（ページごと大きくなり、滴が画面の中央へ）。
//   滴の中には部屋が逆さまに小さく映っている。寄るほど像が大きくなり、焦点を越える所で一度ぼけて正立の部屋に入れ替わり、
//   滴の縁（屈折・光の輪）が画面の外へ抜けて、画面いっぱいの部屋（About の 1 画面目と同じ絵）になる。
// 紙A：試作53 から「にじんで溶ける」型（みずさん 12/10）。押した所から藍がにじんで広がり、濡れた所ほど紙が透けて部屋が見え、
//   そのにじみの中へ沈み込み（ページが大きくなる）、紙全体が溶けて部屋になる（other-side.js の inkMain）。戻るときは逆回しで、しみは残さない。
//   前（試作49〜52）：押した所の少し上に紙B と同じ滴が 1 滴落ちてきて、その滴に寄った。
// three.js は押す前（ポインタが乗った・フォーカス・タッチ）に遅延で読み込む。入りきった絵は小さな JPEG にして、次のページの最初の 1 枚に敷く。
// 戻るときは逆回し：部屋が縮んで滴に戻り、ページが元の大きさへ。紙A の滴はそのまま紙にしみる。
// 前の「板が振り向く」転換（試作45〜47）は tag proto47-panel-swing で戻せる。
let os = null, osP = null, osMod = null;
let tripping = false;
let trip = null;   // 入った滴（画面 px）と、そのときのスクロール・紙
// 試作53：短く（紙B 2.1 → 1.3 秒、紙A は落ちる時間込みで 3.0 → 1.7 秒）。見せ場（滴の縁が画面の外へ抜ける所）は残し、溜め（寄り始めの重さ）を削る
// 試作60：長さ・イージングは dive.js（DIVE）に。滴に寄る所から部屋が開くまでを 1 本の時間で描く（startDive）
const ZMAX = 4;   // ページが大きくなる最大の倍率（滴の中へ）
const sstep = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const lerp = (a, b, t) => a + (b - a) * t;
const tripEls = () => [document.querySelector('main'), document.getElementById('water'), beads && beads.canvas].filter(Boolean);
function loadOS() {
  if (!osP) {
    // 試作54：部屋は About と同じ 1 つ（shell.js）。About から入ってきたときは、もうできている
    osP = loadRoom({ mobile }).then((o) => {
      osMod = shell.roomMod;
      os = o;
      os.fx.reveal = 0;   // 見出しは About で現れる
      // シェーダーを先に作っておく（押したときに止まらないように）。部屋が見えている間（About から戻ってきた）は描かない
      if (!root.classList.contains('os-trip')) {
        os.drop({ cx: -1e4, cy: -1e4, r: 1, alpha: 0, rim: 0 });
        os.render();
      }
      return os;
    });
    osP.catch(() => {});
  }
  return osP;
}
// 紙B：画面に見えている滴から、大きめで中央に近いもの（大きな窓の滴＝直径 150px 超は正立なので除く）
function pickBead() {
  if (!isB() || !beads) return null;
  const W = innerWidth, H = innerHeight, D = Math.hypot(W, H);
  let best = null, bs = 0;
  for (const b of beads.list) {
    const R = b.r * Math.max(b.s, 0);
    if (b.die || b.eat || R < 9 || R > 75) continue;
    const y = b.y - window.scrollY;
    if (b.x - R < 0 || b.x + R > W || y - R < 0 || y + R > H) continue;
    const d = Math.hypot(b.x - W / 2, y - H / 2);
    const sc = R ** 0.8 / (1 + (d / (0.3 * D)) ** 2);
    if (sc > bs) { bs = sc; best = b; }
  }
  return best;
}
// 寄っていく：k 0 → 1（入りきる）。戻るときは同じ式で 1 → 0
// 試作60：ページの動き（tripDom）と滴の絵（tripFrame）を分けた。st：dive.js の diveState（机の画面への向き・水のゆらぎは dive.js が決める）
function tripDom(k) {
  const { x, y, r } = trip;
  const W = innerWidth, H = innerHeight;
  // 試作60：時間のイージングは dive.js が 1 本で持つので、ここは出だしから動く形に（前は sstep：押した直後がほとんど動かなかった）
  const q = (v) => { v = clamp01(v); return v * (2 - v); };
  const e = q(k / 0.8);                                      // 滴が画面の中央へ
  const cx = lerp(x, W / 2, e), cy = lerp(y, H / 2, e);
  const zoom = Math.pow(ZMAX, q(k / 0.9));
  const tf = k > 0 ? `translate(${(cx - x).toFixed(2)}px, ${(cy - y).toFixed(2)}px) scale(${zoom.toFixed(4)})` : '';
  for (const el of tripEls()) el.style.transform = tf;
  return { cx, cy, zoom };
}
function tripFrame(k, st) {
  const { r } = trip;
  const W = innerWidth, H = innerHeight;
  const { cx, cy, zoom } = tripDom(k);
  if (!os || trip.gl === false) return;   // 試作60：部屋（three.js）がまだ：ページだけ動かす（dive.js が水玉の中が見える手前で待つ）
  // 円：滴の大きさ（ページと一緒に大きくなる）から、縁が画面の隅の外へ抜けるまで広がる
  const corner = Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy));
  const rb = r * zoom, rEnd = Math.max(rb, corner / 0.57);
  const g = sstep(0.05, 1, k);   // 最初は滴の大きさのまま寄り、後半で縁が一気に画面の外へ
  const R = rb * Math.pow(rEnd / rb, Math.pow(g, 2.2));
  const V = osMod.ABOUT_VIEW;
  // 試作51：滴の中の部屋は、正立に替わるあたりから机の紙へ向き、紙に寄る（入りきった所で、さっきのページが机の紙だと分かる）
  if (!st) os.glance = sstep(0.3, 0.88, k);
  if (trip.plain) {
    // 試作62：水玉なしの短い切り替え。画面より大きな円（縁は画面の外）で、ページが寄るのに合わせて部屋がぼけたまま透けて現れる
    const a = sstep(0.12, 0.78, k);
    os.drop({ cx: W / 2, cy: H / 2, r: Math.hypot(W, H), sz: 1, m: 1, focus: 0, rim: 0, hl: 0, alpha: a,
      lod: lerp(V.lod + 2.5, V.lod, sstep(0.4, 1, k)), dim: V.dim, sat: V.sat });
    return;
  }
  if (trip.ink) {
    // 試作53：紙A は「にじんで溶ける」（滴の縁・光・逆さまの像はなし。押した所から藍がにじみ、濡れた所から部屋が透けて、そのまま部屋に）
    os.drop({
      cx, cy, r: R, ink: true, seed: trip.seed || 0,
      sz: Math.max(1, corner / R), m: 1, focus: 0, rim: 0, hl: 0,
      wet: sstep(0.12, 0.9, k),
      alpha: sstep(0, 0.08, k),
      lod: lerp(0.6, V.lod, sstep(0.3, 1, k)),
      dim: lerp(1, V.dim, sstep(0.3, 1, k)),
      sat: lerp(1, V.sat, sstep(0.3, 1, k)),
    });
    return;
  }
  // 試作61：別の球を重ねない。押した水玉（beads.js）そのものを、ページの拡大と合わせて部屋の円と同じ大きさ・同じ形に大きくし、
  //   部屋はその水玉の中に、奥からぼけてにじむように満ちてくる。形のいびつさは近づくにつれて少しずつ落ち着く。
  //   前（試作49〜60）は、水玉の上に「まん丸で部屋がくっきり映った球」を 0.2 秒で重ね、元の水玉は拡大されたまま後ろに残っていた
  const b = trip.b;
  let bead = null;
  if (b) {
    const Rl = b.r * Math.max(b.s, 0);
    b.round = 1 - 0.6 * sstep(0.15, 0.95, k);
    b.grow = Rl > 0.5 ? R / (Rl * zoom) : 1;
    b.sx *= 0.85; b.sy *= 0.85;
    const sl = Math.hypot(b.sx, b.sy);
    bead = {
      irr: b.irr * b.round * (0.35 + 0.65 * clamp01((Rl - 8) / 60)), seed: b.seed, w: b.w, ph: b.ph, ex: b.ex, ey: b.ey,
      dx: sl > 0.01 ? b.sx / sl : 1, dy: sl > 0.01 ? b.sy / sl : 0, ks: sl > 0.01 ? sl / (Rl + sl) : 0,
    };
    beads.render(window.scrollY);   // 同じコマの大きさで（frame() の描画は 1 コマ前の大きさになる）
    trip.ownBeads = true;
  }
  os.drop({
    cx, cy, r: R, bead,
    see: sstep(0.03, 0.82, k),
    edge: 1 - sstep(0.95, 1.15, (R * 0.86) / corner),
    sz: Math.max(1, corner / R),                            // 正立の部屋は、円が隅に届くまでは縮んで円に収まる
    // 試作53：Say hello の大きな滴（trip.big）は最初から正立の窓が映っているので、逆さま → 正立の入れ替わりと焦点のぼけはなし
    m: trip.big ? 1 : sstep(0.34, 0.6, k),                  // 逆さま → 正立
    focus: trip.big ? 0 : 3.4 * Math.exp(-(((k - 0.47) / 0.085) ** 2)),    // 焦点を越える所で一度ぼける
    down: 0.89 * (1 - sstep(0.04, 0.5, k)),                 // 小さな滴の像は窓より少し下を見ている（紙B の滴と同じ）
    invZoom: 1 + 2.6 * sstep(0.04, 0.47, k),                // 寄るほど逆さまの像が大きく
    rim: bead ? 0 : 1 - sstep(0.93, 1, k),
    hl: bead ? 0 : 1 - sstep(0.35, 0.75, k),
    alpha: bead ? 1 : sstep(0.01, 0.2, k),                  // 最初は下の滴（beads）がそのまま見えている
    lod: lerp(0.3, V.lod, sstep(0.5, 1, k)),
    dim: lerp(1, V.dim, sstep(0.3, 1, k)),
    sat: lerp(1, V.sat, sstep(0.3, 1, k)),
  });
}
function tripOrigin() {
  const main = document.querySelector('main');
  main.style.transform = '';
  if (beads && isB()) beads.freeze(artRect());   // 試作61：区画の位置は大きくする前のもの
  const m = main.getBoundingClientRect();
  main.style.transformOrigin = `${trip.x - m.left}px ${trip.y - m.top}px`;
  for (const el of tripEls()) if (el !== main) el.style.transformOrigin = `${trip.x}px ${trip.y}px`;
}
function tripReset() {
  for (const el of tripEls()) { el.style.transform = ''; el.style.transformOrigin = ''; }
  if (trip && trip.b) { trip.b.grow = 1; trip.b.round = 1; }
  if (trip) trip.ownBeads = false;
  if (beads) beads.thaw();
  root.classList.remove('os-trip', 'os-warm');
  tripping = false; wiping = false;
  lenis && lenis.start();
}
// 試作53：フッター（Index）の About は、近くの小さな滴ではなく Say hello の文字にかかっている大きな水玉（紙B の helloB）に寄って入る。
//   紙A にはこの水玉が出ていない（顔料のしみだけ）ので、Say hello の真ん中から、紙A の型（にじんで溶ける）で入る。
//   Say hello が画面に見えていなければ、ほかの入口と同じ（近くの滴）。
function helloTarget() {
  const r = word.getBoundingClientRect();
  if (r.bottom < 0 || r.top > innerHeight) return null;
  if (isB()) {
    if (!ensureDrop()) return null;
    if (!bead.landed) { bead.landed = true; bead.scale = 1; }
    updateDrop(0, 0);
    if (helloB.s < 0.5) return null;
    return { b: helloB };
  }
  const ct = contactTop.getBoundingClientRect();
  const rg = document.createRange(); rg.selectNodeContents(word);
  const tb = rg.getBoundingClientRect();
  const rr = Math.min(ct.height * (mobile ? 0.2 : 0.3), ct.width * (mobile ? 0.23 : 0.14));
  return { x: tb.left + tb.width / 2, y: tb.top + tb.height / 2, r: rr };
}
// 試作54：swup の animation:out（app.js）から呼ぶ。入りきったら終わり（ページの読み込みはしない。About は同じ部屋の続きから始まる）
async function goAbout(px, py, { hello = false, nav = false } = {}) {
  shell.fromTop = false;
  if (tripping || wiping) return;
  tripping = true; wiping = true;
  lenis && lenis.stop();
  const t0 = performance.now();
  // 試作60：押したらすぐ動き出す。部屋（three.js）・4K・机の画面の用意は動きながら。揃っていなければ、水玉の中が見えてくる手前で待つ（dive.js の hold）
  //   前：用意を待ってから動いていた（机の画面を GPU に載せる分などで、押してから 0.1〜0.35 秒止まっていた）
  const glP = Promise.race([loadOS().then((o) => Promise.race([Promise.all([o.ready, o.fontReady]), timeout(1.2)])).catch(() => {}), timeout(3)]);
  if (!ensureBeads()) { tripReset(); return; }
  const sc = window.scrollY;
  const ht = hello ? helloTarget() : null;
  if (!isB()) {
    // 試作53：紙A は滴を落とさず、押した所（フッターの About は Say hello の真ん中）から藍がにじんで溶ける
    const x = ht ? ht.x : px, y = ht ? ht.y : py;
    trip = { x, y, r: grainR(mobile ? 0.05 : 0.045), ink: true, seed: Math.random() * 10, scroll: sc, paper: state.paper, b: null };
  } else {
    // 紙B：フッターの About は Say hello の水玉、ほかは見えている滴のうち大きめで中央に近いもの
    // 試作62：右上の About は水玉を足さない（みずさん 12/11「水玉多いよね」）。画面にもう見えている水玉（Say hello の水玉も含む）に入り、
    //   見えている水玉がなければ、水玉なしの短い切り替え（ページが寄りながら部屋が透けて現れる。trip.plain）
    let b = ht && ht.b ? ht.b : pickBead();
    if (!b && nav) { const h = helloTarget(); if (h && h.b) b = h.b; }
    if (!b && nav) {
      trip = { x: px, y: py, r: 1, plain: true, scroll: sc, paper: state.paper, b: null };
    } else if (!b) {
      // 見えている滴がない：押した所の少し上に 1 滴
      const r = grainR(mobile ? 0.045 : 0.04);
      const x = Math.min(innerWidth - r * 2, Math.max(r * 2, px)), y = Math.min(innerHeight - r * 2, Math.max(r * 2, py - r * 2.2));
      b = beads.add(x, y + sc, r, { land: false, pin: true });
      b.pin = false; b.s = 0.25; b.sv = 7; await new Promise((res) => gsap.delayedCall(0.3, res));
    }
    if (b) {
      b.pin = true; b.vx = b.vy = 0;   // 寄っている間は転がらない・乾かない
      const big = b === helloB;        // Say hello の水玉（Say hello から・右上の About から）
      trip = { x: b.x, y: b.y - sc, r: b.r * Math.max(b.s, 0.3), fall: false, big, hello: big, scroll: sc, paper: state.paper, b };
    }
  }
  trip.gl = false;
  tripOrigin();
  root.classList.add('os-trip');
  let desk = false;
  const tr = trip;
  const dv = startDive(1, {
    ink: !!trip.ink,
    drawDrop: (u, st) => tripFrame(st.k, st),
    // 部屋がまだ：ページが少し動き出す所まで。机の画面がまだ：滴の中の部屋が机の画面へ向き始める手前まで
    hold: (u) => (!tr.gl && u > DIVE.surf * 0.06) || (!desk && u > DIVE.surf * 0.28),
  });
  glP.then(async () => {
    if (trip !== tr) return;
    if (!os) { dv.stop(); return; }
    // About で動かした部屋を、入りきった所の向き・見え方に戻す
    os.look = { yaw: 0, pitch: 0 }; os.fx.reveal = 0; os.fx.titleAlpha = 0.94; os.setK();
    osMod.prefetchHi(mobile);   // About で差し替える高解像度の部屋を、ここから読み始める
    // 試作51：入りきった所で机の紙に寄るので、4K が届いていれば先に差し替える（届いていなければ 2K のまま。途中で差し替えない）
    if (osMod.hiReady(osMod.ROOM.hi4k)) await os.useHi(osMod.ROOM.hi4k);
    loadLog.tripLoad = performance.now() - t0;
    os.resize();
    tr.gl = true;
    await setDesk(tr);
    desk = true;
  });
  // 部屋が画面を覆って、ほぼ開いた所で About に差し替える（残りの「部屋が開いて前へ進む」は About に入ってからも dive.js が描き続ける）
  await dv.swap;
  if (!os || trip !== tr) { tripReset(); return; }
  loadLog.trip = performance.now() - t0;
  shell.fromTop = true;
  // 試作54：About へは同じページのまま入るので、入りきった絵（pf-shot）や「入ってきた」印（pf-in）は渡さない。
  //   道すじ（pf-trip、小さな JSON）だけは、About を再読み込み・別タブで開いたときの机の画面のために残す
  shell.tripLog = { tripLoad: Math.round(loadLog.tripLoad || 0), trip: Math.round(loadLog.trip), dive: dv.log };
  try {
    const { b: _b, gl: _g, ...keep } = trip;
    sessionStorage.setItem('pf-trip', JSON.stringify({ ...keep, y: trip.y + sc, t: Date.now() }));
    sessionStorage.removeItem('pf-back');
  } catch { /* 覚えられなくても行ける */ }
}
// 試作51：机の紙に、今見ているページと入り込む滴を載せる（画が届くまで最大 0.5 秒待つ。届かなければ紙は白いまま）
function setDesk(t) {
  const p = deskPage({ paper: t.paper, dev: mobile ? 'sp' : 'pc', trip: { x: t.x, y: t.y + t.scroll, r: t.r, scroll: t.scroll, paper: t.paper } })
    .then((d) => os.setPage(d).then(() => { loadLog.deskTile = d.tile; }))   // 試作55：載せ切るまで待つ（何コマかに分けて載せる）
    .catch(() => {});
  return Promise.race([p, timeout(0.5)]);
}
// About から戻る：入りきった絵から逆回しで、部屋が縮んで滴に戻り、ページが元の大きさへ
// 試作60：About の戻る（about.js の leave）が dive.js の戻りをもう始めていれば、その続き（水玉の所）をここで描く。
//   始まっていなければ（開き直して戻ってきた・bfcache）ここから始める
function comeBack(hash) {
  return new Promise((res) => {
    os.resize();
    tripOrigin();
    root.classList.add('os-trip');
    root.classList.remove('room-back');
    trip.gl = true;
    const dv = shell.dive && shell.dive.dir < 0 ? shell.dive : startDive(-1);
    dv.ink = !!trip.ink;
    dv.hold = null;
    dv.drawDrop = (u, st) => tripFrame(st.k, st);
    window.__backLog = dv.log;
    dv.done.then(() => {
      // 紙B：滴はまた転がれるように（Say hello の滴はもともと止めてある）。紙A はにじみが引いて何も残らない（試作53）
      const b = trip.b;
      if (b && !trip.hello) b.pin = false;
      tripReset();
      try { sessionStorage.removeItem('pf-back'); } catch { /* */ }
      const target = hash && document.getElementById(hash.slice(1));
      if (target && lenis && state.motion === 'on') navTo(target, hash);
      else if (target) target.scrollIntoView();
      res();
    });
  });
}
// About から渡された「戻ってきた」印。古いもの（About を出てから時間がたった・別の道で来た）は使わない（試作46）
const BACK_AGE = 20000;
function readBack() {
  try {
    const raw = sessionStorage.getItem('pf-back');
    if (!raw) return null;
    const b = JSON.parse(raw);
    sessionStorage.removeItem('pf-back');
    if (!b.t || Date.now() - b.t > BACK_AGE) return null;
    // ブラウザの「戻る」で渡された印は、このページが履歴で戻って開かれたときだけ
    const nav = performance.getEntriesByType('navigation')[0];
    if (b.hide && nav && nav.type !== 'back_forward') return null;
    const t = JSON.parse(sessionStorage.getItem('pf-trip') || 'null');
    return { hash: b.hash || '', trip: t };
  } catch { return null; }
}
// ページを開き直して戻ってきたとき（bfcache に残っていなかった）：前のスクロールの所に滴を置き直し、そこへ縮んで戻る
async function loadBack(back) {
  document.getElementById('loader').remove();
  markSeen();
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  await Promise.race([Promise.all([prep.ready, loadOS().then((o) => Promise.all([o.ready, o.fontReady]))]).catch(() => {}), timeout(3)]);
  root.classList.remove('loading');
  document.querySelector('.hero-title .ink-fill').style.setProperty('--r', '200%');
  if (!os) { root.classList.remove('room-back', 'os-trip'); reveal(0); intro(0); return; }
  const t = back.trip;
  const maxY = document.documentElement.scrollHeight - innerHeight;
  // 道すじが分からない（紙を替えた・覚えていない）：About の導線（3 文の下）の所へ戻る
  let sc;
  if (t && t.paper === state.paper) sc = t.scroll;
  else if (!t) sc = 0;   // About を直接開いてから戻る：トップの 1 画面目へ（試作46）
  else { const a = document.querySelector('.intro-more').getBoundingClientRect(); sc = a.top + window.scrollY - innerHeight * 0.55; }
  sc = Math.max(0, Math.min(maxY, sc));
  window.scrollTo(0, sc);
  lenis && lenis.scrollTo(sc, { immediate: true, force: true });
  ScrollTrigger.refresh();
  ScrollTrigger.update();
  worksS = worksT;
  tripping = true; wiping = true;
  lenis && lenis.stop();
  if (!ensureBeads()) { tripReset(); root.classList.remove('room-back'); reveal(0); intro(0); return; }
  if (isB()) beads.sceneK = 1;
  // 入った滴を置き直す（道すじが分からないときは、About の導線の少し上・1 画面目なら画面の右寄り）
  let x, y, r;
  if (t && t.paper === state.paper && t.r) { x = t.x; y = t.y - sc; r = t.r; }
  else if (t) { const a = document.querySelector('.intro-more').getBoundingClientRect(); r = grainR(0.04); x = a.left + r * 2; y = a.top - r * 2.4; }
  else { r = grainR(0.04); x = innerWidth * 0.66; y = innerHeight * 0.58; }
  // 試作53：フッターの About から Say hello の水玉に入っていたときは、紙B はその水玉に戻る
  const hb = t && t.paper === state.paper && t.hello ? helloTarget() : null;
  if (!isB()) {
    // 紙A：にじみから部屋が引いていく（滴は置かない）
    trip = { x, y, r: t && t.ink ? t.r : grainR(mobile ? 0.05 : 0.045), ink: true, seed: (t && t.seed) || 0, scroll: sc, paper: state.paper, b: null };
  } else {
    let b = null;
    if (hb && hb.b) { b = hb.b; x = b.x; y = b.y - sc; r = b.r * Math.max(b.s, 0.3); }
    else if (t && t.plain) { /* 試作62：水玉なしで入ってきた：水玉は置かずに戻る */ }
    else { b = beads.add(x, y + sc, r, { land: false, pin: true }); if (t && t.big) b.irr = 0.09; }
    trip = b ? { x, y, r, fall: false, big: !!(t && t.paper === state.paper && t.big), hello: !!(hb && hb.b), scroll: sc, paper: state.paper, b }
      : { x, y, r: 1, plain: true, scroll: sc, paper: state.paper, b: null };
  }
  await setDesk(trip);
  reveal(0);
  // 試作53：部屋の絵で画面を覆ったまま、ページを等倍で一度描かせておく（縮んでページが見えてくる最後のコマで、
  //   作品の画が初めて GPU でデコード・描画されて 150〜200ms 止まっていた）。下の「3 コマなめらか」を待つ間に済む
  if (os) {
    os.resize(); tripOrigin(); root.classList.add('os-trip'); tripDom(1);
    for (const el of tripEls()) el.style.transform = '';
  }
  // 開き直した直後は、まだ画像や WebGL の準備でコマが詰まる。続けて 3 コマなめらかに描けてから逆回しを始める（最大 1.5 秒待つ。試作46）
  await smoothFrames(1500);
  await comeBack(back.hash);
}
function smoothFrames(max) {
  return new Promise((res) => {
    let prev = 0, ok = 0;
    const until = performance.now() + max;
    const f = (now) => {
      if (prev) ok = now - prev < 34 ? ok + 1 : 0;
      prev = now;
      if (ok >= 3 || now > until) res(); else requestAnimationFrame(f);
    };
    requestAnimationFrame(f);
  });
}
// 戻る（ブラウザの「戻る」や About の Top）で、入りきったままのページが bfcache から戻ってきたとき
addEventListener('pageshow', (e) => {
  if (!e.persisted || !tripping || !trip || !os) return;
  let hash = '';
  try { hash = JSON.parse(sessionStorage.getItem('pf-back') || '{}').hash || ''; sessionStorage.removeItem('pf-back'); } catch { /* */ }
  root.classList.remove('room-back');
  comeBack(hash);
});
// 押す前に、three.js と部屋の画、About のページを先に用意しておく
function warmOS() {
  if (state.motion === 'off') return;
  prepareRoom().then((o) => o && osMod && osMod.hiImage(osMod.ROOM.hi4k).catch(() => {})).catch(() => {});
  ensureBeads();   // 紙A でも、落ちてくる滴（beads.js）を先に用意
  deskWarm({ paper: state.paper, dev: mobile ? 'sp' : 'pc', scroll: window.scrollY });   // 試作60：机の画面の画も先に展開
  preloadAbout();
}
// 試作54：About のページ（HTML）は swup の preload で先に読んでおく（前は <link rel="prefetch">）
function preloadAbout() {
  if (!shell.swup || !shell.swup.preload) return;
  // 試作55：About の文字の字体（Web フォントは文字ごとに分かれて届く）も、トップにいる間に読んでおく。
  //   About に入ってから届くと、そのたびに About と取ってあるトップの文字を全部組み直し、1 回目の転換で 40〜60ms 止まっていた
  shell.swup.preload('/about/').then((pg) => {
    if (!pg || !pg.html || !document.fonts) return;
    const d = new DOMParser().parseFromString(pg.html, 'text/html');
    const text = [...new Set(((d.querySelector('#swup') || d.body).textContent + d.title).replace(/\s+/g, ''))].join('');
    const fonts = ['400 13px "Noto Sans JP"', '500 15px "Noto Sans JP"', '500 11px "Inter Tight"', '400 13px "Inter Tight"'].map((f) => document.fonts.load(f, text).catch(() => {}));
    // About の文字を見えない所で一度組んでおく（和文の組み方の結果はブラウザが覚えておくので、About に入った最初のコマで組まずに済む。
    //   1 回目だけ About に入る所で 30〜50ms のレイアウトが 2 回出ていた）
    const sw = d.querySelector('#swup');
    if (!sw) return;
    sw.querySelectorAll('[id]').forEach((el) => el.removeAttribute('id'));
    Promise.all(fonts).then(() => {
      const idle = window.requestIdleCallback || ((f) => setTimeout(f, 50));
      idle(() => {
        if (!active || root.classList.contains('os-trip')) return;
        const w = document.createElement('div');
        w.className = 'about-warm';
        w.setAttribute('aria-hidden', 'true'); w.inert = true;
        w.append(...sw.childNodes);
        document.body.appendChild(w);
        void w.offsetHeight;
        idle(() => w.remove());
      });
    });
  }).catch(() => {});
}
// 確認用（?debug）：途中のコマを止めて見る・遅回し（?slow=4 で 1/4 の速さ。About へも持ち越す）
{
  let slow = +params.get('slow') || 0;
  try { if (slow) sessionStorage.setItem('pf-slow', String(slow)); else if (params.has('debug')) sessionStorage.removeItem('pf-slow'); } catch { /* */ }
  if (slow > 1) gsap.globalTimeline.timeScale(1 / slow);
  if (params.has('debug')) {
    window.__trip = {
      // 滴を選んで（紙A は x, y に 1 滴置いて）止めた絵を描けるようにする
      async setup(x = innerWidth * 0.6, y = innerHeight * 0.55) {
        await loadOS(); await Promise.all([os.ready, os.fontReady]); ensureBeads(); lenis && lenis.stop(); os.resize();
        const sc = window.scrollY;
        if (!isB()) trip = { x, y, r: grainR(mobile ? 0.05 : 0.045), ink: true, seed: 3, scroll: sc, paper: state.paper, b: null };
        else {
          let b = pickBead();
          if (!b) b = beads.add(x, y + sc, grainR(mobile ? 0.045 : 0.04), { land: false, pin: true });
          b.pin = true;
          trip = { x: b.x, y: b.y - sc, r: b.r * Math.max(b.s, 0.3), fall: false, scroll: sc, paper: state.paper, b };
        }
        await setDesk(trip);
        tripOrigin(); root.classList.add('os-trip');
        return { x: trip.x, y: trip.y, r: trip.r };
      },
      frame(k) { tripFrame(k); },
      full() { os.render(); },
      reset() { tripReset(); },
    };
  }
}
// 試作60：ページを大きくする層（will-change: transform）も、押す前に作っておく。押した直後に作ると、ページ全体を描き直す分
//   （GPU で 0.15 秒ほど）が転換の最初のコマに出ていた。離れたら外す（層にすると文字の描き方が少し変わるので、ずっとは付けない）
function warmLayer(on) {
  if (state.motion === 'off') return;
  if (on) root.classList.add('os-warm');
  else if (!tripping) root.classList.remove('os-warm');
}
document.querySelectorAll('a[data-room]').forEach((a) => {
  ['pointerenter', 'focus', 'touchstart'].forEach((t) => a.addEventListener(t, (e) => { warmOS(e); warmLayer(true); }, { passive: true }));
  ['pointerleave', 'blur'].forEach((t) => a.addEventListener(t, () => warmLayer(false), { passive: true }));
});

// ---- 試作54：swup（app.js）とのつなぎ。押したリンクは swup が受け、ここは転換を描くだけ ----
// About へ出ていく：押した所（マウス・タッチ）、キーボードは文字の左の少し上、ブラウザの「進む」は画面の真ん中あたりから
function leave(visit) {
  if (state.motion === 'off' || !lenis) return Promise.resolve();
  const el = visit.trigger.el, ev = visit.trigger.event;
  let x = innerWidth * 0.5, y = innerHeight * 0.55;
  if (ev && ev.type === 'click' && ev.detail) { x = ev.clientX; y = ev.clientY; }
  else if (el) { const r = el.getBoundingClientRect(); x = r.left + 12; y = r.top; }
  return goAbout(x, y, { hello: !!(el && el.closest('.contact-foot')), nav: !!(el && el.closest('.top-about')) });
}
// About にいる間：トップの #swup は外して取っておく。描くのを止め、Lenis は捨て、ScrollTrigger は止める
function suspend() {
  active = false;
  if (lenis) { lenis.destroy(); lenis = null; window.__lenis = null; }
  // 試作55：ScrollTrigger の見張り（scroll・wheel）ごと止める。止めないと、About でスクロールを動かすたびに
  //   取ってあるトップの位置を測り直し、スマホ（CPU 4 倍遅く）で About に入る所が 100ms ほど止まっていた
  ScrollTrigger.disable(false);
  frame.prev = 0;
}
// トップへ戻ってきた：取っておいた #swup が戻ったところ。入った所のスクロールに戻し、そこから逆回し
function resume(visit, { hash = '', animate = true } = {}) {
  active = true;
  // ScrollTrigger の位置は、ページを等倍に戻してから測り直す（入りきったままだと 4 倍に大きくなっている）
  for (const el of tripEls()) el.style.transform = '';
  ScrollTrigger.enable();
  ScrollTrigger.getAll().forEach((t) => t.enable(false, false));
  setMotion();
  if (resizeLater) { resizeLater = false; onResize(); }
  const sc = trip ? Math.max(0, Math.min(document.documentElement.scrollHeight - innerHeight, trip.scroll)) : 0;
  window.scrollTo(0, sc);
  lenis && lenis.scrollTo(sc, { immediate: true, force: true });
  ScrollTrigger.refresh();
  ScrollTrigger.update();
  worksS = worksT;
  lastY = window.scrollY;
  pointer.moved = false;
  if (tripping && trip && os && animate) {
    lenis && lenis.stop();
    // 部屋の絵で覆ったまま、戻したページを等倍で一度描かせてから逆回し（戻した直後の最初のコマで、外していた canvas と画の
    //   描き直しが重なって 130〜150ms 止まっていた）
    os.resize(); tripOrigin(); root.classList.add('os-trip'); tripDom(1);
    for (const el of tripEls()) el.style.transform = '';
    if (shell.dive && shell.dive.dir < 0) shell.dive.drawDrop = null;
    smoothFrames(600).then(() => {
      if (!active) return;
      // 待つ間に、戻したページの組み直しでスクロールが少しずれることがある（PC で 27px）。入った所に合わせ直してから
      if (Math.abs(window.scrollY - sc) > 1) { window.scrollTo(0, sc); lenis && lenis.scrollTo(sc, { immediate: true, force: true }); ScrollTrigger.update(); }
      comeBack(hash);
    });
    return;
  }
  // 転換なし（Safari のスワイプで戻る など）：そのまま元のページに
  if (shell.dive) shell.dive.stop();
  if (tripping) { if (trip && trip.b && !trip.hello) trip.b.pin = false; tripReset(); }
  root.classList.remove('os-trip');
  const target = hash && document.getElementById(hash.slice(1));
  if (target) target.scrollIntoView();
}
register('top', { leave, suspend, resume });

// ---- ローディング：紙に 1 滴落ちて、にじみの中からページが現れる ----
// 最初の画面と Works に要るもの（Web フォント・作品画像・WebGL のテクスチャとシェーダー）が揃うまで待つ。
// 速いときも 1 滴が落ちてにじむまでは見せ切り、遅いときは、にじみが準備の進みに合わせてゆっくり外へ広がり続ける。
// 上限（LOAD_MAX）を超えたら待たずにページを出し、遅れている作品の画は枠の中で静かに待ってから、ふわっと現れる。
// 2 回目以降（同じタブ）で準備がすぐ済めば、滴を省いて短く
// 12/11：ローディングは、そのタブで最初に開いたときは必ず見せる（前は一度見たブラウザでは 2 回目から短い版だった）。
//   見せる長さは最低 LOAD_MIN 秒、上限 LOAD_MAX 秒（前は 10 秒。three.js を待たなくなったので短く）
const LOAD_MAX = 6;  // 秒（ページを開いてから）
const LOAD_MIN = 1.2;
const loadLog = { t0: performance.now() };
window.__load = loadLog;
// 「見た」はタブの中だけ覚える（同じタブでの再読み込み・戻ってきたときは短く。新しく開いたときはまた見せる）
function seen() { try { return sessionStorage.getItem('pf-seen') === '1'; } catch { return false; } }
function markSeen() { try { sessionStorage.setItem('pf-seen', '1'); } catch { /* なくてよい */ } }
function reveal(fade) {
  root.classList.remove('loading');
  // 滴の中に映す見出しを、字体が揃って並びが決まってから描き直す（読み込み中の仮の字体のままだと位置がずれる）
  // 12/11：字体がもう揃っていれば 1 回だけ（前は揃っていても 2 回描いていた）
  if (beads) { sceneHero(); if (document.fonts.status !== 'loaded') document.fonts.ready.then(() => beads && sceneHero()); }
  loadLog.reveal = performance.now();
  loadLog.imgs = imgs.filter((i) => i.complete && i.naturalWidth).length;
  loadLog.fonts = document.fonts.status;
  if (!wipe) setTimeout(() => (window.requestIdleCallback || setTimeout)(prepareWipe), 2500);
  prepareRoomSoon();
  const m = document.querySelector('main');
  // 紙B：滴の中に映る見出しも、ページと一緒に現れる
  if (beads) { if (fade > 0) gsap.to(beads, { sceneK: 1, duration: fade, ease: 'power2.out' }); else beads.sceneK = 1; }
  if (fade > 0) gsap.fromTo(m, { opacity: 0 }, { opacity: 1, duration: fade, ease: 'power2.out', clearProps: 'opacity' });
  lenis && lenis.start();
  ScrollTrigger.refresh();
  layoutDrop();
}

// 準備の数え方：フォント 2・作品画像 1 枚ずつ・GPU の準備 1。終わった重みの割合が進み
const prep = { done: 0, total: 0, ready: null };
{
  const tasks = [];
  const add = (w, pr) => {
    prep.total += w;
    tasks.push(Promise.resolve(pr).catch(() => {}).then(() => { prep.done += w; }));
  };
  // フォントの CSS（表示を止めないよう後から読む）が届いてから、見出しと本文の字体を読み込み切る
  const css = document.getElementById('fonts-css');
  const cssReady = !css || css.media === 'all' ? Promise.resolve() : new Promise((res) => {
    css.addEventListener('load', res, { once: true });
    css.addEventListener('error', res, { once: true });
  });
  add(2, cssReady.then(() => Promise.all([
    document.fonts.load('500 1em "Inter Tight"', 'Portfolio Developer'),
    document.fonts.load('400 1em "Noto Sans JP"', document.querySelector('.intro-text').textContent),
    document.fonts.load('500 1em "Noto Sans JP"', '人口のかたち'),
  ])).then(() => document.fonts.ready));
  // 紙B：水滴に映る部屋（HDRI から作った小さな環境マップ、28KB）
  // 試作52：About への転換に要るものも、ここで用意しておく（押したときに読み込み待ち・カクつき・ぼやけ→くっきりが出ないように）
  //   滴の映り込み（その時間帯の 512）、three.js のチャンクと部屋の 2K、机の画面のページの画、シェーダーを一度描いて温める。
  //   8K（PC の About 用）はここでは待たず、トップが出たあとに裏で読む（prepareRoomLater）
  add(1, envImage());
  if (state.motion !== 'off') {
    // 12/11（表示の速さ）：three.js の部屋・机の画面・シェーダーを温めるのは、ローディングでは待たない（prepareRoom）。
    //   ローディングの間に three.js（500KB）の初期化と一度描く分がメインスレッドを数秒ふさぎ、最初の画面が出るのが遅れていた
    // 紙A でも、転換で落ちてくる滴（beads.js の WebGL）を先に作る（押す直前に作ると、シェーダーの用意で 0.4 秒ほど止まっていた）
    add(1, Promise.all(tasks.slice()).then(() => new Promise((res) => requestAnimationFrame(() => { ensureBeads(); res(); }))));
  }
  const imgReady = imgs.map((img) => {
    const pr = (img.complete && img.naturalWidth ? Promise.resolve() : new Promise((res) => {
      img.addEventListener('load', res, { once: true });
      img.addEventListener('error', res, { once: true });
    })).then(() => img.decode && img.decode()).catch(() => {});
    add(1, pr);
    return pr;
  });
  // 画が揃ったら、作品どうしの切り替えを一度ずつ見えない所で描いて、テクスチャを GPU に載せ切る。
  // ページ内移動の幕のシェーダーもここで先に作る
  add(1, Promise.all(imgReady).then(() => new Promise((res) => requestAnimationFrame(() => {
    if (worksGL) {
      for (let k = 0; k < WORKS.length - 1; k++) worksGL.render(k, 0.5, 0, FROM, 0);
      worksGL.dirty = true;
      worksGL.render(0, 0, 0, FROM, 0);
    }
    try { prepareWipe(); } catch { /* 幕はあとで作る */ }
    res();
  }))));
  prep.ready = Promise.all(tasks).then(() => { loadLog.ready = performance.now(); });
  // 上限を超えて出したあとに画が届いたとき：枠の中でふわっと現れる
  Promise.all(imgReady).then(() => frameEl.classList.remove('wait'));
}
const progress = () => (prep.total ? prep.done / prep.total : 1);
// 12/11：About への転換に要るもの（three.js と部屋の 2K、机の画面のページの画、シェーダーを一度描いて温める）。
//   前はローディングの中で待っていた。トップが出たあと、押す気配（ポインタ・タッチ・スクロール・キー）か、出てから 2.5 秒（見出しが染まり終わる頃）経ったら始める。
//   押すのが先なら goAbout が loadOS を待つ（試作60 の hold）。About の入口に乗せたときは warmOS も同じものを呼ぶ
let roomPrepP = null;
function prepareRoom() {
  if (state.motion === 'off') return Promise.resolve(null);
  if (!roomPrepP) {
    const osPrep = loadOS().then((o) => Promise.all([o.ready, o.fontReady]).then(() => o));
    // 試作53：4K を GPU に載せるのは、さらにあと（prepareRoomLater）
    const page = deskPage({ paper: state.paper, dev: mobile ? 'sp' : 'pc', trip: null }).then((d) => osPrep.then((o) => (tripping ? null : o.setPage(d))));
    roomPrepP = Promise.all([osPrep, page]).then(([o]) => new Promise((res) => requestAnimationFrame(() => {
      // 4K・机の紙・入りきった所（机の紙を見ている）の絵を、見えない所で一度ずつ描く
      // 試作54：About から戻ってきた（部屋が見えている）ときは描かない（About でもう使っている）
      if (root.classList.contains('os-trip') || tripping) { res(o); return; }
      o.glance = 1;
      o.drop({ cx: -1e4, cy: -1e4, r: 1, alpha: 0, rim: 0 });
      o.render();
      o.glance = 0;
      o.drop({ cx: -1e4, cy: -1e4, r: 1, alpha: 0, rim: 0 });
      loadLog.osWarm = performance.now();
      res(o);
    })));
    roomPrepP.catch(() => {});
  }
  return roomPrepP;
}
let roomSoon = false;
function prepareRoomSoon() {
  if (state.motion === 'off' || roomSoon) return;
  roomSoon = true;
  const evs = ['pointermove', 'pointerdown', 'touchstart', 'wheel', 'keydown', 'scroll'];
  let t = 0;
  const go = () => {
    clearTimeout(t);
    evs.forEach((e) => removeEventListener(e, go, true));
    const idle = window.requestIdleCallback || ((f) => setTimeout(f, 50));
    idle(() => prepareRoom().then(prepareRoomLater), { timeout: 600 });
  };
  evs.forEach((e) => addEventListener(e, go, { capture: true, passive: true }));
  t = setTimeout(go, 2500);
}
// 試作52：トップが出たあと、裏で About の 8K（PC）と、選んでいる紙の机のページの画を全部読んでおく
function prepareRoomLater() {
  if (state.motion === 'off') return;
  const idle = window.requestIdleCallback || ((f) => setTimeout(f, 200));
  setTimeout(() => idle(() => {
    loadOS().then((o) => {
      // 試作53：4K を GPU に載せ切る（押したときにまだなら 2K のまま入る。goAbout）
      o.useHi(osMod.ROOM.hi4k).then(() => requestAnimationFrame(() => { if (!tripping && active && !root.classList.contains('os-trip')) { o.glance = 1; o.drop({ cx: -1e4, cy: -1e4, r: 1, alpha: 0, rim: 0 }); o.glance = 0; } })).catch(() => {});
      osMod.prefetchHi(mobile);
      const dev = mobile ? 'sp' : 'pc', n = DESK_TILES[dev][`n_${state.paper}`];
      for (let i = 0; i < n; i++) { const im = new Image(); im.src = `${import.meta.env.BASE_URL}desk53/${state.paper}-${dev}-${String(i).padStart(2, '0')}.webp`; }
    }).catch(() => {});
    preloadAbout();
  }), 1200);
}
const timeout = (sec) => new Promise((res) => setTimeout(() => res('timeout'), sec * 1000));

// 紙B で待っている間：まわりに小さな水の粒が落ちて、真ん中の滴へ転がって行ってはくっつき、少しずつ育つ（にじまない）
function beadsWhileWaiting(cx, cy, r) {
  let k = 0;
  const tick = () => {
    const ang = Math.random() * Math.PI * 2;
    const reach = (0.12 + 0.18 * progress() + 0.1 * Math.min(k / 20, 1)) * Math.max(r.width, innerWidth * 0.6);
    const x = cx + Math.cos(ang) * reach, y = cy + Math.sin(ang) * reach * 0.45;
    const sp = 180 + Math.random() * 120;
    beads.add(x, y + window.scrollY, grainR(rnd(0.015, 0.03)), { vx: -Math.cos(ang) * sp, vy: -Math.sin(ang) * sp * 0.45 });
    k++;
  };
  const id = setInterval(tick, 520);
  return () => clearInterval(id);
}

// 待っている間：着地したにじみが、準備の進みに合わせて外へ少しずつ広がる（数字は出さない）
function bloomWhileWaiting(cx, cy, r) {
  if (isB() && beads) return beadsWhileWaiting(cx, cy, r);
  const shown = { p: 0 };
  let k = 0;
  const tick = () => {
    shown.p += (progress() - shown.p) * 0.25;
    const ang = Math.random() * Math.PI * 2;
    const reach = 0.1 + 0.35 * shown.p + 0.3 * Math.min(k / 25, 1);   // 進むほど遠くへ。進みが止まっていても、時間とともに少しずつ外へ
    const d = reach * (0.7 + Math.random() * 0.45);
    const x = cx + Math.cos(ang) * r.width * d * 0.6;
    const y = cy + Math.sin(ang) * Math.max(r.height, innerHeight * 0.18) * d * 0.9;
    water.drop(x, y, 0.05 + Math.random() * 0.05, 1.1, 0.1 + Math.random() * 0.12);
    // ときどき澄んだ水：顔料が押し出されて、にじみの花
    if (k % 5 === 4) water.drop(cx + (Math.random() - 0.5) * r.width * 0.2, cy + (Math.random() - 0.5) * r.height * 0.3, 0.04, 1.1, 0);
    k++;
  };
  const id = setInterval(tick, 320);
  return () => clearInterval(id);
}

async function load() {
  // About から戻ってきた（試作45）：ローディングは出さず、About で見ていた所から振り向いてページの板に戻る
  // 試作54：swup で About から入ってきた（トップはまだ作っていなかった）：部屋から逆回しで戻る。印は app.js が渡す（sessionStorage は使わない）
  let back = null;
  if (shell.back) {
    const sb = shell.back;
    shell.back = null;
    let t = null;
    try { t = JSON.parse(sessionStorage.getItem('pf-trip') || 'null'); } catch { /* */ }
    if (sb.plain) {
      // 転換なしで入ってきた：ローディングは出さず、そのまま出す
      document.getElementById('loader').remove();
      markSeen();
      await Promise.race([prep.ready, timeout(3)]);
      document.querySelector('.hero-title .ink-fill').style.setProperty('--r', '200%');
      reveal(0); intro(0);
      const target = sb.hash && document.getElementById(sb.hash.slice(1));
      if (target) target.scrollIntoView();
      return;
    }
    back = { hash: sb.hash || '', trip: t };
  } else back = readBack();
  if (back) { await loadBack(back); return; }
  root.classList.remove('room-back');   // 印が古かった（head の小さなスクリプトだけが見た）とき
  const loaderEl = document.getElementById('loader');
  const dot = document.getElementById('loader-drop');
  const bead = document.getElementById('loader-bead');   // JS が届くまでの、筆先にふくらむ 1 滴（index.html の小さなスクリプトで置く）
  // 12/11：筆先の滴は HTML が届くとすぐふくらみ始める（style.css）。少しでも見えていれば、その大きさのまま続けて落とす
  const beadCS = bead && getComputedStyle(bead);
  const beadShown = !!beadCS && beadCS.display !== 'none' && parseFloat(beadCS.opacity) > 0.15;
  const beadScale = beadShown ? (new DOMMatrixReadOnly(beadCS.transform === 'none' ? undefined : beadCS.transform).a || 1) : 1;
  const beadOpacity = beadShown ? parseFloat(beadCS.opacity) : 0;
  const repeat = seen() && !params.has('loader');
  markSeen();
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  scrollTo(0, 0);
  lenis && lenis.stop();
  const el = document.querySelector('.hero-title');
  const r = el.getBoundingClientRect();
  const cx = r.left + r.width * 0.3, cy = r.top + r.height * 0.55;
  // 試作52：進み具合（0.6 秒より長くかかるときだけ見せる）
  const prog = document.getElementById('loader-prog');
  const progT = setInterval(() => {
    if (!prog) return;
    const pv = progress();
    prog.style.setProperty('--p', pv.toFixed(3));
    prog.querySelector('.loader-pct').textContent = Math.round(pv * 100);
    if ((!repeat || performance.now() - loadLog.t0 > 600) && pv < 1) prog.classList.add('on');   // 12/11：最初に開いたときは初めから見せる
    if (pv >= 1 || !root.classList.contains('loading')) prog.classList.remove('on');   // 12/11：ページが出たら、届き切っていなくても線は引っ込める
  }, 100);
  const done = () => { clearInterval(progT); loaderEl.remove(); };
  // 紙B：落ちた水は玉になる。真ん中の 1 滴（見出しの文字の高さの 2 割弱）
  const B = isB() && ensureBeads();
  const mainR = grainR(0.085);   // 紙A の着地のにじみの粒ほど
  const limit = timeout(Math.max(LOAD_MAX - performance.now() / 1000, 0));
  const finish = async () => {
    const res = await Promise.race([prep.ready, limit]);
    if (!repeat) await timeout(Math.max(LOAD_MIN - performance.now() / 1000, 0));
    loadLog.timedOut = res === 'timeout';
    if (loadLog.timedOut) frameEl.classList.add('wait');
  };
  if (state.motion === 'off' || !water) {
    await finish();
    reveal(0); intro(); done(); return;
  }
  // 2 回目以降：すぐ揃えば短く。揃わなければ、にじみを広げながら待つ
  if (repeat && !beadShown) {
    const quick = await Promise.race([prep.ready.then(() => true), timeout(0.25).then(() => false)]);
    bead && bead.remove();
    if (B) beads.add(cx, cy + window.scrollY, mainR);
    else water.drop(cx, cy, 0.14, 1.4, 0.4);
    if (!quick) {
      const stop = bloomWhileWaiting(cx, cy, r);
      await finish();
      stop();
    }
    intro(0.05);
    reveal(0.6);
    gsap.delayedCall(0.7, done);
    return;
  }
  // 1 滴：手前（ぼけて大きい）から紙へ落ちて、小さくなって消える。筆先の滴が見えていたら、そこから落ちる
  const y0 = cy - innerHeight * 0.22;
  if (beadShown) gsap.set(dot, { x: cx, y: y0, scale: beadScale, opacity: beadOpacity, filter: 'blur(0px)' });
  else gsap.set(dot, { x: cx, y: y0, scale: 2.6, opacity: 0, filter: 'blur(6px)' });
  bead && bead.remove();
  const landed = new Promise((res) => {
    const tl = gsap.timeline({ delay: beadShown ? 0 : 0.2 });
    tl.to(dot, { opacity: 1, duration: 0.25, ease: 'none' }, 0)
      .to(dot, { y: cy, scale: 0.55, filter: 'blur(0px)', duration: 0.62, ease: 'power2.in' }, 0)
      .to(dot, { opacity: 0, scale: 0.2, duration: 0.12, ease: 'none' }, 0.62)
      // 着地：大きな水と藍。少し遅れて澄んだ水が押し出して、にじみの花に
      .call(() => {
        if (B) {
          // 紙B：落ちた所で弾んで玉になる
          beads.add(cx, cy + window.scrollY, mainR);   // 試作65：跳ねた小さな粒（mainR × 0.22）は残さない
          return;
        }
        water.drop(cx, cy, 0.2, 1.8, 0.55);
        water.drop(cx + r.width * 0.04, cy - r.height * 0.05, 0.09, 1.2, 0.25);
      }, null, 0.62)
      // 紙B：もう 1 滴がすぐ横に落ちて、真ん中の滴へ引かれてくっつく
      .call(() => (B ? beads.add(cx - mainR * 2.3, cy + window.scrollY + mainR * 0.3, mainR * 0.5, { vx: 140 }) : water.drop(cx - r.width * 0.03, cy + r.height * 0.02, 0.07, 1.4, 0)), null, 1.05)
      .call(res, null, 1.15);
  });
  await landed;
  // 揃っていなければ、ここから待つ（にじみが広がり続ける）
  let stop = null;
  if (!loadLog.ready) stop = bloomWhileWaiting(cx, cy, r);
  await finish();
  if (stop) {
    stop();
    // 待ったあとは、最後にもう一度大きく水を置いてから見出しを染める（区切りを付ける）
    if (!B) water.drop(cx, cy, 0.16, 1.6, 0.35);
  }
  intro(0); reveal(0.9);
  gsap.delayedCall(1, done);
}

applyState();
setMotion();
// フォントは準備の一部として数えるので、ここでは待たない（待っている間もにじみを見せる）
document.fonts.ready.then(() => { ScrollTrigger.refresh(); layoutDrop(); sceneHero(); });
if (state.paper === 'b') { ensureDrop(); ensureBeads(); if (worksGL) worksGL.setWax(true); }
load();
