// 試作51：部屋の机の上の紙＝さっきまで見ていたトップのページ。試作53：紙 → 机の右のモニターの画面に。
// 画面の位置は Blender から書き出した 4 隅（blender-lab/portfolio-room/v5build/marks.json。球の中心＝パノラマを撮ったカメラから、m）。
// ページの画は tools/desk53.py で撮っておいたトップ（紙A・紙B × PC・スマホ、画面の高さの半分ずつ）から、押したときのスクロールに近い 1 枚を選び、
// 押した所に入り込んだ滴を描き足す（紙A＝藍のにじみ、紙B＝小さな玉）。紙のうち、ページが載る所は周りに少し余白を残す。
import { DESK_TILES } from './desk-tiles.js';

export const DESK = {
  // 試作53：机の紙 → 右のモニター（黒い細いベゼル）の画面。左下・右下・左上（画面の uv の (0,0)・(1,0)・(0,1)）。
  //   three.js の向き（x＝Blender の -x、y＝上、z＝窓の方）。blender-lab/portfolio-room/v5build/marks.json（export_marks_v5.py）
  //   前（試作51、画板の紙）：p0 [0.3687, -0.697, 2.6021]・p1 [-0.1307, -0.697, 2.5759]・p2 [0.352, -0.528, 2.9195]・size [0.5, 0.36]・margin 0.07
  p0: [-0.0519, -0.5846, 3.0073],
  p1: [-0.576, -0.5846, 2.9522],
  p2: [-0.054, -0.2894, 3.0278],
  size: [0.527, 0.296],   // m（23.8 型 16:9 の表示部）
  margin: 0,           // 画面いっぱい（ブラウザで見ているページそのまま）
};
// 入口の物（同じく marks.json）。dir：球の中心からの向き、r：見かけの半径（rad）。career＝Tivoli 風のラジオ
// 試作59（v7、blender-lab/portfolio-room/v7build/marks.json・export_marks_v7.py）：skills＝左のモニター（コードエディタ）、growth＝ラジオの下の本棚、
//   top＝右のモニター（トップへ戻る）。強み（机の筆・グラス）の目印はなくした（章をなくしたので。前：strengths [-0.683, -0.655, 2.7045] r 0.153）。前（試作57）：skills [-0.3155, -0.4439, 2.9948] r 0.1037（右のモニター）・growth [0.7045, -0.65, 2.9795] r 0.0576（机の左の積んだ本）
export const MARKS = {
  career: { dir: [1.3, -0.5965, 2.965], r: 0.0506 },
  skills: { dir: [0.275, -0.412, 3.0], r: 0.0997 },
  values: { dir: [1.31, -1.1224, 3.029], r: 0.12 },   // 試作64：前の growth（学び）と同じ本棚から「大切にしていること」
  top: { dir: [-0.315, -0.437, 2.99], r: 0.0998 },
  // 試作72（v10、blender-lab/portfolio-room/v10build/marks.json・export_marks_v10.py）：机の右（マウスの右、前の絵の具の所）のレザーの名刺ケースと名刺＝自己紹介。
  //   押す当たりは試作70 と同じ（r は前の値のまま、最小 56px）。書き出しの r は 0.0393（開いたふた・手前に寝かせた名刺まで含む）。
  //   前（試作70、v9、キーボードの左の名刺立て）：dir [0.4023, -0.6807, 2.5792]
  //   点は名刺に重ならないよう、物の中心から 34px 上（dy。ほかは大きさから決まる）
  intro: { dir: [-0.6531, -0.6751, 2.6808], r: 0.0211, min: 56, dy: -34 },
};

// 試作60：画は fetch＋createImageBitmap で（別スレッドで展開）。<img> だと最初に canvas に描いた所で、メインスレッドで展開して 0.2 秒止まっていた
//   （転換の途中で机の画面を用意するようにしたので目立った）。同じ画は 1 回だけ（deskWarm で押す前に用意しておける）
const imgs = {};
const img = (url) => {
  if (!imgs[url]) {
    imgs[url] = fetch(url).then((r) => { if (!r.ok) throw new Error(`${r.status} ${url}`); return r.blob(); }).then((b) => createImageBitmap(b));
    imgs[url].catch(() => { delete imgs[url]; });
  }
  return imgs[url];
};
const tileOf = (m, paper, sc, vh) => {
  const scC = sc * (m.vh / vh);
  return { scC, i: Math.max(0, Math.min(m[`n_${paper}`] - 1, Math.round(scC / m.step))) };
};
const tileUrl = (paper, dev, i) => `${import.meta.env.BASE_URL}desk53/${paper}-${dev}-${String(i).padStart(2, '0')}.webp`;
// 試作60：押す前に（ポインタが乗った所で）、今の所の画を展開しておく
export function deskWarm({ paper, dev, scroll = 0, vh = innerHeight }) {
  const m = DESK_TILES[dev];
  if (!m) return;
  img(tileUrl(paper, dev, tileOf(m, paper, scroll, vh).i)).catch(() => {});
}

