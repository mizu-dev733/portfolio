// 試作45：About。ページの「こっち側」＝見る人の側の部屋（other-side.js、three.js）の中に文字を置く。
// 部屋は大きく湾曲した壁（球の内側にパノラマ）。壁に沿って大きな About の見出し（3D）。読む文字は普通の DOM。
// 部屋はポインタとスクロールでわずかに見回せる（横に回る・少し上下）。下へ読み進むほど少し暗く・ぼかし、見出しは薄れる。
// 描くのは見え方が変わったときだけ（止まっていれば GPU を使わない）。
// トップから滴に入ってきたときは、トップで入りきった絵（同じカメラ・見出しなし）から始まり、湾曲した壁の見出しと文字があとから現れる（試作49）。
// 戻る（Portfolio・Top など）：文字と見出しが消え、カメラを最初の向きへ戻してから、トップへ（トップで部屋が縮んで滴に戻る）。
// 試作54：swup でつなぐ（app.js）。このファイルは読み込んだだけでは何もしない。mount で作り、leave で戻りの動き、destroy で片付ける。
//   部屋はトップと同じもの（shell.js）を使う。トップから入ってきたときは、入りきった絵のまま残っている部屋から続ける
//   （前は sessionStorage の pf-in・pf-shot で受け取り、入りきった絵を背景に敷いて部屋を作り直していた）。
import Lenis from 'lenis';
import { gsap } from 'gsap';
import { ABOUT_VIEW, READ_VIEW } from './other-side.js';
import { shell, still, loadRoom } from './shell.js';
import { register } from './app.js';
import { startDive } from './dive.js';
import { deskSource, deskPage } from './desk-page.js';
import { RoomObjects } from './about-objects.js';
import { ChapterModal } from './about-modal.js';

const root = document.documentElement;
const params = new URLSearchParams(location.search);
const mobile = matchMedia('(max-width: 767px), (pointer: coarse)').matches;
// 確認用：トップで ?slow=4 にしたときは About も同じ遅回し
try { const sl = +sessionStorage.getItem('pf-slow'); if (sl > 1) gsap.globalTimeline.timeScale(1 / sl); } catch { /* */ }

