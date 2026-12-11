// 試作55：About の章（Career・Skills・Strengths・Growth）はモーダルで開く（みずさん 12/10「背景にボタンがあるのに押せないのが違和感」）。
//   試作53 の「本文はスクロール・物は章へのリンク」はやめた。部屋の物・1 画面目の章の名前・#career などのリンクから開く。
//   JS なしは今までどおり、章が縦に並ぶ（この組み立ては JS が動いたときだけ。章の <section> を dialog の中へ移す）。
// ・<dialog> の showModal（後ろは押せない・読み上げない）。閉じる：Close・Esc・後ろ（部屋）を押す。前後の章：ボタンと ← →。
// ・Tab は dialog の中で回す。開いたら章の見出しへフォーカス、閉じたら開いたボタンへ戻す。
// ・部屋は後ろに見えたまま、少し暗く・ぼかす（about.js の frame で modal.v を見る。CSS のぼかしは使わない）。
// ・開閉は短く静かに：水面に浮かぶように少し下から・薄い所から（PC 0.4 秒、閉じる 0.25 秒）。スマホは下からのシート。
// 試作66：部屋の上に浮かぶ明るい紙のパネル（みずさん 12/11。試作64 の全面の形はやめた）。試作68：トップの紙B の質感（.ab-paper）。試作67 のガラス案は外した。上に小さく「01 / 03」と右に ×、
//   下に前後の章「← 01 経歴」「03 大切にしていること →」。開くは少し下から浮かぶ＋フェード（0.36 秒）
import { gsap } from 'gsap';

// 試作59：章は 3 つ（強みはなくした。見出しは日本語、モーダルの小見出し・前後のボタンは .ab-h の文字から。みずさん 12/10）
// 試作70：机の上の名刺から開く自己紹介（intro）を最初に。番号は 00（自己紹介）・01〜03（章）、上の数は「01 / 03」のまま章の数
const ORDER = ['intro', 'career', 'skills', 'values'];   // 試作64：学び（growth）→ 大切にしていること（values）
const FOCUSABLE = 'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])';

