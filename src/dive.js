// 試作60：水玉に入る転換（トップ ⇄ About）を、1 本の時間と 1 本のイージングで描く。長さ・イージング・段の位置はここだけで決める。
//
// 進み u（0 = トップのページ、1 = About の 1 画面目）。行きは u = e(t)、戻りは u = 1 − e(t)（どちらも t は 0〜1）。
//   0 〜 surf ：水玉へ寄る（main.js の tripFrame。ページが大きくなり、水玉が画面の中央へ、中の部屋が逆さま → 正立、縁が画面の外へ抜ける）
//   surf 付近 ：表面を抜ける（短いゆらぎと光の揺らめき）
//   surf 〜 1 ：水の中（わずかな青み・ぼけ・揺れ）から、部屋がにじむように焦点が合って開く（机の画面から部屋全体へ）
//   全体     ：視点はわずかに前へ進み続け、止まらずに部屋へ着地する（dolly）
// 前（試作49〜59）：滴に寄る 1.3 秒（ease-out で止まる）→ ページの差し替え → 机の画面を 0.15 秒見せる → 部屋全体へ引く 1.0 秒（power2.inOut）。
//   段の切れ目で 2 度止まっていた。戻りも About 側 0.75 秒（寄って止まる）→ 逆回し 1.3 秒。
// ページの差し替え（swup）は、部屋が画面を覆っている間（行き u = swapIn、戻り u = swapOut）に、動きの遅い所で行う。
// 時間は自前で進める（1 コマで進めるのは 40ms まで）：重いコマがあっても、絵が飛ばずに一瞬待つだけになる。
//
// 試すとき：?dive=in:2.6,out:2.2,ease:.42/.03/.16/1,back:.38/.02/.2/1,surf:.5,dolly:.9,water:1（いくつかだけでもよい）
import { gsap } from 'gsap';
import { shell } from './shell.js';

const mobile = matchMedia('(max-width: 767px), (pointer: coarse)').matches;
export const DIVE = {
  in: mobile ? 2.3 : 2.5,          // 行きの長さ（秒）。水玉に寄る所 約 1.1 秒＋水の中から部屋が開く所 約 1.4 秒
  out: mobile ? 1.95 : 2.1,        // 戻りの長さ（秒）
  ease: [0.33, 0.12, 0.4, 1],      // 行き：押してすぐ動き出し、表面を抜けるあたりで一番速く、長くゆっくり部屋に着く
  back: [0.33, 0.12, 0.4, 1],      // 戻り（u = 1 − e）：部屋が閉じ始めてから、水玉に戻ってページに収まる所までゆっくり止まる
  surf: 0.58,                      // 表面を抜ける所（u）
  swapIn: 0.86,                    // 行き：About に差し替える所（u）。部屋がほぼ開いて、動きが遅くなってから
  swapOut: 0.88,                   // 戻り：トップに差し替える所（u）。文字が消えて、閉じ始めたばかりの所
  dolly: 0.9,                      // 前へ進む距離（部屋の 1 = 約 1m）
  water: 1,                        // 水の中・表面のゆらぎの強さ（0 で無し）
  gpeak: 0.65,                     // 試作61：机の画面へ寄る深さ（1 = 画面の幅が 6 割。前は 1 で、覆ったあと画面に寄り切ってぼけてから引くのが、別の場面に切り替わったように見えた）
};
try {
  const q = new URLSearchParams(location.search).get('dive');
  if (q) for (const kv of q.split(',')) {
    const [k, v] = kv.split(':');
    if (!(k in DIVE) || v == null) continue;
    DIVE[k] = v.includes('/') ? v.split('/').map(Number) : Number(v);
  }
} catch { /* そのまま */ }

const clamp01 = (x) => Math.min(1, Math.max(0, x));
export const sstep = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
// cubic-bezier（CSS と同じ）
export function bezier(x1, y1, x2, y2) {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
  const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const X = (t) => ((ax * t + bx) * t + cx) * t, Y = (t) => ((ay * t + by) * t + cy) * t;
  const dX = (t) => (3 * ax * t + 2 * bx) * t + cx;
  return (x) => {
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    let t = x;
    for (let i = 0; i < 8; i++) { const e = X(t) - x, d = dX(t); if (Math.abs(e) < 1e-6 || Math.abs(d) < 1e-6) break; t -= e / d; }
    t = clamp01(t);
    return Y(t);
  };
}

