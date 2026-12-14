// 12/14：Google アナリティクス（GA4）。測定 ID はここだけに置く。
// ・本番のドメイン（mizunokenta.com）のときだけ読む。localhost・プレビュー・workers.dev では何もしない（gtag.js も読まない）。
// ・gtag.js は async で後から足す（module なので HTML の読み込み・ローディング・WebGL の立ち上がりを止めない）。
// ・トップ⇔About は swup で同じページのまま移る（history.pushState / popstate）。切り替えの page_view は、
//   GA の拡張計測「ブラウザの履歴に基づくページ変更」に任せる（ここで送ると二重になる）。
//   両方の <head> に同じタグで置くので、swup の head プラグインは入れ替えず、移っても読み直さない。
// ・ただし swup は転換の最初に URL を変え、title は中身を入れ替えるとき（転換の後半）に変わるので、そのままだと
//   GA は前のページの title で page_view を送る。URL が変わる瞬間（pushState・popstate）に、行き先の title を先に入れておく。
//   行き先の title は、一度見たページと swup の先読み（なでた・触れたリンク）から取る。分からないときは何もしない。
const GA_ID = 'G-HXX1H63041';

const titles = new Map();
const keyOf = (u) => new URL(u, location.href).pathname.replace(/index\.html$/, '');
function titleFor(u) {
  const k = keyOf(u);
  if (!titles.has(k)) {
    const html = window.__swup && window.__swup.cache.get(k)?.html;
    const t = html && new DOMParser().parseFromString(html, 'text/html').title;
    if (t) titles.set(k, t);
  }
  return titles.get(k);
}
function preTitle(u) {
  const t = titleFor(u);
  if (t && keyOf(u) !== keyOf(location.href)) document.title = t;
}

if (/^(www\.)?mizunokenta\.com$/.test(location.hostname)) {
  titles.set(keyOf(location.href), document.title);
  // gtag.js（あとから読む）がかぶせる前に包んでおく。GA の popstate より先に動くよう、ここで先に登録する
  const push = history.pushState;
  history.pushState = function (state, unused, url) {
    if (url != null) preTitle(url);
    return push.apply(this, arguments);
  };
  addEventListener('popstate', () => { const t = titleFor(location.href); if (t) document.title = t; });
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag('js', new Date());
  window.gtag('config', GA_ID);
  // gtag.js は、ページの読み込みが終わって手が空いてから足す（すぐ読むと、Lighthouse の PC でトップの TBT が 0.7 → 2.3 秒に増え、
  // main.js の立ち上がりも 1.6 秒遅れた）。それまでの gtag(...) は dataLayer にたまり、読み込んだときにまとめて送られる
  const load = () => {
    const s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
  };
  const idle = () => (window.requestIdleCallback ? requestIdleCallback(load, { timeout: 3000 }) : setTimeout(load, 1500));
  if (document.readyState === 'complete') idle(); else addEventListener('load', idle, { once: true });
}
