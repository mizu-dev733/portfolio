// 紙の試し塗り（試作27 → 試作28 で円に → 試作39 でページと同じ描き方に → 試作46 で試作28 の見た目に戻す）：紙の切り替えボタンの小さな円 2 つ
// 円の中は、その紙で、その紙の性質が小さく動いている（試し塗り）
//   A＝コールドプレス：凹凸のある紙に藍がゆっくりにじみ、縁に顔料がたまって乾く（紙の凹凸・繊維がはっきり見える）
//   B＝蝋引き：平らで艶のある紙に、藍の水の小さな玉が乗って揺れ、なでるとはじかれる
// Canvas 2D だけ（1 つ 約 40px × dpr。WebGL・映り込みの画は使わない）。見えている間だけ 30fps で描く。動きを減らす設定では 1 枚の絵で止める
// 2 か所（FV とフッター）の円は、紙ごとに 1 枚だけ描いて両方へ写す（同期。どちらでなでても両方に出る。試作39 から）
// 試作71（みずさん 12/11「水滴の感じやにじみの感じが今と違いすぎる」）：中の水滴・にじみを、トップの本物の描画から撮った画に（tools/swatch71.py・swatch71_build.py → public/swatch/）。
//   紙の地は今の描き方のまま（みずさん「紙はいまのままでいい」）。その上に重ねる水だけ本物に。
//   A：本物のにじみが広がって乾くまでの 8 コマ（a-strip、藍の透け具合）を紙に乗算で。最初に 1 回と、押す・ポインタが乗ったときに流す（コマの間は重ねてなめらかに）。
//   B：本物の滴 1 つ（b-bead、透明なレンズ・縁・影ごと）を、今までの玉の位置・揺れ・はじかれる動きのまま描く。
//   画（合わせて 18KB ほど）が届くまでと、読めなかったときは今までの描き方。Retina（3 倍）でも粗くならないよう、円の画は 3 倍まで
const ASSET = (n) => `${import.meta.env.BASE_URL}swatch/${n}.webp`;
let assetsP = null;
const loadAssets = () => (assetsP ||= Promise.all(['a-strip', 'b-bead'].map((n) => fetch(ASSET(n))
  .then((r) => { if (!r.ok) throw new Error(`${r.status} ${n}`); return r.blob(); }).then((b) => createImageBitmap(b))))
  .then(([aStrip, bBead]) => ({ aStrip, bBead })));
// A のコマを撮った時刻（秒。tools/swatch71.py。0 コマ目は落とす前の紙）
const A_T = [0, 0.15, 0.4, 0.8, 1.4, 2.4, 4.0, 7.0];
const BEAD_K = 3.5;   // b-bead の画の幅 ÷ 滴の半径

const INK = [0x2a, 0x45, 0x70];
const K = INK.map((v) => -Math.log(v / 255));   // 藍の吸収（幕と同じ考え方）

// 小さな値ノイズ（円ごとに種を変える）
function makeNoise(seed) {
  const P = new Float32Array(256 * 256);
  let s = seed * 9301 + 49297;
  for (let i = 0; i < P.length; i++) { s = (s * 9301 + 49297) % 233280; P[i] = s / 233280; }
  const at = (x, y) => P[((y & 255) << 8) | (x & 255)];
  const n = (x, y) => {
    const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
    const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
    const a = at(xi, yi), b = at(xi + 1, yi), c = at(xi, yi + 1), d = at(xi + 1, yi + 1);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  };
  return (x, y, oct = 3) => { let v = 0, a = 0.5, f = 1; for (let i = 0; i < oct; i++) { v += a * n(x * f, y * f); f *= 2.03; a *= 0.5; } return v / (1 - Math.pow(0.5, oct)); };
}

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

class Swatch {
  // btns：この紙の円（2 か所）。見えない canvas に 1 枚描いて、それぞれの円へ写す
  constructor(btns, kind, seed) {
    this.btns = btns;
    this.kind = kind;
    this.cv = document.createElement('canvas');
    this.ctx = this.cv.getContext('2d');
    this.seed = seed;
    this.ptr = null;          // 円の中の指（CSS px）
    this.ptrBtn = null;
    this.lastPtr = 0;
    this.t = 0;
    btns.forEach((btn) => {
      btn.addEventListener('pointermove', (e) => this.move(e, btn));
      btn.addEventListener('pointerenter', (e) => { this.move(e, btn); if (this.real && this.kind === 'a' && this.t - this.aT0 > A_T[7] * 0.6) this.playA(); });
      btn.addEventListener('pointerleave', () => { if (this.ptrBtn === btn) { this.ptr = null; this.ptrBtn = null; this.lastPtr = 0; } });
    });
    this.resize();
    this.real = null;
    loadAssets().then((a) => { this.real = a; this.playA(true); if (this.stillMode) this.still(); else this.draw(); this.blit(); }).catch(() => {});
  }