export function mount({ fromTop = false, popstate = false } = {}) {
  const ac = new AbortController();
  const on = (t, type, f, o = {}) => t.addEventListener(type, f, { ...o, signal: ac.signal });
  const tweens = [];   // 片付けで止めるもの（gsap の tween・timeline・delayedCall）
  const keep = (t) => { tweens.push(t); return t; };
  const loadLog = (window.__load = { t0: performance.now(), tripLog: fromTop ? shell.tripLog || null : null });
  let dead = false;
  let ready = false;   // 部屋の準備ができて、描いてよい
  let leaving = false;
  // 試作46：トップを通らずに開いた（直接・外から）ときは、前のトップの道すじ（スクロールと紙）を使わない（開き直しは残す）
  if (!shell.pages.top) {
    let ref = null;
    try { ref = document.referrer && new URL(document.referrer); } catch { /* */ }
    const nav = performance.getEntriesByType('navigation')[0];
    const viaTop = (ref && ref.origin === location.origin && ref.pathname === '/') || (nav && nav.type === 'reload');
    if (!viaTop) try { sessionStorage.removeItem('pf-trip'); } catch { /* */ }
  }

  let lenis = null;
  const raf = (t) => lenis && lenis.raf(t * 1000);
  if (!still) {
    lenis = new Lenis({ duration: 1.1, wheelMultiplier: 0.7, touchMultiplier: 1 });
    window.__lenis = lenis;
    gsap.ticker.add(raf);
    gsap.ticker.lagSmoothing(0);
    // 試作54：戻る・進むで About に来たときに、読んでいた所へ戻れるように（swup の履歴の印に足す）
    let wt = 0;
    lenis.on('scroll', () => {
      clearTimeout(wt);
      wt = setTimeout(() => { if (!dead) history.replaceState({ ...(history.state || {}), pfY: Math.round(window.scrollY) }, ''); }, 200);
    });
  }

  // 試作55：章はモーダルで開く（about-modal.js）。開いている間、部屋は少し暗く・ぼかす（frame で modal.v を見る）
  let last = '';
  const modal = new ChapterModal({ still, mobile, lenis, onChange: () => { last = ''; } });
  window.__modal = modal;

  // ---- 部屋 ----
  const look = { mx: 0.5, my: 0.5, yaw: 0, pitch: 0, k: 0 };   // k：0 = 最初の景色（入りきった絵と同じ）、1 = 読む所の暗さ
  let room = null, cv = null;
  const roomP = shell.room ? Promise.resolve(shell.room) : loadRoom({ mobile });
  const glance0 = fromTop && !still && !popstate;
  const setup = (r) => {
    room = r; cv = r.cv;
    window.__room = r;
    r.resize();   // 見出しの一文を、この About の h1 に合わせる（位置・大きさが前と同じなら描き直さない。試作55）
    r.setK(1);
    r.look = { yaw: 0, pitch: 0 };
    r.fx.reveal = fromTop && !still ? 0 : 1;   // 見出しは入ってから左から現れる
    // 試作51：トップから入ってきたときは、机の画面（さっきまで見ていたページ）を見ている所から始まり、部屋全体へ引く
    // 試作60：トップからの転換（dive.js）がまだ動いていれば、机の画面からの引きもそちらが描く
    if (!shell.dive) r.glance = glance0 ? 1 : 0;
    root.classList.add('os-on');   // DOM の見出しは隠す（読み上げには残す）。3D の見出しが代わり
    // 机の画面：トップから入ってきたときは、トップでもう載せてある（押した所の滴も）。直接開いたときは、選んである紙の 1 画面目か前の道すじ
    if (fromTop) r.pageReady = Promise.resolve();
    else {
      r.pageReady = deskPage(deskSource(mobile)).then((d) => (dead ? null : r.setPage(d).then(() => { last = ''; loadLog.deskTile = d.tile; }))).catch(() => {});
      r.useHi();   // 直接開いたとき：2K で描き始め、高解像度が届いたら差し替え
    }
  };
  const roomSet = roomP.then((r) => { if (!dead) setup(r); return r; });
  roomSet.catch(() => {});

  let movedAt = 0;
  on(window, 'pointermove', (e) => { movedAt = performance.now(); if (e.pointerType === 'mouse') { look.mx = e.clientX / innerWidth; look.my = e.clientY / innerHeight; } });
  function target() {
    const y = window.scrollY;
    const max = Math.max(1, document.documentElement.scrollHeight - innerHeight);
    const p = y / max;
    const read = Math.min(1, y / (innerHeight * 0.7));
    return {
      yaw: (leaving || still ? 0 : 0.38 * p + (look.mx - 0.5) * 0.1),
      pitch: (leaving || still ? 0 : -0.06 * p - (look.my - 0.5) * 0.05),
      k: leaving ? 0 : read,
    };
  }
  // 試作51：部屋の物（入口）。見せる量は objK（入ってきて部屋全体へ引いてから 0 → 1）
  let objs = null;
  const objK = { v: glance0 ? 0 : 1 };
  const fps = { frames: 0, t0: performance.now(), value: 0, draws: 0 };
  window.__fps = () => fps.value;
  window.__draws = () => fps.draws;
  const fpsEl = document.querySelector('#swup .fps');   // 試作55：隠して取ってあるトップにも #fps があるので、About の中から
  if (params.has('debug')) fpsEl.hidden = false;
  const leaveLog = (window.__leaveLog = { first: [], prev: 0 });   // 試作53：戻る（文字が消えて机の画面へ寄る）ときの最初のコマの間隔（ms）
  function frame() {
    const now = performance.now();
    fps.frames++;
    if (leaving && leaveLog.first.length < 30) { if (leaveLog.prev) leaveLog.first.push(Math.round((now - leaveLog.prev) * 10) / 10); leaveLog.prev = now; }
    if (now - fps.t0 > 500) {
      fps.value = Math.round((fps.frames * 1000) / (now - fps.t0));
      fps.frames = 0; fps.t0 = now;
      if (!fpsEl.hidden) fpsEl.textContent = `${fps.value} fps · room ${room ? `${room.cv.width}×${room.cv.height}` : 'off'}`;
    }
    if (!room || !ready) return;
    const t = target();
    const f = still || leaving ? 1 : 0.06;   // 重く追う（戻るときは gsap で動かす）
    if (!leaving) {
      look.yaw += (t.yaw - look.yaw) * f;
      look.pitch += (t.pitch - look.pitch) * f;
      look.k += (t.k - look.k) * (still ? 1 : 0.08);
    }
    const k = look.k;
    // モーダルを開いている間は、部屋を少し暗く・軽くぼかす（試作66：0.85 → 0.5。部屋の中にいる感じを残す）。
    // 試作70：スクロールの紙をなくしたので、スクロールでは暗くしない（部屋は部屋だけで見せる。みずさん 12/11）。k は見出しと目印を消すのにだけ使う
    const km = modal.v * 0.5;
    // 横はカメラが右へ回る向き（three.js では負）
    room.look = { yaw: -look.yaw, pitch: look.pitch };
    room.fx.dim = ABOUT_VIEW.dim + (READ_VIEW.dim - ABOUT_VIEW.dim) * km;
    room.fx.lod = ABOUT_VIEW.lod + (READ_VIEW.lod - ABOUT_VIEW.lod) * km;
    room.fx.sat = ABOUT_VIEW.sat;
    room.fx.titleAlpha = 0.94 * Math.max(0, 1 - Math.max(k, km) * 1.25);
    const key = [look.yaw, look.pitch, k, room.fx.reveal, room.glance, objK.v, modal.v].map((v) => v.toFixed(4)).join() + room.su.uOn.value + room.su.uBias.value + room.su.uPageOn.value + room.w + room.titleKey;
    // 試作60：転換（dive.js）が動いている間は、部屋はそちらが描く（水のゆらぎ・前へ進む所も含めて）
    if (shell.dive) { last = ''; if (objs) objs.update(0); return; }
    if (key === last) return;
    last = key;
    room.render();
    fps.draws++;
    if (objs) objs.update(leaving ? 0 : objK.v * (1 - room.glance) * (1 - modal.v) * Math.max(0, Math.min(1, 1 - k * 2.4)));
  }
  gsap.ticker.add(frame);
  on(window, 'resize', () => { if (room && ready) { room.resize(); last = ''; } });

  // ---- 入ってくる ----
  const reveals = () => [...document.querySelectorAll('.ab-head, .ab-hint, .ab-toc, .ab-reveal')];
  let io = null;
  async function enter() {
    if (fromTop || !still) root.classList.add('ab-wait');
    const fonts = document.fonts.ready;
    const r = await Promise.race([roomSet, new Promise((res) => setTimeout(res, 2500))]).catch(() => null);
    if (dead) return;
    if (r && room) {
      // 直接開いたとき：部屋の画・見出しの字体・机の画面が揃うまで待つ（トップから来たときは揃っている）
      if (!fromTop) await Promise.race([Promise.all([room.ready, room.fontReady, room.pageReady]), new Promise((res) => setTimeout(res, 2500))]);
      if (dead) return;
      objs = new RoomObjects(room, { still, mobile, lenis });
      // 試作59：章の名前は見た目から外した。部屋の物が同じ入口になるので、読み上げ・Tab の重なりもなくす
      const toc = document.querySelector('.ab-toc');
      if (toc && objs.nav) toc.hidden = true;
      window.__objs = objs;
      ready = true;
      last = '';
      frame();
      cv.classList.add('on');
    }
    else document.querySelector('.ab-toc')?.classList.add('is-shown');   // 部屋が出ないとき：章の名前を入口として見せる
    loadLog.room = performance.now();
    await Promise.race([fonts, new Promise((res) => setTimeout(res, 1500))]);
    if (dead) return;
    loadLog.ready = performance.now();
    if (still) { root.classList.remove('ab-wait'); return; }
    const els = reveals().filter((el) => el.getBoundingClientRect().top < innerHeight);
    // 試作51：机の画面を一瞬見せてから、部屋全体へ引く。文字と見出しは引ききる少し前から
    // 試作53：短く（見せる 0.45 → 0.15 秒、引く 1.7 → 1.0 秒）
    let d0 = fromTop ? 0.15 : 0.3;
    // 試作60：転換（dive.js）が部屋を開いている途中で入ってくる。文字は部屋が開ききる少し前から（待たせない）
    if (room && shell.dive && shell.dive.dir > 0) d0 = Math.max(0.05, shell.dive.left() - 0.5);
    else if (room && room.glance > 0) {
      keep(gsap.to(room, { glance: 0, duration: 1.0, ease: 'power2.inOut', delay: 0.15 }));
      d0 = 0.8;
    }
    keep(gsap.delayedCall(d0, () => root.classList.remove('ab-wait')));
    if (room && room.fx.reveal < 1) keep(gsap.to(room.fx, { reveal: 1, duration: 1.1, ease: 'power3.out', delay: d0 + 0.05 }));
    keep(gsap.fromTo(els, { opacity: 0, filter: 'blur(8px)' }, { opacity: 1, filter: 'blur(0px)', duration: 0.8, ease: 'power2.out', stagger: 0.05, delay: d0, immediateRender: false, clearProps: 'opacity,filter' }));
    if (objs) keep(gsap.to(objK, { v: 1, duration: 0.8, ease: 'power2.out', delay: d0 + 0.3, onComplete: () => objs.hint() }));
    // /about/#career などで来たときは、入りきってからその章を開く
    const h0 = location.hash.slice(1);
    if (h0 && modal.secs && modal.secs[h0]) keep(gsap.delayedCall(d0 + 0.5, () => modal.open(h0)));
    // 試作54：PC はトップで 4K のまま入ってくるので、入りきって落ち着いてから 8K に替える（転換の途中で GPU に載せて止まらないように）
    //   GPU に載せる間（PC の 8K で 0.25 秒ほど）は止まるので、スクロールもポインタも止まっているときに
    if (room && fromTop) keep(gsap.delayedCall(d0 + 1.6, function idleHi() {
      if (leaving || dead) return;
      const busy = (lenis && (lenis.isScrolling || Math.abs(lenis.velocity) > 0.01)) || performance.now() - movedAt < 900;
      // 画がまだ届いていなければ待つ（届いてすぐ載せると、戻る転換の途中で止まることがある）
      const m = shell.roomMod, url = room.hiUrl();
      if (busy || !m.hiReady(url)) { if (!busy) m.hiImage(url).catch(() => {}); keep(gsap.delayedCall(0.4, idleHi)); return; }
      room.useHi().then(() => { last = ''; });
    }));
    // 下の章は、画面に入るときに同じようにぼけた所から
    io = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      keep(gsap.fromTo(e.target, { opacity: 0, filter: 'blur(6px)' }, { opacity: 1, filter: 'blur(0px)', duration: 0.8, ease: 'power2.out', clearProps: 'opacity,filter' }));
    }), { rootMargin: '0px 0px -12% 0px' });
    reveals().filter((el) => !els.includes(el)).forEach((el) => io.observe(el));
  }
  enter();

  // ---- 戻る：文字が消えて部屋と見出しだけになり、最初の向き・明るさへ戻してから、トップへ（swup の animation:out） ----
  function leave() {
    modal.close({ instant: true });
    if (still || !room || !ready || leaving) return Promise.resolve();
    leaving = true;
    root.classList.add('ab-leave');
    lenis && lenis.stop();
    tweens.forEach((t) => t.kill());
    gsap.set(reveals(), { clearProps: 'filter' });
    const els = reveals().filter((el) => { const r = el.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; });
    // 試作53：文字はぼかさずに消す（filter のぼかしは文字が多いと最初のコマが重い）
    // 試作60：机の画面へ寄る・水の中・水玉に戻ってページに収まるまでを、dive.js の 1 本の時間で（前：ここで 0.75 秒寄って止まってから逆回し）。
    //   トップへの差し替えは、文字が消えて部屋が閉じ始めた所（dive.js の swapOut）。水玉の所はトップ（main.js の comeBack）が描く
    const tl = keep(gsap.timeline());
    tl.to(els, { opacity: 0, duration: 0.25, ease: 'power1.in' }, 0)
      .to(look, { yaw: 0, pitch: 0, k: 0, duration: 0.4, ease: 'power2.inOut' }, 0)
      .to(room.fx, { reveal: 0, duration: 0.3, ease: 'power1.in' }, 0);   // トップの滴の絵には見出しがない
    return startDive(-1).swap;
  }

  // 片付け（swup が中身を入れ替える時）：tween・Lenis・ticker・イベント・IntersectionObserver を止める。部屋は残す
  function destroy() {
    dead = true;
    modal.destroy();
    tweens.forEach((t) => t.kill());
    gsap.ticker.remove(frame);
    gsap.ticker.remove(raf);
    if (lenis) { lenis.destroy(); lenis = null; window.__lenis = null; }
    if (io) io.disconnect();
    ac.abort();
    root.classList.remove('ab-leave', 'ab-wait', 'os-on');
  }

  // 試作46：ページを離れる（再読み込み・閉じる・別のサイトへ）とき：トップを開き直して「戻る」で入ったら、部屋から逆回しで戻れるように印だけ渡す
  //   （試作54：同じページのまま移る swup では使わない。入りきった絵（pf-shot）は渡さない）
  on(window, 'pagehide', () => {
    if (leaving || still || !room) return;
    try { sessionStorage.setItem('pf-back', JSON.stringify({ hash: '', t: Date.now(), hide: 1 })); } catch { /* */ }
  });

  return { leave, destroy };
}

register('about', { mount });