// トップから入ってきた道すじ（main.js の pf-trip）か、なければ選んである紙の 1 画面目
export function deskSource(mobile) {
  let trip = null;
  try { trip = JSON.parse(sessionStorage.getItem('pf-trip') || 'null'); } catch { /* */ }
  let paper = 'b';   // 試作59：紙B が標準
  try { paper = localStorage.getItem('pf-paper') === 'a' ? 'a' : 'b'; } catch { /* */ }
  if (trip && (trip.paper === 'a' || trip.paper === 'b')) paper = trip.paper;
  return { paper, dev: mobile ? 'sp' : 'pc', trip };
}

// ページの画（canvas）と、紙の上で載る所（uv の四角）、ページの紙の色
export async function deskPage({ paper, dev, trip, vw = innerWidth, vh = innerHeight }) {
  const m = DESK_TILES[dev];
  const sc = trip ? trip.scroll || 0 : 0;
  // その人の画面の高さに対する割合で、撮った画面に置き換える（章の高さは画面の高さで決まっている所が多い）
  const { scC, i } = tileOf(m, paper, sc, vh);
  const im = await img(tileUrl(paper, dev, i));
  // 少し大きく描く（滴の縁がなめらかになるように）
  const S = dev === 'pc' ? 1.5 : 1.6;
  // 試作53：PC のページ（16:10）は画面（16:9）いっぱいに、上下を少し切って載せる（cut：切る高さの割合、上下それぞれ）
  const sa = DESK.size[0] / DESK.size[1];
  const cut = dev === 'pc' ? Math.max(0, (1 - (m.w / m.h) / sa) / 2) : 0;
  const W = Math.round(m.w * S), H = Math.round(m.h * S * (1 - 2 * cut));
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  // CPU で描く（GPU の canvas だと、にじみの描き方を初めて使うときにシェーダーの用意で 0.2 秒止まり、転換の最初のコマが落ちていた。試作52）
  const x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(im, 0, im.height * cut, im.width, im.height * (1 - 2 * cut), 0, 0, W, H);
  // ページの紙の色：明るい方の画素の中ほど（文字や絵を避ける）
  const bg = paperColor(x, W, H);
  if (trip && trip.r) {
    // 押した所（pf-trip の y はページの上からの位置）→ 撮った画の位置（その人の画面の割合で。撮った画は i × step の所から）
    const k = W / vw;
    const px = trip.x * k;
    const py = (((trip.y - sc) / vh + (scC - i * m.step) / m.vh) - cut) / (1 - 2 * cut) * H;
    const r = Math.max(trip.r * k, 3);
    if (paper === 'a') bleed(x, px, py, r * 1.6);
    else bead(x, px, py, r);
  }
  const ar = W / H, pa = DESK.size[0] / DESK.size[1];
  const mg = DESK.margin;
  // 画面（横長）の中に、ページの比率のまま収める（スマホのページは真ん中に細く。左右は紙の色＝何もない画面）
  let w = 1 - (2 * mg) / pa, h = w * pa / ar;
  if (h > 1 - 2 * mg) { h = 1 - 2 * mg; w = (h * ar) / pa; }
  const rect = [(1 - w) / 2, (1 - h) / 2, (1 + w) / 2, (1 + h) / 2];
  return { canvas: c, rect, bg, tile: i };
}

function paperColor(x, W, H) {
  const d = x.getImageData(0, 0, W, H).data;
  const px = [];
  for (let k = 0; k < 400; k++) {
    const u = ((k * 7919) % W), v = ((k * 104729) % H);
    const o = (v * W + u) * 4;
    px.push([d[o], d[o + 1], d[o + 2], d[o] + d[o + 1] + d[o + 2]]);
  }
  px.sort((a, b) => b[3] - a[3]);
  const top = px.slice(20, 160);
  const m = [0, 1, 2].map((j) => top.reduce((s, p) => s + p[j], 0) / top.length / 255);
  return m;
}