  // 試作71：A の本物のにじみを流す（first：落とす前の紙から。あとは乾いた跡から、ぬれた 1 コマ目へすっと戻して）
  playA(first = false) {
    if (this.kind !== 'a') return;
    this.aT0 = this.t + (first ? 0.3 : 0);
    this.aFrom = first ? 0 : 7;
  }

  resize() {
    const S = this.btns.reduce((m, b) => m || b.clientWidth, 0) || 40;
    const dpr = Math.min(3, window.devicePixelRatio || 1);   // 試作71：2 → 3（Retina で粗くならないよう）
    const W = Math.round(S * dpr);
    if (this.S === S && this.W === W) return;
    this.S = S; this.dpr = dpr; this.W = W;
    this.cv.width = W; this.cv.height = W;
    this.btns.forEach((b) => { const c = b.querySelector('canvas'); c.width = W; c.height = W; });
    this.img = this.ctx.createImageData(W, W);
    if (this.kind === 'a') this.buildA(); else this.buildB();
  }

  move(e, btn) {
    const r = btn.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width * this.S, y = (e.clientY - r.top) / r.height * this.S;
    const prev = this.ptrBtn === btn ? this.ptr : null;
    this.ptrBtn = btn;
    this.ptr = { x, y, vx: prev ? x - prev.x : 0, vy: prev ? y - prev.y : 0 };
  }

