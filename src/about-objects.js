// 試作51：部屋の物が About の中身の入口になる。物に触れる（PC はホバーで淡く光る・押す、スマホはタップ）。
//   試作53：本文の読み方はスクロールに一本化（みずさん 12/10）。物はモーダルを開かず、その章までスクロールする入口（ふつうのリンク #career など）。
//   試作55：やはり章はモーダルで開く（みずさん 12/10「背景にボタンがあるのに押せないのが違和感」）。物はそのモーダルの入口（about-modal.js）。
//   ラジオ（Tivoli 風）→ Career、右のモニター（さっきまで見ていたページ）→ Skills、筆・水のグラス・パレット → Strengths、積んだ本 → Growth。
// 物の位置はパノラマの向き（desk-page.js の MARKS、Blender から書き出し）で持ち、見回しても three.js のカメラから画面の位置を出して追う。
// 目印は小さな点と淡い光。入ってきたときに一度だけ、点が順にそっと光る。読み進めると消える。
// 試作57：押せると分かるように、滴の点と波紋の輪・常に出るラベル（about.css）、PC は物の上で小さな丸いカーソル「Open」。
//   入ってすぐの案内は、4 つを順に一瞬ずつ（0.45 秒おき・各 0.8 秒＝計 2 秒ほど）。
// 試作59（みずさん 12/10）：Skills＝左のモニター（コードエディタ）、Growth＝ラジオの下の本棚、右のモニター＝トップへ戻る（5 つ目、案内も最後に）。
// 試作70（みずさん 12/11）：机の上の名刺＝自己紹介（最初の物。入ってすぐの案内も名刺から光る）。
import { MARKS } from './desk-page.js';

const BACK_CUR = '<svg class="arr-l" viewBox="0 0 10 10" aria-hidden="true"><path d="M10 5H1M4.6 1.4 1 5l3.6 3.6"/></svg>Back to Top';

export class RoomObjects {
  constructor(room, { still = false, mobile = false, lenis = null } = {}) {
    this.room = room; this.still = still; this.mobile = mobile; this.lenis = lenis;
    this.nav = document.querySelector('.ab-objs');
    if (!this.nav) return;
    this.btns = [...this.nav.querySelectorAll('.ab-obj')];
    this.vis = 0;
    // 試作55：押すと章のモーダルが開く（about-modal.js が #career などへのリンクを受ける）
    this.nav.hidden = false;
    this.nav.classList.toggle('is-still', still);
    // PC（ホバーできる）：物の上だけ、小さな丸いカーソル「Open」。動かすのは transform だけ
    if (!mobile && matchMedia('(hover: hover) and (pointer: fine)').matches) {
      const c = (this.cur = document.createElement('span'));
      c.className = 'ab-cur label'; c.setAttribute('aria-hidden', 'true'); c.textContent = 'Open';
      this.nav.appendChild(c);
      this.nav.classList.add('has-cur');
      const move = (e) => { c.style.setProperty('--cx', `${e.clientX}px`); c.style.setProperty('--cy', `${e.clientY}px`); };
      for (const b of this.btns) {
        // 試作59：右のモニター（トップへ戻る）の上では「Back」。
        // 試作72（みずさん 12/11「BACK ですよってことを言いたい」）：行き先と矢印の入った明るい横長の札「← Back to Top」（矢印が左へ小さく動く）。
        //   Open の藍の丸と見分けがつくように、色と形を変える（about.css の .ab-cur.is-back）
        b.addEventListener('pointerenter', (e) => {
          move(e);
          const back = b.dataset.sec === 'top';
          c.classList.toggle('is-back', back);
          if (back) c.innerHTML = BACK_CUR; else c.textContent = 'Open';
          c.classList.add('on');
        });
        b.addEventListener('pointermove', move);
        b.addEventListener('pointerleave', () => c.classList.remove('on'));
        b.addEventListener('click', () => c.classList.remove('on'));
      }
    }
  }

  // 毎回の描画のあと：カメラから物の画面の位置と大きさを出す。v：見せる量（0〜1。読み進める・紙を見ているときは 0）
  update(v) {
    if (!this.nav) return;
    const r = this.room;
    const ppr = r.pxPerRad();
    const W = innerWidth, H = innerHeight, m = 18;
    for (const b of this.btns) {
      const mk = MARKS[b.dataset.sec];
      const s = r.screenOf(mk.dir);
      let x = s.x, y = s.y;
      const size = Math.min(200, Math.max(mk.min || 40, mk.r * ppr * 1.5));   // 試作70：名刺は小さいので最小を大きく（mk.min）
      // 点は物の少し上（物そのものを隠さない）
      const dy = mk.dy ?? -Math.min(size * 0.32, 40);   // 試作72：名刺ケースは点が名刺に重なるので、少し上に（mk.dy）
      const off = !s.front || x < m || x > W - m || y + dy < m + 40 || y + dy > H - m;
      if (!s.front) { x = x < W / 2 ? W - m : m; }
      b.classList.toggle('is-edge', off);
      b.dataset.edge = off ? (x < W / 2 ? 'l' : 'r') : '';
      // 試作57：画面の端に近い物は、ラベルを内側へ寄せる（スマホで切れないように）
      const side = x < 72 ? 'l' : x > W - 72 ? 'r' : '';
      if (b.dataset.side !== side) b.dataset.side = side;
      x = Math.min(W - m, Math.max(m, x));
      b.style.setProperty('--x', `${x.toFixed(1)}px`);
      // ボタンは物の上いっぱい（ホバーで物が光る）。点はその少し上
      b.style.setProperty('--y', `${Math.min(H - m, Math.max(m + 40 - dy, y)).toFixed(1)}px`);
      b.style.setProperty('--dy', `${dy.toFixed(1)}px`);
      b.style.setProperty('--s', `${size.toFixed(1)}px`);
    }
    if (Math.abs(v - this.vis) > 0.002 || v === 0 || v === 1) {
      this.vis = v;
      this.nav.style.setProperty('--ov', v.toFixed(3));
      this.nav.classList.toggle('is-off', v < 0.15);
      if (this.cur && v < 0.15) this.cur.classList.remove('on');
    }
  }

  // 入ってきたときに一度だけ、4 つが順に一瞬ずつ光る（計 2 秒ほど）
  hint() {
    if (!this.nav || this.still) return;
    try { if (sessionStorage.getItem('pf-objs-hint')) return; sessionStorage.setItem('pf-objs-hint', '1'); } catch { /* */ }
    this.btns.forEach((b, i) => setTimeout(() => {
      b.classList.add('is-hint');
      setTimeout(() => b.classList.remove('is-hint'), 800);
    }, 420 * i));
  }
}