export class ChapterModal {
  constructor({ still = false, mobile = false, lenis = null, onChange = () => {} } = {}) {
    this.still = still; this.mobile = mobile; this.lenis = lenis; this.onChange = onChange;
    this.v = 0;          // 開いている量（0〜1。部屋の暗さ・ぼかしに使う）
    this.cur = null;
    this.opener = null;
    this.ac = new AbortController();
    const secs = ORDER.map((id) => document.getElementById(id)).filter(Boolean);
    if (!secs.length) return;
    const host = document.querySelector('#swup') || document.body;
    const d = (this.dlg = document.createElement('dialog'));
    d.className = 'ab-dlg';
    d.innerHTML = `<div class="ab-dlg-in ab-paper">
      <div class="ab-dlg-head"><p class="label ab-dlg-n" aria-hidden="true"></p><button type="button" class="ab-dlg-x" aria-label="閉じる"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 2l12 12M14 2 2 14"/></svg></button></div>
      <div class="ab-dlg-body" data-lenis-prevent></div>
      <div class="ab-dlg-foot"><button type="button" class="label ab-dlg-prev"></button><button type="button" class="label ab-dlg-next"></button></div>
    </div>`;
    host.appendChild(d);
    this.inEl = d.querySelector('.ab-dlg-in');
    this.body = d.querySelector('.ab-dlg-body');
    this.nEl = d.querySelector('.ab-dlg-n');
    this.prevB = d.querySelector('.ab-dlg-prev');
    this.nextB = d.querySelector('.ab-dlg-next');
    this.secs = {};
    for (const s of secs) {
      const h = s.querySelector('.ab-h');
      if (h) { h.id = `ab-h-${s.id}`; h.setAttribute('tabindex', '-1'); }
      s.classList.remove('grid', 'ab-reveal');
      s.hidden = true;
      this.body.appendChild(s);
      this.secs[s.id] = s;
    }
    this.ids = ORDER.filter((id) => this.secs[id]);
    document.documentElement.classList.add('ab-modal-on');
    const on = (t, type, f, o = {}) => t.addEventListener(type, f, { ...o, signal: this.ac.signal });

    // 開く：#career などへのリンク（部屋の物・1 画面目の章の名前・本文の中）
    on(document, 'click', (e) => {
      const a = e.target.closest && e.target.closest('a[href^="#"]');
      if (!a || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const id = a.getAttribute('href').slice(1);
      if (!this.secs[id]) return;
      e.preventDefault();
      this.open(id, a);
    });
    on(d.querySelector('.ab-dlg-x'), 'click', () => this.close());
    on(this.prevB, 'click', () => this.step(-1));
    on(this.nextB, 'click', () => this.step(1));
    // 後ろ（部屋）を押したら閉じる：dialog は画面いっぱいで、中の箱の外を押すと target が dialog になる
    on(d, 'click', (e) => { if (e.target === d) this.close(); });
    on(d, 'cancel', (e) => { e.preventDefault(); this.close(); });   // Esc
    on(d, 'keydown', (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        if (e.target.closest && e.target.closest('input, textarea, select')) return;
        e.preventDefault(); this.step(e.key === 'ArrowRight' ? 1 : -1);
      } else if (e.key === 'Tab') {
        // フォーカスを dialog の中で回す
        const f = [...d.querySelectorAll(FOCUSABLE)].filter((el) => el.offsetParent !== null || el === document.activeElement);
        if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && (document.activeElement === first || !d.contains(document.activeElement) || document.activeElement === this.headOf(this.cur))) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
  }

  headOf(id) { return id && this.secs[id] && this.secs[id].querySelector('.ab-h'); }
  get isOpen() { return !!(this.dlg && this.dlg.open); }

  // 章の中身・番号・前後のボタンを、その章に
  show(id) {
    for (const k of this.ids) this.secs[k].hidden = k !== id;
    this.cur = id;
    const i = this.ids.indexOf(id), n = this.ids.length;
    const name = (k) => (this.secs[k].querySelector('.ab-h') || {}).textContent || k;
    const z = this.ids[0] === 'intro' ? 0 : 1;   // 試作70：自己紹介があれば 00 から
    const no = (j) => String(j + z).padStart(2, '0');
    this.nEl.textContent = `${no(i)} / ${String(n - 1 + z).padStart(2, '0')}`;
    const set = (b, k, dir) => {
      b.hidden = !k;
      if (!k) return;
      const j = this.ids.indexOf(k);
      b.innerHTML = dir < 0
        ? `<svg class="arr-l" viewBox="0 0 10 10" aria-hidden="true"><path d="M10 5H1M4.6 1.4 1 5l3.6 3.6"/></svg><span class="ab-pn">${no(j)}</span>${name(k)}`
        : `<span class="ab-pn">${no(j)}</span>${name(k)}<svg class="arr-r" viewBox="0 0 10 10" aria-hidden="true"><path d="M0 5h9M5.4 1.4 9 5l-3.6 3.6"/></svg>`;
      b.setAttribute('aria-label', `${dir < 0 ? '前' : '次'}の章：${name(k)}`);
    };
    set(this.prevB, this.ids[i - 1], -1);
    set(this.nextB, this.ids[i + 1], 1);
    this.dlg.setAttribute('aria-labelledby', `ab-h-${id}`);
    this.body.scrollTop = 0;
    try { history.replaceState(history.state, '', `#${id}`); } catch { /* */ }
  }

  open(id, opener = null) {
    if (!this.dlg || !this.secs[id]) return;
    if (this.isOpen) { this.go(id); return; }
    this.opener = opener || document.activeElement;
    gsap.killTweensOf([this.inEl, this.nEl, this.body, this]);
    this.show(id);
    this.dlg.showModal();
    requestAnimationFrame(() => this.dlg.classList.add('is-in'));
    document.documentElement.classList.add('ab-dlg-open');
    this.lenis && this.lenis.stop();
    const h = this.headOf(id);
    if (h) h.focus({ preventScroll: true });
    if (this.still) { this.v = 1; this.onChange(); gsap.set(this.inEl, { clearProps: 'all' }); return; }
    gsap.fromTo(this.inEl, { opacity: 0, y: this.mobile ? 40 : 16 }, { opacity: 1, y: 0, duration: this.mobile ? 0.4 : 0.36, ease: 'power3.out', clearProps: 'transform' });
    gsap.to(this, { v: 1, duration: 0.5, ease: 'power2.out', onUpdate: this.onChange });
  }

  // 開いたまま、別の章へ（中身だけ静かに入れ替える）
  go(id) {
    if (!this.secs[id] || id === this.cur) return;
    const dir = this.ids.indexOf(id) > this.ids.indexOf(this.cur) ? 1 : -1;
    const swap = () => { this.show(id); const h = this.headOf(id); if (h && this.dlg.contains(document.activeElement) && !document.activeElement.matches('button')) h.focus({ preventScroll: true }); };
    if (this.still) { swap(); return; }
    gsap.killTweensOf(this.body);
    gsap.timeline()
      .to(this.body, { opacity: 0, x: -10 * dir, duration: 0.15, ease: 'power1.in' })
      .add(swap)
      .fromTo(this.body, { opacity: 0, x: 12 * dir }, { opacity: 1, x: 0, duration: 0.32, ease: 'power2.out', clearProps: 'transform,opacity' });
  }

  step(d) {
    const i = this.ids.indexOf(this.cur) + d;
    if (i >= 0 && i < this.ids.length) this.go(this.ids[i]);
  }

  close({ instant = false } = {}) {
    if (!this.isOpen) return Promise.resolve();
    const done = () => {
      if (this.dlg.open) this.dlg.close();
      document.documentElement.classList.remove('ab-dlg-open');
      gsap.set(this.inEl, { clearProps: 'all' });
      try { history.replaceState(history.state, '', location.pathname + location.search); } catch { /* */ }
      this.lenis && this.lenis.start();
      const o = this.opener;
      this.opener = null;
      if (o && o.isConnected && !instant) o.focus({ preventScroll: true });
    };
    gsap.killTweensOf([this.inEl, this.nEl, this.body, this]);
    this.dlg.classList.remove('is-in');
    if (instant || this.still) { this.v = 0; this.onChange(); done(); return Promise.resolve(); }
    gsap.to(this, { v: 0, duration: 0.35, ease: 'power2.inOut', onUpdate: this.onChange });
    return new Promise((res) => gsap.to(this.inEl, { opacity: 0, y: this.mobile ? 30 : 8, duration: 0.24, ease: 'power2.in', onComplete: () => { done(); res(); } }));
  }

  destroy() {
    this.ac.abort();
    if (!this.dlg) return;
    gsap.killTweensOf([this.inEl, this.nEl, this.body, this]);
    if (this.dlg.open) this.dlg.close();
    document.documentElement.classList.remove('ab-dlg-open', 'ab-modal-on');
  }
}