  // ---- 紙A：コールドプレス ----
  buildA() {
    const W = this.W, d = this.dpr, nz = makeNoise(this.seed);
    const h = new Float32Array(W * W), base = new Float32Array(W * W * 3), alpha = new Float32Array(W * W), edgeN = new Float32Array(W * W);
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
      const cx = x / d, cy = y / d;
      // 凹凸：4px ほどの丘と、こまかい目
      h[y * W + x] = nz(cx / 5, cy / 5, 3) * 0.8 + nz(cx / 1.6 + 40, cy / 1.6, 2) * 0.2;
      edgeN[y * W + x] = nz(cx / 6 + 90, cy / 6 + 20, 3);
    }
    const S = this.S;
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
      const i = y * W + x;
      const hx = h[y * W + Math.min(W - 1, x + 1)] - h[y * W + Math.max(0, x - 1)];
      const hy = h[Math.min(W - 1, y + 1) * W + x] - h[Math.max(0, y - 1) * W + x];
      // 左上からの光
      const lit = 1 + (-hx - hy) * 0.26 * d + (h[i] - 0.5) * 0.04;
      const cx = x / d, cy = y / d;
      // 円の窓（縁はなめらかに 1px で抜く）
      const e = S / 2 - Math.hypot(cx - S / 2, cy - S / 2);
      alpha[i] = smooth(-0.1, 0.8, e);
      const warm = 0.985 + (edgeN[i] - 0.5) * 0.02;
      base[i * 3] = 249 * lit * warm; base[i * 3 + 1] = 246 * lit * warm; base[i * 3 + 2] = 239 * lit;
    }
    this.h = h; this.base = base; this.alpha = alpha; this.edgeN = edgeN;
    this.srcs = [];
    this.nextAuto = 0.4;
  }

  addSrc(x, y, rMax, amt, tau, life, touch = false) {
    // 指の跡は 5 つまで（ひとりでに落ちた 1 滴は消さない）
    const mine = this.srcs.filter((s) => s.touch === touch);
    if (mine.length >= (touch ? 7 : 3)) this.srcs.splice(this.srcs.indexOf(mine[0]), 1);
    this.srcs.push({ x, y, rMax, amt, tau, life, touch, t0: this.t, seed: Math.random() * 50 });
  }

  stepA(dt) {
    const S = this.S;
    // ひとりでに：ときどき 1 滴落ちて、ゆっくりにじんで、乾いて薄れる
    if (this.t >= this.nextAuto) {
      const first = this.nextAuto < 1;
      this.addSrc(first ? S * 0.46 : S * (0.3 + Math.random() * 0.4), first ? S * 0.5 : S * (0.3 + Math.random() * 0.4), S * (0.2 + Math.random() * 0.1), 0.9, 1.6, 6.5);
      this.nextAuto = this.t + 3.2 + Math.random() * 1.6;
    }
    // なでると：指の跡に水が乗って、円の中だけにじむ
    if (this.ptr && this.t - this.lastPtr > 0.12) {
      const sp = Math.hypot(this.ptr.vx, this.ptr.vy);
      if (sp > 0.4 || !this.lastPtr) {
        this.addSrc(this.ptr.x, this.ptr.y, S * (0.17 + Math.min(sp, 8) * 0.012), 0.8, 0.45, 4.5, true);
        this.lastPtr = this.t;
        this.ptr.vx = this.ptr.vy = 0;
      }
    }
    this.srcs = this.srcs.filter((s) => this.t - s.t0 < s.life);
  }

  drawA() {
    const W = this.W, d = this.dpr, px = this.img.data, h = this.h, base = this.base, alpha = this.alpha, en = this.edgeN;
    const srcs = this.srcs.map((s) => {
      const a = this.t - s.t0;
      const grow = 1 - Math.exp(-a / s.tau);
      // 乾く：寿命の後半で、濃さが乾いた跡（3 割）へ、最後に消える
      const dry = smooth(s.life * 0.45, s.life * 0.8, a);
      const gone = 1 - smooth(s.life * 0.8, s.life, a);
      return { x: s.x * d, y: s.y * d, r: s.rMax * grow * d, amt: s.amt * (1 - dry * 0.6) * gone, rim: 1 - dry * 0.5, wet: 1 - dry, sd: s.seed };
    });
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
      const i = y * W + x;
      // 重なった水は 1 つの水たまりになる：水際は全部をまとめた外側だけ（中に輪を作らない）
      let F = -1e9, amt = 0, rimK = 0;
      for (let k = 0; k < srcs.length; k++) {
        const s = srcs[k];
        if (s.r <= 0 || s.amt <= 0) continue;
        const dx = x - s.x, dy = y - s.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        // 水際は紙の目に沿ってでこぼこ
        const edge = s.r - dist + (en[i] - 0.5) * s.r * 0.55 + (h[i] - 0.5) * 2 * d;
        if (edge <= -1.5 * d) continue;
        // なめらかな和集合（つなぎ目がくびれない）
        if (F < -1e8) F = edge; else { const kk = 2.5 * d, hh = Math.max(kk - Math.abs(F - edge), 0) / kk; F = Math.max(F, edge) + hh * hh * kk * 0.25; }
        if (edge > -0.6 * d) { amt = Math.max(amt, s.amt); rimK = Math.max(rimK, s.rim); }
      }
      let dens = 0;
      if (F > -0.6 * d && amt > 0) {
        const inside = smooth(-0.6 * d, 0.8 * d, F);
        const rim = Math.exp(-Math.max(F, 0) / (1.6 * d)) * inside * rimK;
        dens = amt * inside * (0.5 + rim * 0.8);
      }
      let r = base[i * 3], g = base[i * 3 + 1], b = base[i * 3 + 2];
      if (dens > 0) {
        // 顔料は谷に沈む（粒状化）
        const gran = 0.8 + (1 - h[i]) * 0.4;
        const D = Math.min(dens, 1.6) * gran;
        r *= Math.exp(-K[0] * D); g *= Math.exp(-K[1] * D); b *= Math.exp(-K[2] * D);
      }
      const o = i * 4;
      px[o] = r; px[o + 1] = g; px[o + 2] = b; px[o + 3] = alpha[i] * 255;
    }
    this.ctx.putImageData(this.img, 0, 0);
  }

  // ---- 紙B：蝋引き ----
  buildB() {
    const W = this.W, d = this.dpr, nz = makeNoise(this.seed + 7), S = this.S;
    const c = document.createElement('canvas');
    c.width = W; c.height = W;
    const g = c.getContext('2d');
    const im = g.createImageData(W, W), px = im.data;
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
      const cx = x / d, cy = y / d, i = (y * W + x) * 4;
      // 平らで、斜めに淡い艶の帯。うすい蝋のむらと、ゆるい折れ目
      const t = (cx + cy * 0.8) / (S * 1.8);
      const sheen = Math.exp(-Math.pow((t - 0.42) * 6, 2)) * 0.05 + Math.exp(-Math.pow((t - 0.62) * 14, 2)) * 0.025;
      const wax = (nz(cx / 9, cy / 9, 2) - 0.5) * 0.025;
      const crease = Math.exp(-Math.pow((cx * 0.35 - cy + S * 0.78) / 0.9, 2)) * 0.035;
      const v = 1 + sheen + wax - crease * 0.5;
      // 円の窓（縁はなめらかに 1px で抜き、内側にうすい切り口の影）
      const e = S / 2 - Math.hypot(cx - S / 2, cy - S / 2);
      const cut = Math.exp(-Math.pow((e - 0.9) / 0.6, 2)) * 0.05;
      const vv = v - cut;
      px[i] = 232 * vv; px[i + 1] = 233 * vv; px[i + 2] = 228 * vv;
      px[i + 3] = 255 * smooth(-0.1, 0.8, e);
    }
    g.putImageData(im, 0, 0);
    this.paperB = c;
    this.beads = [];
    const n = [[0.4, 0.44, 0.13], [0.64, 0.62, 0.09], [0.6, 0.3, 0.06]];
    n.forEach(([x, y, r]) => this.addBead(x * S, y * S, r * S, false));
    this.nextAuto = 2.8;
  }

  addBead(x, y, r, land = true) {
    if (this.beads.length > 5) this.beads.shift();
    this.beads.push({ x, y, r, vx: 0, vy: 0, ph: Math.random() * 6.28, wob: land ? 1 : 0.15, sc: land ? 0 : 1, born: this.t });
  }

  stepB(dt) {
    const S = this.S, p = this.ptr;
    if (this.t >= this.nextAuto) {
      // ときどき小さな 1 滴が落ちて、弾んで玉になる
      this.addBead(S * (0.32 + Math.random() * 0.36), S * (0.32 + Math.random() * 0.36), S * (0.05 + Math.random() * 0.05));
      this.nextAuto = this.t + 3.5 + Math.random() * 2;
    }
    for (const b of this.beads) {
      b.sc += (1 - b.sc) * Math.min(1, dt * 9);
      // 紙はほんの少し傾いていて、玉はゆっくり滑る。指が近いと、はじかれて逃げる
      b.vx += Math.sin(this.t * 0.4 + b.ph) * 0.4 * dt;
      b.vy += Math.cos(this.t * 0.33 + b.ph) * 0.4 * dt;
      if (p) {
        const dx = b.x - p.x, dy = b.y - p.y, dist = Math.hypot(dx, dy) || 1, reach = b.r + S * 0.2;
        if (dist < reach) {
          const f = (1 - dist / reach) * 260;
          b.vx += dx / dist * f * dt + p.vx * 4 * dt;
          b.vy += dy / dist * f * dt + p.vy * 4 * dt;
          b.wob = Math.min(1.2, b.wob + dt * 5);
        }
      }
      b.vx *= Math.exp(-dt * 3.2); b.vy *= Math.exp(-dt * 3.2);
      b.x += b.vx * dt; b.y += b.vy * dt;
      // 円の縁で跳ね返る
      const R = S / 2 - b.r - 2, ox = b.x - S / 2, oy = b.y - S / 2, od = Math.hypot(ox, oy);
      if (od > R && od > 0) {
        const nx = ox / od, ny = oy / od, vn = b.vx * nx + b.vy * ny;
        b.x = S / 2 + nx * R; b.y = S / 2 + ny * R;
        if (vn > 0) { b.vx -= nx * vn * 1.5; b.vy -= ny * vn * 1.5; }
        b.wob += 0.3;
      }
      b.wob += (0.15 - b.wob) * Math.min(1, dt * 1.6);
    }
    // 玉どうしが触れたら、1 つにまとまる（面積を足す）
    for (let i = 0; i < this.beads.length; i++) for (let j = i + 1; j < this.beads.length; j++) {
      const a = this.beads[i], b = this.beads[j];
      if (a.sc < 0.9 || b.sc < 0.9) continue;
      if (Math.hypot(a.x - b.x, a.y - b.y) < (a.r + b.r) * 0.8) {
        const A = a.r * a.r, B = b.r * b.r;
        a.x = (a.x * A + b.x * B) / (A + B); a.y = (a.y * A + b.y * B) / (A + B);
        a.r = Math.min(S * 0.2, Math.sqrt(A + B)); a.wob = 1; a.vx = (a.vx + b.vx) / 2; a.vy = (a.vy + b.vy) / 2;
        this.beads.splice(j, 1); j--;
      }
    }
  }

  drawB() {
    const g = this.ctx, d = this.dpr;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, this.W, this.W);
    g.drawImage(this.paperB, 0, 0);
    g.setTransform(d, 0, 0, d, 0, 0);
    for (const b of this.beads) {
      const w = Math.sin(this.t * 9 + b.ph) * 0.09 * b.wob + Math.sin(this.t * 2.1 + b.ph) * 0.03;
      const sc = b.sc * (b.sc < 1 ? 1 + (1 - b.sc) * 0.3 : 1);
      const rx = b.r * sc * (1 + w), ry = b.r * sc * (1 - w);
      if (rx < 0.3) continue;
      // 影（右下に、紙に落ちる）
      g.fillStyle = 'rgba(30, 40, 60, 0.1)';
      g.beginPath(); g.ellipse(b.x + rx * 0.22, b.y + ry * 0.3, rx * 1.02, ry * 0.98, 0, 0, 6.2832); g.fill();
      // 水の玉：縁は濃く、光の反対側（右下）は光が集まって明るい
      const body = g.createRadialGradient(b.x + rx * 0.25, b.y + ry * 0.3, 0, b.x, b.y, Math.max(rx, ry));
      body.addColorStop(0, 'rgba(110, 138, 180, 0.42)');
      body.addColorStop(0.7, 'rgba(56, 84, 128, 0.62)');
      body.addColorStop(1, 'rgba(34, 54, 90, 0.82)');
      g.fillStyle = body;
      g.beginPath(); g.ellipse(b.x, b.y, rx, ry, 0, 0, 6.2832); g.fill();
      // 映り込み（左上の白い光）
      g.fillStyle = 'rgba(255, 255, 255, 0.6)';
      g.beginPath(); g.ellipse(b.x - rx * 0.4, b.y - ry * 0.42, rx * 0.18, ry * 0.11, -0.6, 0, 6.2832); g.fill();
    }
  }

  // ---- 試作71：本物の画で描く ----
  drawRealA() {
    const g = this.ctx, W = this.W, a = this.real.aStrip, fw = a.width / 8, fh = a.height;
    // 紙（今の見本の紙A。にじみのない地）は 1 回だけ作っておく
    if (!this.paperA || this.paperA.width !== W) {
      const c = (this.paperA = document.createElement('canvas')); c.width = W; c.height = W;
      const im = c.getContext('2d').createImageData(W, W), px = im.data;
      for (let i = 0; i < W * W; i++) { px[i * 4] = this.base[i * 3]; px[i * 4 + 1] = this.base[i * 3 + 1]; px[i * 4 + 2] = this.base[i * 3 + 2]; px[i * 4 + 3] = this.alpha[i] * 255; }
      c.getContext('2d').putImageData(im, 0, 0);
      this.inkA = document.createElement('canvas'); this.inkA.width = W; this.inkA.height = W;
    }
    // にじみ（藍の透け具合）：今のコマと次のコマを重ねて 1 枚に
    const e = this.t - this.aT0, k0 = this.aFrom;
    const ink = this.inkA.getContext('2d');
    const put = (k, al) => { ink.globalAlpha = al; ink.drawImage(a, k * fw, 0, fw, fh, 0, 0, W, W); };
    ink.globalAlpha = 1;
    if (e < 0) put(k0, 1);
    else if (k0 === 7 && e < 0.25) { put(7, 1); put(1, smooth(0, 0.25, e)); }   // 乾いた跡から、ぬれた 1 コマ目へすっと移る
    else {
      let k = k0 === 7 ? 1 : 0;
      while (k < 7 && e >= A_T[k + 1]) k++;
      put(k, 1);
      if (k < 7) put(k + 1, Math.max(0, Math.min(1, (e - A_T[k]) / (A_T[k + 1] - A_T[k]))));
    }
    ink.globalAlpha = 1;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, W, W);
    g.drawImage(this.paperA, 0, 0);
    g.globalCompositeOperation = 'multiply';
    g.drawImage(this.inkA, 0, 0);
    g.globalCompositeOperation = 'destination-in';   // 円の外へはみ出さない（紙の円の形で抜く）
    g.drawImage(this.paperA, 0, 0);
    g.globalCompositeOperation = 'source-over';
  }

  drawRealB() {
    const g = this.ctx, d = this.dpr, bead = this.real.bBead;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, this.W, this.W);
    g.drawImage(this.paperB, 0, 0);   // 紙は今の見本の紙B のまま
    g.setTransform(d, 0, 0, d, 0, 0);
    g.imageSmoothingQuality = 'high';
    for (const b of this.beads) {
      const w = Math.sin(this.t * 9 + b.ph) * 0.09 * b.wob + Math.sin(this.t * 2.1 + b.ph) * 0.03;
      const sc = b.sc * (b.sc < 1 ? 1 + (1 - b.sc) * 0.3 : 1);
      const rx = b.r * sc * (1 + w), ry = b.r * sc * (1 - w);
      if (rx < 0.3) continue;
      g.drawImage(bead, b.x - rx * BEAD_K / 2, b.y - ry * BEAD_K / 2, rx * BEAD_K, ry * BEAD_K);
    }
  }

  draw() {
    if (this.real) { if (this.kind === 'a') this.drawRealA(); else this.drawRealB(); }
    else if (this.kind === 'a') this.drawA(); else this.drawB();
  }

  // ---- 押したとき：A は真ん中に一滴落ちて円いっぱいに藍がにじむ／B は玉がはじけて跳ね、真ん中に 1 滴落ちる ----
  press() {
    const S = this.S;
    if (this.kind === 'a') { if (this.real) this.playA(); else this.addSrc(S * 0.5, S * 0.5, S * 0.75, 1.1, 0.35, 3.5); }
    else {
      this.beads.forEach((b) => { b.wob = 1.4; b.vx += (Math.random() - 0.5) * 60; b.vy += (Math.random() - 0.5) * 60; });
      this.addBead(S * 0.5, S * 0.5, S * 0.15);
    }
  }

  step(dt, show) {
    this.t += dt;
    if (this.kind === 'a') { if (!this.real) this.stepA(dt); } else this.stepB(dt);
    this.draw();
    this.blit(show);
  }

  // 見えない 1 枚を、それぞれの円へ写す（show：見えている円だけ。省くと全部）
  blit(show) {
    for (const b of this.btns) {
      if (show && !show(b)) continue;
      const g = b.querySelector('canvas').getContext('2d');
      g.clearRect(0, 0, this.W, this.W);
      g.drawImage(this.cv, 0, 0);
    }
  }

  // 動きを減らす設定：落ち着いた 1 枚（A はにじみきった跡、B は玉が 3 つ）
  still() {
    this.stillMode = true;
    if (this.real) {
      if (this.kind === 'a') { this.aT0 = -99; this.aFrom = 0; }
      this.draw(); this.blit(); return;
    }
    if (this.kind === 'a') {
      this.srcs = [];
      this.t = 4;
      this.addSrc(this.S * 0.46, this.S * 0.5, this.S * 0.27, 0.9, 0.5, 99);
      this.t += 3;
      this.drawA();
    } else this.drawB();
    this.blit();
  }
}

