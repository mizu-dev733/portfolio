// 試作54：トップ（/）と About（/about/）を swup でつなぐ。ページを読み込み直さず、WebGL（紙A の水・紙B の滴・部屋）を作り直さない。
// ・トップ → About：トップの転換（滴に入り込む／にじんで溶ける）を animation:out で最後まで描き、#swup の中身だけ About に替える。
//   トップの #swup は捨てずに取っておき（main.js は止めて待つ）、部屋の canvas は #swup の外なので入りきった絵のまま残る。
// ・About → トップ：About の戻り（文字が消えて机の画面へ寄る）を animation:out で描き、取っておいたトップの #swup を戻して、
//   そこから逆回し（部屋が縮んで滴・にじみに戻る）。About から直接入ってトップがまだないときは、読み込んだトップを作る（main.js の loadBack）。
// ・ブラウザの戻る・進むも同じ転換（animateHistoryBrowsing）。Safari のスワイプで戻る（端末の動きがある）ときは転換なしで替える。
// ・title・meta・OGP は head プラグインが入れ替える。preload プラグインで、なでたリンクの先を先に読む。
// ・動きを止めているとき（視差効果を減らす・?motion=off）と JS なしは、swup を使わずふつうのリンク。
import Swup from 'swup';
import SwupHeadPlugin from '@swup/head-plugin';
import SwupPreloadPlugin from '@swup/preload-plugin';
import { shell, still } from './shell.js';

const root = document.documentElement;
const pageOf = (u) => (new URL(u, location.href).pathname.replace(/index\.html$/, '').startsWith('/about') ? 'about' : 'top');
const loaders = { top: () => import('./main.js'), about: () => import('./about.js') };

// ページの入口を登録（最初に開いたページだけ、ここで作る）
export function register(key, page) {
  shell.pages[key] = page;
  if (shell.cur) return;
  shell.cur = key;
  if (key === 'about') shell.view = page.mount({ fromTop: false });
}

let topCache = null;   // 取っておいたトップの #swup
let from = null, to = null;

function start() {
  if (still || shell.swup) return;
  const swup = new Swup({
    containers: ['#swup'],
    animationSelector: false,          // CSS の動きは待たない（転換は JS で描く）
    animateHistoryBrowsing: true,
    // 同じページの中の #（藍のにじみのページ内移動・部屋の物 → 章）と別タブは swup に渡さない
    ignoreVisit: (url, { el } = {}) => !!el && (el.closest('[data-no-swup]') || (el.getAttribute('href') || '').startsWith('#')),
    plugins: [
      new SwupHeadPlugin({ awaitAssets: true }),
      new SwupPreloadPlugin({ preloadHoveredLinks: true, preloadInitialPage: true }),
    ],
  });
  shell.swup = swup;
  window.__swup = swup;

  swup.hooks.on('visit:start', (visit) => {
    from = shell.cur; to = pageOf(visit.to.url);
    // スクロールはこちらで決める（トップは入った所へ、About は上か、戻る・進むなら前の位置）
    visit.scroll.reset = false;
    visit.scroll.target = false;
    if (to === 'about') loaders.about().catch(() => {});   // About の JS は DOM にさわらないので先に読んでおける
  });

  // 出ていく転換
  swup.hooks.replace('animation:out:await', async (visit) => {
    if (from === to) return;
    if (from === 'top' && shell.pages.top) await shell.pages.top.leave(visit);
    else if (from === 'about' && shell.view) await shell.view.leave(visit);
  });

  // 中身の入れ替え：トップは取っておいたものを戻す
  swup.hooks.replace('content:replace', async (visit, args, defaultHandler) => {
    const el = document.querySelector('#swup');
    // 試作55：トップの #swup は DOM から外さず、content-visibility: hidden で隠して取っておく（.pf-held）。
    //   外して戻すと、戻した所でトップ全体のレイアウトをやり直して PC で 50ms ほど止まっていた。隠すだけならレイアウトは残る。
    //   id は外し（About の #swup と重ならないように）、swup が入れ替える空の #swup をうしろに置く
    if (from === 'top' && shell.pages.top) {
      shell.pages.top.suspend(); topCache = el;
      el.id = 'swup-top'; el.classList.add('pf-held'); el.setAttribute('aria-hidden', 'true'); el.inert = true;
      const ph = document.createElement('div'); ph.id = 'swup'; el.after(ph);
    }
    if (from === 'about' && shell.view) { shell.view.destroy(); shell.view = null; }
    if (to === 'top' && topCache && topCache !== el) {
      document.title = visit.to.document?.querySelector('title')?.textContent || document.title;
      el.remove();
      topCache.id = 'swup'; topCache.classList.remove('pf-held'); topCache.removeAttribute('aria-hidden'); topCache.inert = false;
      swup.classes.remove('is-leaving');
    } else {
      defaultHandler(visit, args);
    }
    shell.cur = to;
    if (to === 'about') {
      root.classList.remove('os-trip', 'nav-move', 'room-back', 'sc-away', 'sc-stop');
      root.classList.add('about-page', 'os-on', 'ab-wait');
      const y = visit.history.popstate ? +(history.state && history.state.pfY) || 0 : 0;
      window.scrollTo(0, y);
    } else {
      root.classList.remove('about-page', 'os-on', 'ab-wait', 'ab-leave');
      // 部屋（About の最後の絵）が上に重なったまま、トップの逆回しにつなぐ
      if (shell.room) root.classList.add('os-trip');
    }
  });

  // 入ってくる転換（待たずに swup の訪問は終える。転換の途中でリンクを押しても、次の訪問として受ける）
  swup.hooks.replace('animation:in:await', () => {});
  swup.hooks.on('content:replace', async (visit) => {
    const animate = visit.animation.animate;
    if (to === 'about') {
      const p = shell.pages.about || (await loaders.about(), shell.pages.about);
      shell.view = p.mount({ fromTop: animate && shell.fromTop, popstate: visit.history.popstate });
    } else if (shell.pages.top) {
      shell.pages.top.resume(visit, { hash: visit.to.hash || '', animate });
    } else {
      // About から直接入ってきて、トップはまだ作っていない：作って、部屋から逆回しで戻る（main.js の load）
      shell.back = animate && shell.room ? { hash: visit.to.hash || '' } : null;
      if (!shell.back) root.classList.remove('os-trip');
      if (shell.back === null && visit.to.hash) shell.back = { hash: visit.to.hash, plain: true };
      await loaders.top();
    }
    shell.fromTop = false;
  });
}

start();