// u の所の、それぞれの段の値。ink：紙A（にじんで溶ける）はゆらぎを弱く
export function diveState(u, ink = false) {
  const S = DIVE.surf;
  const k = clamp01(u / S);                                         // 水玉に寄る進み（tripFrame）
  // 机の画面へ：水玉の中で正立の部屋が見えてくるあたりから画面に寄り、表面を抜けたら部屋全体へ開く
  const glance = DIVE.gpeak * (u < S ? sstep(0.3, 0.97, k) : 1 - sstep(S + 0.01, 0.92, u));
  const dolly = DIVE.dolly * (1 - u) ** 2;                          // 前へ進み続ける（速さは終わりに向けてなだらかに 0 へ）
  const amt = DIVE.water * (ink ? 0.55 : 1);
  const w = sstep(S - 0.12, S + 0.02, u) * (1 - sstep(S + 0.05, 0.88, u)) * amt;   // 水の中
  const shim = Math.exp(-(((u - S) / 0.05) ** 2)) * DIVE.water * (ink ? 0.4 : 1);  // 表面を抜ける一瞬
  return { u, k, glance, dolly, w, shim, lod: w * 2.1 + shim * 0.5, dim: 1 - 0.08 * w };
}

// 部屋だけで描ける所（u ≥ surf：部屋が画面を覆っている）
function drawRoom(room) {
  room.render();
}

// 転換を 1 本動かす。dir 1 = 行き（u 0 → 1）、-1 = 戻り（1 → 0）。
//   drawDrop(u, st)：水玉の所（u < surf）を描く（main.js が置く。まだ無ければ surf の所で待つ）
//   hold(u)：その u へ進んでよいか（行きで部屋の画や机の画面がまだのとき、手前で待つ）
//   swap：差し替えの所を越えたら解ける。done：終わったら解ける
export function startDive(dir, { ink = false, drawDrop = null, hold = null } = {}) {
  const room = shell.room;
  const D = dir > 0 ? DIVE.in : DIVE.out;
  const e = bezier(...(dir > 0 ? DIVE.ease : DIVE.back));
  const uOf = (x) => (dir > 0 ? e(x) : 1 - e(x));
  let rs, rd;
  const dv = {
    dir, ink, drawDrop, hold, pin: null, t: 0, u: dir > 0 ? 0 : 1, swapped: false, ended: false,
    swap: new Promise((r) => { rs = r; }),
    done: new Promise((r) => { rd = r; }),
    left: () => Math.max(0, D * (1 - dv.t / D)),   // 残りの秒（待ちがなければ）
    log: { frames: 0, worst: 0, prev: 0, waits: 0, t0: performance.now() },
    stop() { if (!dv.ended) { dv.ended = true; gsap.ticker.remove(tick); finish(); } },
  };
  const finish = () => {
    if (shell.dive === dv) shell.dive = null;
    window.__diveOn = false;
    if (room) { room.dolly = 0; Object.assign(room.wx, { w: 0, shim: 0, lod: 0, dim: 1 }); }
    if (!dv.swapped) { dv.swapped = true; rs(); }
    rd();
  };
  const t0 = performance.now() / 1000;
  const tick = (time, dms) => {
    const now = performance.now();
    const L = dv.log;
    if (L.prev) L.worst = Math.max(L.worst, now - L.prev);
    L.prev = now; L.frames++;
    const ts = gsap.globalTimeline.timeScale() || 1;
    const dt = (Math.min(dms || 16.7, 40) / 1000) * ts;
    let t = dv.pin != null ? Math.min(D, Math.max(0, dv.pin) * D) : Math.min(D, dv.t + dt);   // pin：確認用に時間の割合を止める（tools/capture60.py）
    let u = uOf(t / D);
    const S = DIVE.surf;
    // 待つ：水玉の所を描く人がまだいない（戻りでトップを用意している）・hold が止める
    if ((u < S && !dv.drawDrop) || (dv.hold && dv.hold(u))) { t = dv.t; u = uOf(t / D); L.waits++; }
    dv.t = t; dv.u = u;
    const st = diveState(u, dv.ink);
    if (room) {
      room.glance = st.glance;
      room.dolly = st.dolly;
      Object.assign(room.wx, { w: st.w, shim: st.shim, lod: st.lod, dim: st.dim, time: now / 1000 - t0 });
    }
    if (u < S && dv.drawDrop) dv.drawDrop(u, st);
    else if (room) drawRoom(room, st);
    if (!dv.swapped && (dir > 0 ? u >= DIVE.swapIn : u <= DIVE.swapOut)) { dv.swapped = true; rs(); }
    if (t >= D) {
      dv.ended = true;
      gsap.ticker.remove(tick);
      L.ms = now - L.t0; L.fps = Math.round(((L.frames - 1) * 1000) / Math.max(1, now - L.t0));
      finish();
    }
  };
  if (shell.dive) shell.dive.stop();
  shell.dive = dv;
  window.__diveOn = true;
  window.__dive = dv;
  gsap.ticker.add(tick);
  return dv;
}