export class Swatches {
  constructor(groups, { still = false } = {}) {
    this.list = [];
    this.groups = groups;
    this.still = still;
    const of = (k) => groups.flatMap((grp) => [...grp.querySelectorAll(`.ps-sw[data-paper="${k}"]`)]);
    ['a', 'b'].forEach((k, i) => { const btns = of(k); if (btns.length) this.list.push(new Swatch(btns, k, 11 + i * 2)); });
    this.visible = new Set();
    this.io = new IntersectionObserver((es) => {
      es.forEach((e) => (e.isIntersecting ? this.visible.add(e.target) : this.visible.delete(e.target)));
      this.kick();
    }, { rootMargin: '40px' });
    groups.forEach((g) => this.io.observe(g));
    document.addEventListener('visibilitychange', () => this.kick());
    addEventListener('resize', () => { this.list.forEach((s) => s.resize()); if (this.still) this.list.forEach((s) => s.still()); });
    this.raf = 0;
    this.last = 0;
    this.acc = 0;
    if (still) this.list.forEach((s) => s.still());
    else this.list.forEach((s) => s.step(0));
    this.shown = (b) => this.visible.has(b.closest('.paper-switch'));
  }

  kick() {
    if (this.still || this.raf || document.hidden || !this.visible.size) return;
    this.last = performance.now();
    const loop = (now) => {
      if (document.hidden || !this.visible.size) { this.raf = 0; return; }
      this.raf = requestAnimationFrame(loop);
      // 30fps で十分（小さいので）
      this.acc += now - this.last; this.last = now;
      if (this.acc < 32) return;
      const dt = Math.min(0.1, this.acc / 1000); this.acc = 0;
      this.list.forEach((s) => s.step(dt, this.shown));
    };
    this.raf = requestAnimationFrame(loop);
  }

  press(p) {
    if (this.still) return;
    this.list.forEach((s) => { if (s.kind === p) s.press(); });
  }
}