// 紙A：藍のにじみ（いくつかの丸が重なって広がり、縁に顔料がたまって少し濃い）
function bleed(x, cx, cy, r) {
  x.save();
  x.globalCompositeOperation = 'multiply';
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let k = 0; k < 7; k++) {
    const a = rnd() * Math.PI * 2, d = r * 0.45 * rnd();
    const bx = cx + Math.cos(a) * d, by = cy + Math.sin(a) * d * 0.9;
    const br = r * (0.55 + 0.5 * rnd());
    const g = x.createRadialGradient(bx, by, br * 0.1, bx, by, br);
    g.addColorStop(0, 'rgba(128,154,200,0.32)');
    g.addColorStop(0.7, 'rgba(108,136,188,0.38)');
    g.addColorStop(0.9, 'rgba(80,108,166,0.5)');
    g.addColorStop(1, 'rgba(80,108,166,0)');
    x.fillStyle = g;
    x.beginPath(); x.arc(bx, by, br, 0, Math.PI * 2); x.fill();
  }
  x.restore();
}

// 紙B：小さな玉。試作59（みずさん 12/10「灰色の平たい円に見える」）：本物の滴に近く、
//   中は下の文字を拡大して少しゆがめて映す（屈折）・紙に落ちる薄い影・縁の細い暗い線・左上の白い照り。canvas 2D の drawImage だけ（1 回、軽い）
function bead(x, cx, cy, r) {
  const W = x.canvas.width, H = x.canvas.height;
  const s = Math.ceil(r * 2 + 4);
  const sx = Math.max(0, Math.round(cx - s / 2)), sy = Math.max(0, Math.round(cy - s / 2));
  const t = document.createElement('canvas'); t.width = s; t.height = s;
  const tx = t.getContext('2d', { willReadFrequently: true });   // 試作60：CPU で（GPU の canvas だと初めて使う所で 0.1 秒ほど止まっていた）
  tx.drawImage(x.canvas, sx, sy, Math.min(s, W - sx), Math.min(s, H - sy), 0, 0, Math.min(s, W - sx), Math.min(s, H - sy));
  x.save();
  // 紙に落ちる影（右下へ少し）
  let g = x.createRadialGradient(cx + r * 0.22, cy + r * 0.3, r * 0.5, cx + r * 0.22, cy + r * 0.3, r * 1.2);
  g.addColorStop(0, 'rgba(40,36,30,0.16)'); g.addColorStop(1, 'rgba(40,36,30,0)');
  x.fillStyle = g; x.beginPath(); x.arc(cx + r * 0.22, cy + r * 0.3, r * 1.2, 0, Math.PI * 2); x.fill();
  // 屈折：玉の中は下を 1.35 倍に拡大（縁ほど強く見えるよう 2 段）
  x.beginPath(); x.arc(cx, cy, r, 0, Math.PI * 2); x.clip();
  const lx = cx - sx, ly = cy - sy;
  for (const [k, rr] of [[1.18, 1], [1.45, 0.7]]) {
    x.save(); x.beginPath(); x.arc(cx, cy, r * rr, 0, Math.PI * 2); x.clip();
    x.drawImage(t, cx - lx * k, cy - ly * k, s * k, s * k);
    x.restore();
  }
  // 縁：内側が少し暗く、細い暗い線
  g = x.createRadialGradient(cx, cy, r * 0.6, cx, cy, r);
  g.addColorStop(0, 'rgba(60,56,50,0)'); g.addColorStop(0.82, 'rgba(60,56,50,0.12)'); g.addColorStop(0.96, 'rgba(40,36,32,0.55)'); g.addColorStop(1, 'rgba(40,36,32,0.2)');
  x.fillStyle = g; x.fillRect(cx - r, cy - r, r * 2, r * 2);
  // 照り：左上に白い小さな点、右下の縁に淡い返し
  g = x.createRadialGradient(cx - r * 0.38, cy - r * 0.42, 0, cx - r * 0.38, cy - r * 0.42, r * 0.3);
  g.addColorStop(0, 'rgba(255,255,255,0.95)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(cx - r, cy - r, r * 2, r * 2);
  g = x.createRadialGradient(cx + r * 0.35, cy + r * 0.45, 0, cx + r * 0.35, cy + r * 0.45, r * 0.45);
  g.addColorStop(0, 'rgba(255,255,255,0.35)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(cx - r, cy - r, r * 2, r * 2);
  x.restore();
}
