// 試作54：ページをまたいで残るもの（swup でトップ ⇄ About をページの読み込みなしでつなぐ。app.js）。
// 部屋（three.js の OtherSide）は 1 つだけ作り、トップ（滴の中・にじみの奥）と About（背景の部屋）で同じものを使う。
// canvas は swup が入れ替える #swup の外（body の直下）に置く。
import { dprCap } from './gpu.js';
export const shell = {
  swup: null,       // swup（動きを止めているときは null＝ふつうのリンク）
  cur: null,        // 今のページ：'top' | 'about'
  pages: {},        // 読み込んだページの入口（main.js の topPage、about.js の mount）
  view: null,       // 今の About（mount の戻り値：leave・destroy）
  room: null,       // 部屋（OtherSide）
  roomP: null,
  roomMod: null,
  fromTop: false,   // About に、トップから転換で入ってきた（部屋は入りきった絵のまま）
  back: null,       // About → トップ（トップをまだ作っていないとき）：{ hash }
};

const params = new URLSearchParams(location.search);
export const still = params.get('motion') === 'off' || (matchMedia('(prefers-reduced-motion: reduce)').matches && params.get('motion') !== 'on');

// 部屋を 1 つだけ作る（トップでも About でも、先に呼んだ方が作る）。alpha：トップでページの上に重ねる（滴の外は透明）
export function loadRoom({ mobile }) {
  if (!shell.roomP) {
    shell.roomP = import('./other-side.js').then((m) => {
      shell.roomMod = m;
      const cv = document.createElement('canvas');
      cv.className = 'os-cv';
      cv.setAttribute('aria-hidden', 'true');
      document.body.appendChild(cv);
      shell.room = new m.OtherSide(cv, { mobile, maxDpr: dprCap(mobile ? 1.25 : 1.5), alpha: true });
      window.__os = window.__room = shell.room;
      return shell.room;
    });
    shell.roomP.catch((e) => console.warn('[other-side] off:', e.message));
  }
  return shell.roomP;
}
