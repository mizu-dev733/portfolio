// 紙B（蝋引き紙）の水滴たち：紙が水を吸わないので、落ちた水はにじまずに玉になる（自前 WebGL2、追加の読み込みなし）
// 画面全体に 1 枚、ふつうの合成で重ねる canvas。滴はページ（紙）の上に乗っていて、スクロールで紙と一緒に動く。
// 形：滴ごとの場（(1 − x²)³）を足し合わせ、近い滴どうしは橋をかけて 1 つにつながる（メタボール）。
//     場から「縁までの割合 s」を出し直して、超楕円 z = H(1 − s^p)^(1/p) の高さにする → 法線は式で。
// 中：藍の水。厚い所ほど藍が濃い（Beer–Lambert）。窓の映り込み（HDRI）・縁の締まり・影と集光。
//     見出し・Say hello・About・Client work・フッターの文字と罫線は描き直して持っているので、滴の下で
//     虫眼鏡のように正立のまま拡大して透ける（小さな丸い滴ほど強く、中央で約 1.5 倍、縁へ向かって縮む）。
//     上下逆さまに映るのは HDRI の部屋の映り込みだけ（試作22、みずさんの決定「本物どおり」）。
//     試作36：部屋を明暗のはっきりした「Brown Photostudio 02」（env.js）に。小さい滴はレンズで結んだ逆さまの部屋（窓が下半分に小さく）、
//     大きい滴は正立の映り込みを縁ほど強く。景色はポインタとスクロールでわずかに回る。
//     ほかの場所では後ろが分からないので、色を掛ける（藍と縁の暗さ）＋光を足す（映り込み）だけ。
// 動き：生まれる・転がる（摩擦で止まる・小さいほど紙に引っかかる）・近づくと引き合ってくっつく（体積は保つ）。
// Say hello の大きな 1 滴も同じ滴（pin：動きは main.js が決め、ほかの滴とはくっつかない。試作21 で drop.js をやめて統合）。

import { ENV_GLSL, makeEnv } from './env.js';

const MAX = 40;
const CAP = 40;    // 毛管長（px）。シェーダの CAP と同じ
// 滴の体積：描いている形（高さ dropH）に合わせる。小さいうちは半径³、大きく平たいほど面積（半径²）に比例（試作37）
const vol = (r) => (r * r * r) / Math.sqrt(1 + (r / CAP) ** 2);
// 滴 b の、向き (ux, uy) での見えている縁までの長さ（シェーダの Rw と転がる伸びと同じ式）
function edgeR(b, ux, uy) {
  const R = b.r * Math.max(b.s, 0), a = Math.atan2(uy, ux);
  const irr = b.irr * (0.35 + 0.65 * Math.min(1, Math.max(0, (R - 8) / 60)));
  let rw = R * (1 + irr * (0.55 * Math.sin(2 * a + b.seed) + 0.35 * Math.sin(3 * a + b.seed * 2.3) + 0.2 * Math.sin(5 * a + b.seed * 4.1))
    + b.w * Math.sin(3 * a + b.ph) + b.w * 0.6 * Math.sin(2 * a - b.ph * 1.3)) * (1 + b.ex * Math.cos(2 * a) + b.ey * Math.sin(2 * a));
  const sl = Math.hypot(b.sx, b.sy);
  if (sl > 0.01) { const c = (b.sx * ux + b.sy * uy) / sl; rw /= 1 - (sl / (R + sl)) * (c < 0 ? 0.95 : 0.55) * c * c; }
  return rw;
}
function rOf(v) {
  let r = Math.max(Math.cbrt(v), 0.01);
  for (let i = 0; i < 8; i++) {
    const q = Math.sqrt(1 + (r / CAP) ** 2);
    const f = (r * r * r) / q - v, df = (3 * r * r) / q - (r ** 4) / (CAP * CAP * q * q * q);
    r = Math.max(0.01, r - f / df);
  }
  return r;
}
const NB = 8;      // 文字を描き直して持つ区画の数の上限

const VERT = `#version 300 es
in vec2 aPos; void main(){ gl_Position = vec4(aPos,0.,1.); }`;

const FRAG = `#version 300 es
precision highp float;
uniform vec2 uRes;          // CSS px
uniform float uScale;       // canvas px / CSS px
uniform float uScroll;      // 今のスクロール（px）
uniform int uN;
uniform vec4 uB[${MAX}];    // 画面の x, y（px、上から）, 半径 px, 揺れの大きさ
uniform vec4 uS[${MAX}];    // 形のたね（位相）, いびつさ, 動きの伸び x, y（px）
uniform float uPh[${MAX}];  // 揺れの位相
uniform vec2 uE[${MAX}];    // くっついた後の伸び縮み（楕円の揺れ）：大きさ×(cos 2θ, sin 2θ)。θ は伸びる向き（試作37）
uniform float uG[${MAX}];   // 試作61：形だけの大きさの倍率（About へ入る間、その水玉のまま大きくなる。見え方の大きさ Rm はそのまま）
uniform sampler2D uScene;   // ファーストビューの見出し（透明の上に墨）。ページの上端から uSceneH px まで
uniform float uSceneH;
uniform float uSceneK;      // 見出しの濃さ（ローディング中は 0）
uniform sampler2D uScene2;  // Say hello の文字（透明の上に墨）。ページの px で uScene2R（左, 上, 幅, 高さ）の範囲
uniform vec4 uScene2R;
uniform sampler2D uScene3;  // About・Client work・フッターなどの文字と罫線（1 枚に縦に並べた絵）
uniform int uNB;
uniform vec4 uBlk[${NB}];   // それぞれの画面の四角（px：左, 上, 幅, 高さ）。sticky でも合うよう毎フレーム
uniform vec4 uBlkUV[${NB}]; // 絵の中の場所（u0, v0, du, dv。v は上から）
uniform sampler2D uPaperTex; // 紙B の凹凸（water.js と同じもの。R 高さ / G 光の当たり / A 繊維）
uniform float uTile;
uniform float uPaperOn;
uniform vec3 uPaperC, uInkC;
uniform vec3 uK;            // 藍の吸収
uniform vec4 uAv;           // 作品の画の四角（画面 px：左, 上, 右, 下）。画は紙の上の札なので、滴はその下を通って見えない
out vec4 o;
${ENV_GLSL}

const float DROP_H = .36;
const float DROP_P = 3.2;
const float CAP = 40.;      // 毛管長（px）：これより大きい滴は重さでつぶれて、高さが頭打ちになり平たくなる
// 滴の高さ：小さいうちは丸い、大きいほど平たい（高さはゆっくりしか増えない）
float dropH(float R){ return DROP_H*R/sqrt(1. + (R/CAP)*(R/CAP)); }
const float T0 = .171468;   // 影の場（届く範囲 1.5R）で、縁（中心から R）での値 (1 − (1/1.5)²)³
// 形の場の届く範囲（半径の倍）。試作36 までは 1.5 で、すき間があるうちから橋がかかって引き寄せ合って見えた。1.25 にして、
// 縁が触れる直前（すき間が半径の 1 割ほど）で初めて細い首ができるように（試作37）
const float KC = 1.25;
const float T1 = .046656;   // 形の場の縁での値 (1 − (1/1.25)²)³
const vec3 L = vec3(-.47, .55, .69);

// 紙B の明るさ（water.js の紙B と同じ式）。wet：水の下では蝋の曇りが消えて、下の繊維がはっきり透ける
float paperB(vec2 p, float wet){
  if(uPaperOn < .5) return 1.;
  vec4 pt = texture(uPaperTex, vec2(p.x, p.y + uScroll)/uTile);
  float lit = pt.y*2. - 1.;
  float sheen = smoothstep(.15, .9, lit);
  return (.985 - .03*max(-lit, 0.) + .015*sheen - mix(.012, .075, wet)*pt.w - wet*.012*(1. - pt.x))/.985;
}
// 見出しの墨（分かっている所だけ）。y：墨の濃さ、x：分かっているか
vec2 scene(vec2 px){
  float dy = px.y + uScroll;
  if(dy <= uSceneH && dy >= 0.) return vec2(1., texture(uScene, vec2(px.x/uRes.x, 1. - dy/uSceneH)).a*uSceneK);
  vec2 r = (vec2(px.x, dy) - uScene2R.xy)/uScene2R.zw;
  if(uScene2R.z > 0. && r.x >= 0. && r.x <= 1. && r.y >= 0. && r.y <= 1.) return vec2(1., texture(uScene2, vec2(r.x, 1. - r.y)).a);
  for(int i=0;i<${NB};i++){
    if(i >= uNB) break;
    vec2 k = (px - uBlk[i].xy)/uBlk[i].zw;
    if(k.x >= 0. && k.x <= 1. && k.y >= 0. && k.y <= 1.) return vec2(1., texture(uScene3, vec2(uBlkUV[i].x + k.x*uBlkUV[i].z, 1. - (uBlkUV[i].y + k.y*uBlkUV[i].w))).a);
  }
  return vec2(0.);
}

void main(){
  vec2 px = vec2(gl_FragCoord.x, uRes.y*uScale - gl_FragCoord.y)/uScale;
  if(px.x > uAv.x && px.x < uAv.z && px.y > uAv.y && px.y < uAv.w){ o = vec4(0.); return; }
  vec2 lx = normalize(L.xy*vec2(1., -1.));    // 画面での光の向き（y 下向き）
  float F = 0., Fs = 0., Fc = 0., ws = 0., Rs = 0., Gs = 0.;
  vec2 G = vec2(0.), C = vec2(0.);
  for(int i=0;i<${MAX};i++){
    if(i >= uN) break;
    vec4 b = uB[i];
    vec4 sd = uS[i];
    vec2 d = px - b.xy;
    float sl = length(sd.zw);
    vec2 e2 = uE[i];
    float gw = uG[i];
    float K0 = (b.z*(1.75 + sd.y*1.5)*(1. + length(e2)) + b.z*.4)*gw + sl;
    if(abs(d.x) > K0 || abs(d.y) > K0) continue;
    // 転がっている向きに伸びる（後ろが少し長い）
    if(sl > .01){ vec2 sv = sd.zw/sl; float a = dot(d, sv); d -= sv*a*(sl/(b.z + sl))*(a < 0. ? .95 : .55); }
    // 輪郭のいびつさ：蝋の上で縁が所々引っかかって、完全な円にならない（滴ごとに違う形）
    float ang = atan(d.y, d.x);
    float Rw = b.z*gw*(1. + sd.y*(.55*sin(2.*ang + sd.x) + .35*sin(3.*ang + sd.x*2.3) + .2*sin(5.*ang + sd.x*4.1))
                   + b.w*sin(3.*ang + uPh[i]) + b.w*.6*sin(2.*ang - uPh[i]*1.3))
            *(1. + e2.x*cos(2.*ang) + e2.y*sin(2.*ang));
    float K = Rw*KC, K15 = Rw*1.5;
    float x2 = dot(d, d)/(K*K);
    if(x2 < 1.){
      float t = 1. - x2, k = t*t*t;
      F += k;
      G += -6.*t*t*d/(K*K);
      C += k*b.xy; ws += k; Rs += k*b.z; Gs += k*gw;
    }
    // 影（光と反対へ、高さの分だけずらす）と、滴が集めた光のたまり（影の側、滴の下から少し外まで）
    float hb = dropH(b.z);
    vec2 ds = d + lx*hb*.6;
    float xs = dot(ds, ds)/(K15*K15*1.05);
    if(xs < 1.){ float t = 1. - xs; Fs += t*t*t; }
    vec2 dc = d + lx*(hb*1.1 + b.z*.18);
    float xc = dot(dc, dc)/(K15*K15*.36);
    if(xc < 1.){ float t = 1. - xc; Fc += t*t; }
  }
  if(F < 1e-4 && Fs < 1e-4 && Fc < 1e-4){ o = vec4(0.); return; }

  float Rm = ws > 1e-5 ? Rs/ws : 1.;
  float Rg = Rm*(ws > 1e-5 ? Gs/ws : 1.);   // 試作61：形の大きさ（px）
  vec2 Cw = ws > 1e-5 ? C/ws : px;
  float cf = pow(max(F, 1e-6), 1./3.);
  float s = KC*sqrt(max(1. - cf, 0.));        // 縁までの割合（1 で縁）
  // 窓から来る光の色：試作35 までの部屋（Lebombo）をぼかした色のまま。映り込みの部屋を替えても、光だまりと滴の藍の色みを変えないため（試作36）
  const vec3 sun = vec3(1., .864, .79);
  // 集光のたまり：芯はやわらかく、ふちが少し明るい
  float pool = smoothstep(.04, .5, Fc)*(.7 + .3*smoothstep(.5, .15, Fc));

  vec3 f = vec3(1.);   // 掛ける色
  vec3 add = vec3(0.); // 足す光
  // 紙の上：うすい藍の影（光が水を通るので真っ黒にならない）・影の中の光だまり・滴のすぐ外の細い接地の陰
  if(s > .97){
    float sh = smoothstep(T0*.3, T0*1.3, Fs)*.14;
    // 接地の陰：所々で途切れる細い線（一様な縁取りにしない）
    vec2 e = px - Cw;
    float ang = atan(e.y, e.x);
    float brk = .35 + .65*smoothstep(-.2, .8, sin(ang*5. + Cw.x*.37) + .6*sin(ang*3. - Cw.y*.29));
    float ao = smoothstep(T1*.45, T1, F)*.16*brk;
    f *= 1. - max(sh*(1. - pool), ao)*vec3(1., .93, .82);
    add += pool*smoothstep(.97, 1.06, s)*.32*sun;
  }
  float edgeA = 0.;
  vec3 under = uPaperC;
  float known = 0.;
  if(s < 1.){
    float H = dropH(Rm);
    float flat_ = smoothstep(25., 80., Rm);                     // 0 = 丸い小さな滴、1 = 平たい大きな滴
    float P = mix(DROP_P, 6., flat_);
    float sc = clamp(s, .002, .9995);
    float sp = pow(sc, P);
    float z = H*pow(1. - sp, 1./P);
    float dzds = -H*pow(sc, P - 1.)*pow(1. - sp, 1./P - 1.);
    float dsdF = -KC/6.*pow(max(F, 1e-4), -2./3.)/sqrt(max(1. - cf, 1e-4));
    vec2 gz = dzds*dsdF*G;
    float gl = length(gz);
    if(gl > 14.) gz *= 14./gl;
    vec3 n = normalize(vec3(-gz.x, gz.y, 1.));
    float T = z + H*.2;
    // 下の紙と文字：虫眼鏡のように正立のまま拡大（逆さまにしない。試作22）。中央の倍率 Mc は小さな丸い滴ほど大きく、
    // 縁へ向かって倍率が下がって縮んで見え（魚眼）、縁ではちょうど元の位置につながる。屈折で赤・緑・青を少しずらす
    vec2 q = px - Cw;
    float Mc = mix(1.5, 1.12, smoothstep(40., 150., Rm));
    float rr = clamp(s, 0., 1.);
    vec2 pM = Cw + q*mix(1./Mc, 1., rr*rr);
    vec3 tr = refract(vec3(0., 0., -1.), n, 1./1.326);
    vec3 tb = refract(vec3(0., 0., -1.), n, 1./1.341);
    vec2 offR = tr.xy/max(-tr.z, .25)*T*.3, offB = tb.xy/max(-tb.z, .25)*T*.3;
    vec2 pR = pM + vec2(offR.x, -offR.y);
    vec2 pB = pM + vec2(offB.x, -offB.y);
    vec2 pG = mix(pR, pB, .5);
    // 下の紙：水の下で繊維が透け、屈折で歪んで見える
    float wR = paperB(pR, 1.), wG = paperB(pG, 1.), wB = paperB(pB, 1.);
    vec3 wet = vec3(wR, wG, wB);
    vec2 sR = scene(pR), sG = scene(pG), sB = scene(pB);
    known = scene(px).x;
    under = mix(uPaperC*wet, uInkC, vec3(sR.y, sG.y, sB.y));
    // 藍の水：厚いほど濃い。小さな滴は水が少なく澄んで見えるので、藍を 6 割ほどに（試作22 の 4 割では薄すぎた。灰色に濁らないように。試作23）。
    // 半径 80px 以上（Say hello の滴はどの画面でもここ）は今までと同じ濃さ
    // 小さな滴は藍の色みが紙の暖かさに負けて灰色に見えやすいので、赤を少し多く・青を少なく吸わせる（暗さはほぼ同じで色みが残る）
    float smallW = smoothstep(30., 80., Rm);
    vec3 ab = exp(-uK*T*.0105*mix(.6*vec3(1.25, 1., .7), vec3(1.), smallW));
    vec2 dir = q/max(length(q), 1e-3);
    // 縁：傾きが急な所だけ、細く締まる（光の側ほど暗い）
    float rim = smoothstep(1. - clamp(H*.3/Rm, .04, .12), .995, s);
    vec3 fi = ab*(1. - rim*(.25 + .2*max(dot(dir, lx), 0.)));
    float cosT = max(n.z, 0.);
    float Fr = .02 + .98*pow(1. - cosT, 5.);
    vec3 refl = envS(reflect(vec3(0., 0., -1.), n), mix(.4, 1.2, flat_*.5));
    // 景色の映り込み（試作36）。どちらも部屋の明るさを見える明るさに押し込み（窓は白、黒い壁は暗い）、その分だけ下を隠して重ねる。
    // 小さい滴（直径 85px 以下でいちばん強く、160px で 0）：レンズで結んだ逆さまの部屋。中央は弱く（正立で拡大した文字が読める）、
    //   上下の縁〜中ほどに強く出る。大きい滴（直径 85px から強まり 160px 以上で全部）：正立の映り込み（reflect）を縁ほど強く、真ん中は今のまま
    float D = 2.*Rm;
    float wL = 1. - smoothstep(85., 160., D);
    vec3 lens = envLens(q/max(length(q), 1e-3)*clamp(s, 0., 1.), .25);
    lens = 1. - exp(-lens*2.2);
    float aL = wL*mix(.06, .5, smoothstep(.22, .62, s))*smoothstep(1., .92, s);
    vec3 rimC = envS(reflect(vec3(0., 0., -1.), n), .3);
    rimC = 1. - exp(-rimC*2.2);
    float aR = (1. - wL)*.58*pow(smoothstep(.35, .98, s), 1.3);   // 試作57：.65 → .58（縁の映り込みを少しだけ控えめに）
    vec3 tint = mix(vec3(1.), ab, .8);
    // 中の光：滴が集めた光が、光と反対側の底に明るく落ちる（水越しに見える）
    float inCaus = smoothstep(.35, .85, s)*smoothstep(.99, .88, s)*pow(max(dot(dir, -lx), 0.), 1.4);
    vec3 ai = refl*Fr + (pool*.16 + inCaus*.1)*sun*ab
            + smoothstep(.9, .975, s)*smoothstep(1., .985, s)*max(dot(dir, -lx), 0.)*.25*sun;
    // 暗い所はあまり暗くせず（下の藍と文字を残す）、明るい窓は光として足す
    float kL = aL*(.8 + .2*smoothstep(.15, .7, dot(lens, vec3(.333)))), kR = aR*.5;
    fi *= (1. - kL)*(1. - kR);
    ai = ai*(1. - aL)*(1. - aR) + (lens*aL*(1. - aR) + rimC*aR)*tint;
    // 大きい滴（直径 120px 前後から）の平らな上の面：窓だけが正立でくっきり白く映る（試作37）。
    // 鏡に映る窓の大きさは滴の大きさに比例させ（Rm の 0.9 倍ほどの幅）、光の側（左上）に寄せる。面の傾きで縁へ向かって曲がり、
    // 滴の画面の位置（スクロール）とポインタで少し滑る。明るい窓ガラスだけが浮かび、格子と暗い室内は透ける
    float wW = smoothstep(100., 150., D)*smoothstep(.86, .55, s);
    if(wW > .001){
      vec2 w = (q + Rg*vec2(.16, .24))*(1.7/Rg) + vec2(n.x, -n.y)*2.2
             + vec2((Cw.x/uRes.x - .5)*.5, (Cw.y/uRes.y - .5)*.45);
      vec3 wv = envWin(w);
      float aW = wW*.82*smoothstep(.8, 4., dot(wv, vec3(.3, .5, .2)));
      fi *= 1. - aW*.9;
      ai = ai*(1. - aW) + aW*vec3(.97, .985, 1.);
    }
    edgeA = smoothstep(1., 1. - 1.6/Rg, s);
    // 分からない所（ほかの文字の上など）：紙の歪みは比で掛ける・足す
    float dry = paperB(px, 0.);
    vec3 ratio = wet/max(dry, .5);
    vec3 fU = fi*(1. - Fr)*min(ratio, vec3(1.));
    vec3 aU = ai + uPaperC*max(ratio - 1., vec3(0.))*fi;
    if(known > .5){
      vec3 cO = under*fi*(1. - Fr) + ai;
      float a0 = 1. - min(f.r, min(f.g, f.b));
      vec3 cT = max(f - (1. - a0), 0.) + add;
      o = vec4(mix(cT, cO, edgeA), mix(a0, 1., edgeA));
      return;
    }
    f = mix(f, fU, edgeA);
    add = mix(add, aU, edgeA);
  }
  // 白い紙の上で f*紙 + add になるよう、透明度で近づける
  float a = 1. - min(f.r, min(f.g, f.b));
  vec3 c = max(f - (1. - a), 0.) + add;
  o = vec4(c, a);
}`;

function sh(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}

export class Beads {
  // size・scale：画面に重ねず、決まった大きさ（CSS px [幅, 高さ]、canvas px / CSS px）の見えない canvas に描くとき（紙の切り替えの円。試作39）
  constructor({ mobile = false, ink = [0x2a, 0x45, 0x70], paper = [0.966, 0.96, 0.937], inkC = [0.066, 0.066, 0.065], size = null, scale = null } = {}) {
    this.mobile = mobile;
    this.size = size;
    this.fixScale = scale;
    const cv = document.createElement('canvas');
    cv.className = 'beads';
    cv.setAttribute('aria-hidden', 'true');
    if (!size) document.body.appendChild(cv);
    this.canvas = cv;
    const gl = cv.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: !!size });
    if (!gl) { cv.remove(); throw new Error('webgl2 unavailable'); }
    this.gl = gl;
    const p = gl.createProgram();
    gl.attachShader(p, sh(gl, gl.VERTEX_SHADER, VERT));
    gl.attachShader(p, sh(gl, gl.FRAGMENT_SHADER, FRAG));
    gl.bindAttribLocation(p, 0, 'aPos');
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { cv.remove(); throw new Error(gl.getProgramInfoLog(p)); }
    this.p = p;
    gl.useProgram(p);
    this.u = {};
    ['uRes', 'uScale', 'uScroll', 'uN', 'uB', 'uS', 'uPh', 'uE', 'uG', 'uScene', 'uSceneH', 'uSceneK', 'uScene2', 'uScene2R', 'uScene3', 'uNB', 'uBlk', 'uBlkUV', 'uPaperTex', 'uTile', 'uPaperOn', 'uEnv', 'uEnvOn', 'uView', 'uPaperC', 'uInkC', 'uK', 'uAv'].forEach((n) => { this.u[n] = gl.getUniformLocation(p, n); });
    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.sceneTex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.sceneTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 0]));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.uniform1i(this.u.uScene, 0);
    gl.uniform1i(this.u.uScene2, 3);
    gl.uniform1i(this.u.uScene3, 4);
    this.scene3Tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.scene3Tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 0]));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.blocks = [];   // { el, pad, uv: [u0, v0, du, dv] }
    this.blkBuf = new Float32Array(NB * 4);
    this.blkUVBuf = new Float32Array(NB * 4);
    this.scene2Tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.scene2Tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 0]));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.scene2R = [0, 0, 0, 0];
    gl.uniform1i(this.u.uEnv, 1);
    gl.uniform1i(this.u.uPaperTex, 2);
    this.env = makeEnv(gl);
    this.paperTex = null;
    gl.uniform3fv(this.u.uPaperC, paper);
    gl.uniform3fv(this.u.uInkC, inkC);
    gl.uniform3fv(this.u.uK, ink.map((v) => -Math.log(Math.max(v / 255, 0.02))));
    gl.enable(gl.SCISSOR_TEST);
    this.sceneH = 0;
    this.sceneK = 0;
    this.list = [];
    this.bBuf = new Float32Array(MAX * 4);
    this.sBuf = new Float32Array(MAX * 4);
    this.phBuf = new Float32Array(MAX);
    this.eBuf = new Float32Array(MAX * 2);
    this.gBuf = new Float32Array(MAX).fill(1);
    this.drawn = false;
    this.still = false;
    this.keepEls = [];   // 滴を入れない場所（紙の切り替え・リンク）：[{ el, pad }]
    this.keep = [];      // その今の画面の四角（px：left, top, right, bottom。pad 込み）
    this.view = { x: 0, y: 0, px: 0.5, py: 0.5, t: 0 };   // 景色の回転と、ポインタの位置（0〜1）
    addEventListener('pointermove', (e) => { this.view.px = e.clientX / (innerWidth || 1); this.view.py = e.clientY / (innerHeight || 1); }, { passive: true });
    this.resize();
  }

  // 滴を入れない場所の今の四角を取り直す（作品の画と同じ考え方。見えていない・大きさのないものは除く）
  updateKeep() {
    const out = [];
    for (const k of this.keepEls) {
      const r = k.el.getBoundingClientRect();
      if (r.width < 1 || r.bottom + k.pad < -200 || r.top - k.pad > this.cssH + 200) continue;
      out.push({ left: r.left - k.pad, top: r.top - k.pad, right: r.right + k.pad, bottom: r.bottom + k.pad });
    }
    this.keep = out;
    return out;
  }

  // 試作61：About へ入る間は、ページ（と滴の canvas）を CSS で大きくするので、区画の位置は大きくする前のものを使う
  //   （前は大きくなった後の位置を取り直して、canvas の拡大と二重にずれ、滴の中の文字や Say hello の水玉の位置がずれていた）
  freeze(av) { this.frozen = { blocks: this.blocks.map((bk) => bk.el.getBoundingClientRect()), av }; }
  thaw() { this.frozen = null; }

  // 画面の点 (x, y) に半径 r の滴を置くと、入れない場所に掛かるか
  inKeep(x, y, r = 0) {
    const m = r * 1.3 + 4;
    return this.keep.some((k) => x > k.left - m && x < k.right + m && y > k.top - m && y < k.bottom + m);
  }

  // 滴 b が入れない場所に掛かっていたら、縁の外へ押し出す（入る向きの速さだけ消し、沿う向きは残す＝手前で止まるか、よけて流れる）
  keepOut(b, scrollY) {
    if (b.pin) return;
    const m = b.r * 1.3 + Math.hypot(b.sx, b.sy) + 4;   // 見えている縁（いびつさ・伸び・影）まで
    for (const k of this.keep) {
      const y = b.y - scrollY;
      const cx = Math.min(Math.max(b.x, k.left), k.right), cy = Math.min(Math.max(y, k.top), k.bottom);
      let nx = b.x - cx, ny = y - cy;
      let d = Math.hypot(nx, ny);
      if (d >= m) continue;
      if (d < 1e-3) {
        // 中心が四角の中：いちばん近い辺から外へ
        const e = [b.x - k.left, k.right - b.x, y - k.top, k.bottom - y];
        const i = e.indexOf(Math.min(...e));
        nx = i === 0 ? -1 : i === 1 ? 1 : 0; ny = i === 2 ? -1 : i === 3 ? 1 : 0;
        b.x = i === 0 ? k.left - m : i === 1 ? k.right + m : b.x;
        b.y = i === 2 ? k.top - m + scrollY : i === 3 ? k.bottom + m + scrollY : b.y;
      } else {
        nx /= d; ny /= d;
        b.x = cx + nx * m; b.y = cy + ny * m + scrollY;
      }
      const vn = b.vx * nx + b.vy * ny;
      if (vn < 0) { b.vx -= vn * nx; b.vy -= vn * ny; }
    }
  }

  resize() {
    const dpr = this.fixScale || Math.min(window.devicePixelRatio || 1, this.mobile ? 1.5 : 2);
    this.scale = dpr;
    // 幅はスクロールバーを除いた幅（canvas は width: 100% でその幅に出る）。innerWidth だと Windows の
    // スクロールバー 15px の分だけ横に縮んで描かれ、滴や「画の上に乗せない」四角が画から数 px ずれていた（試作22）
    const [W, H] = this.size || [document.documentElement.clientWidth || innerWidth, innerHeight];
    this.canvas.width = Math.max(1, Math.round(W * dpr));
    this.canvas.height = Math.max(1, Math.round(H * dpr));
    this.cssW = W; this.cssH = H;
    this.drawn = true;   // 作り直したら一度消す
  }

  // ファーストビューの後ろ（見出し）を描き直す。draw(ctx, w, h) はページの上端から h px の範囲を描く
  setScene(h, draw) {
    const c = document.createElement('canvas');
    const k = Math.min(this.scale, 1.5);
    c.width = Math.max(1, Math.round(this.cssW * k));
    c.height = Math.max(1, Math.round(h * k));
    const x = c.getContext('2d');
    x.setTransform(k, 0, 0, k, 0, 0);
    draw(x, this.cssW, h);
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.sceneTex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
    this.sceneH = h;
  }

  // Say hello の後ろ（文字）を描き直す。rect：ページの px（left, top, width, height）。draw(ctx, w, h) は rect の中の px で描く
  setScene2(rect, draw) {
    const c = document.createElement('canvas');
    const k = Math.min(this.scale, 1.5);
    c.width = Math.max(1, Math.round(rect.width * k));
    c.height = Math.max(1, Math.round(rect.height * k));
    const x = c.getContext('2d');
    x.setTransform(k, 0, 0, k, 0, 0);
    draw(x, rect.width, rect.height);
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.scene2Tex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
    this.scene2R = [rect.left, rect.top, rect.width, rect.height];
  }

  // About・Client work・フッターなどの後ろ（文字と罫線）を描き直す。list：[{ el, pad, draw(ctx, w, h) }]。
  // 区画ごとに要素の箱（＋pad）の中の px で描き、1 枚の絵に縦に並べる。画面の位置は描くたびに要素から取り直す
  setBlocks(list) {
    list = list.slice(0, NB);
    const gl = this.gl;
    const boxes = list.map((b) => { const r = b.el.getBoundingClientRect(); return [Math.ceil(r.width + b.pad * 2), Math.ceil(r.height + b.pad * 2)]; });
    const W = Math.max(1, ...boxes.map((b) => b[0]));
    const Ht = Math.max(1, boxes.reduce((a, b) => a + b[1] + 2, 0));
    const maxT = gl.getParameter(gl.MAX_TEXTURE_SIZE);
    const k = Math.min(this.scale, 1.5, maxT / W, maxT / Ht);
    const c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(W * k));
    c.height = Math.max(1, Math.round(Ht * k));
    const x = c.getContext('2d');
    let y = 0;
    this.blocks = list.map((b, i) => {
      const [w, h] = boxes[i];
      x.save();
      x.setTransform(k, 0, 0, k, 0, y * k);
      x.beginPath(); x.rect(0, 0, w, h); x.clip();
      b.draw(x, w, h);
      x.restore();
      const o = { el: b.el, pad: b.pad, uv: [0, y / Ht, w / W, h / Ht] };
      y += h + 2;
      return o;
    });
    gl.bindTexture(gl.TEXTURE_2D, this.scene3Tex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
  }

  // 紙B の凹凸（water.js が焼いたもの）をもらう。滴の下で繊維が屈折して見えるように
  setPaper(pixels, size) {
    const gl = this.gl;
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, size, size, 0, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
    this.paperTex = t;
    this.tile = size;
  }

  // 滴を置く。x：画面の px、y：ページの px（スクロール込み）、r：半径 px
  // land：上から落ちてきて弾む（小さくつぶれた所から、表面張力で揺れて丸くなる）
  // pin：動き（x, y, s, w, ph, sx, sy）は外から入れる滴。転がらず、ほかの滴とくっつかず、乾いて消えない
  add(x, y, r, { vx = 0, vy = 0, land = true, pin = false } = {}) {
    const b = { x, y, r, vx, vy, s: land && !this.still ? 0.25 : 1, sv: land && !this.still ? 7 : 0, w: land && !this.still ? 0.12 : 0, wv: 0, ph: Math.random() * 6.28, age: 0, die: false,
      seed: Math.random() * 6.28, irr: 0.05 + Math.random() * 0.05, sx: 0, sy: 0, pin, ex: 0, ey: 0, evx: 0, evy: 0, eat: null };
    if (!pin) { this.updateKeep(); this.keepOut(b, window.scrollY); }
    this.list.push(b);
    // 多すぎたら、古くて小さいものから乾いて消える
    const alive = this.list.filter((q) => !q.die && !q.pin);
    if (alive.length > MAX - 4) {
      alive.sort((a, c) => (a.r - c.r) * 2 - (a.age - c.age) * 0.5);
      for (let i = 0; i < alive.length - (MAX - 4); i++) alive[i].die = true;
    }
    while (this.list.length > MAX) this.list.splice(this.list.findIndex((q) => !q.pin), 1);
    return b;
  }

  clear() { this.list.length = 0; }

  // 毎フレーム：転がる・引き合う・くっつく・揺れが収まる。ptr：ポインタ（画面 px）とその速さ（px/s）
  step(dt, scrollY, ptr) {
    const L = this.list;
    if (!L.length) return;
    const still = this.still;
    this.updateKeep();
    for (const b of L) {
      b.age += dt;
      if (b.pin) continue;
      if (b.die) { b.r *= Math.exp(-dt * 7); continue; }
      if (still) { b.s = 1; b.w = 0; b.vx = b.vy = 0; b.sx = b.sy = 0; b.ex = b.ey = b.evx = b.evy = 0; continue; }
      if (b.eat) continue;   // 吸い込まれている途中（下の eatStep で動かす）
      // くっついた後の楕円の揺れ（伸びる⇔縮むをくり返して収まる）。大きい滴ほどゆっくり、3〜4 回で収まる
      if (b.ex || b.ey || b.evx || b.evy) {
        const w = 6.2832 * Math.min(10, Math.max(2.2, 6 * (40 / Math.max(b.r, 1)) ** 0.8)), z = 0.22;
        b.evx += (-w * w * b.ex - 2 * z * w * b.evx) * dt; b.evy += (-w * w * b.ey - 2 * z * w * b.evy) * dt;
        b.ex += b.evx * dt; b.ey += b.evy * dt;
        if (Math.abs(b.ex) + Math.abs(b.ey) < 1e-3 && Math.abs(b.evx) + Math.abs(b.evy) < 0.02) b.ex = b.ey = b.evx = b.evy = 0;
      }
      // 大きさのばね（落ちたとき弾む）と、形の揺れ
      b.sv += ((1 - b.s) * 90 - b.sv * 9) * dt;
      b.s += b.sv * dt;
      b.wv += (-b.w * 160 - b.wv * 6) * dt;
      b.w = Math.max(-0.16, Math.min(0.16, b.w + b.wv * dt));
      b.ph += dt * 2.2;
      // ポインタが触れたら押されて転がる
      if (ptr && ptr.on) {
        const dx = b.x - ptr.x, dy = b.y - scrollY - ptr.y;
        const d = Math.hypot(dx, dy);
        const reach = b.r + (this.mobile ? 26 : 34);
        if (d < reach) {
          const k = (1 - d / reach);
          b.vx += (ptr.vx * 0.9 + (dx / (d || 1)) * 160) * k * dt * 6;
          b.vy += (ptr.vy * 0.9 + (dy / (d || 1)) * 160) * k * dt * 6;
          b.wv += k * 0.6 * dt * 20;
        }
      }
      // 蝋の上の摩擦：小さい滴ほど引っかかって止まる
      const fr = 3.2 + 26 / Math.max(b.r, 2);
      b.vx *= Math.exp(-fr * dt); b.vy *= Math.exp(-fr * dt);
      const sp = Math.hypot(b.vx, b.vy);
      if (sp < 6) { b.vx = 0; b.vy = 0; }
      if (sp > 2200) { b.vx *= 2200 / sp; b.vy *= 2200 / sp; }
      b.x += b.vx * dt; b.y += b.vy * dt;
      // 転がっている間は進む向きに伸び、縁がふるえる
      const k = Math.min(1, dt * 10);
      b.sx += (b.vx * 0.05 - b.sx) * k; b.sy += (b.vy * 0.05 - b.sy) * k;
      const sl = Math.hypot(b.sx, b.sy), cap = b.r * 0.6;
      if (sl > cap) { b.sx *= cap / sl; b.sy *= cap / sl; }
      if (sp > 30) b.wv += Math.min(sp / 900, 1) * dt * 2.5 * (Math.random() - 0.4);
      if (b.x < b.r) { b.x = b.r; b.vx = Math.abs(b.vx) * 0.3; }
      if (b.x > this.cssW - b.r) { b.x = this.cssW - b.r; b.vx = -Math.abs(b.vx) * 0.3; }
    }
    // 引き合う・くっつく（体積を保つ）。試作37：縁が触れたら細い首ができ、小さい方が大きい方へ一気に吸い込まれる（eatStep）。
    // 試作36 までは、すき間があるうちから形がつながり、重なりが半分を超えるまで瓢箪のまま止まっていて、最後に一瞬で丸に置き換わっていた
    for (let i = 0; i < L.length; i++) {
      const a = L[i];
      if (a.die || a.pin || a.eat) continue;
      for (let j = i + 1; j < L.length; j++) {
        const b = L[j];
        if (b.die || b.pin || b.eat) continue;
        const dx = b.x - a.x, dy = b.y - a.y;
        const d = Math.hypot(dx, dy) || 0.01;
        const rr = a.r + b.r;
        if (d < rr * 1.06 && !still) {
          // 縁がほとんど触れるほど近いと水どうしが引き合う（小さい方がよく動く）
          const f = (1 - d / (rr * 1.06)) * 900 * dt;
          const va = a.r ** 3, vb = b.r ** 3;
          a.vx += (dx / d) * f * vb / (va + vb); a.vy += (dy / d) * f * vb / (va + vb);
          b.vx -= (dx / d) * f * va / (va + vb); b.vy -= (dy / d) * f * va / (va + vb);
        }
        // 見えている縁どうし（いびつさ・揺れ・転がる伸び込み。シェーダと同じ式）が触れたら
        if (still ? d < rr * 0.8 : d < (edgeR(a, dx / d, dy / d) + edgeR(b, -dx / d, -dy / d)) * 1.04) {
          const [big, sm] = a.r >= b.r ? [a, b] : [b, a];
          if (still) { this.absorb(big, sm, 1); continue; }
          // 吸い込まれる側に吸い込み途中の滴があれば先に済ませる（体積の受け渡しを 1 段に）
          for (const q of L) if (q.eat && q.eat.to === sm) this.absorb(sm, q, 1);
          const ux = (sm.x - big.x) / d, uy = (sm.y - big.y) / d;
          const ratio = Math.min(1, vol(sm.r) / vol(big.r));
          sm.eat = { to: big, p: 0, v0: vol(sm.r), d0: d, ux, uy, vx: sm.vx, vy: sm.vy,
            dur: 0.07 + 0.0008 * rr,                    // 首が広がって吸い込まれるまで（大きいほど少し長い）
            E: 0.2 * Math.cbrt(ratio) };                 // 合わさった直後の伸び（同じくらいの 2 滴ほど大きい）
          sm.vx = sm.vy = 0; sm.sx = sm.sy = 0;
          big.irr = Math.min(0.14, big.irr + 0.02 * ratio);   // くっつくと少しいびつに
          if (sm === a) break;
        }
      }
    }
    for (const b of L) if (b.eat) this.eatStep(b, dt);
    for (let i = L.length - 1; i >= 0; i--) if (L[i].die && L[i].r < 0.6) L.splice(i, 1);
    // 紙の切り替え・リンクの所には入らない（転がってきても、くっついて大きくなっても、その手前まで）
    if (this.keep.length) for (const b of L) if (!b.die && !b.eat) this.keepOut(b, scrollY);
  }

  // sm を big へ吸い込ませる。k：今回までに渡し終える割合（1 で全部、そこで sm は消える）
  absorb(big, sm, k) {
    const e = sm.eat || { v0: vol(sm.r), p: 0, vx: sm.vx, vy: sm.vy, E: 0 };
    const dv = Math.min(vol(sm.r), k >= 1 ? vol(sm.r) : e.v0 * k);
    const vB = vol(big.r);
    big.x += (sm.x - big.x) * dv / (vB + dv); big.y += (sm.y - big.y) * dv / (vB + dv);   // 重心へ
    big.vx = (big.vx * vB + e.vx * dv) / (vB + dv); big.vy = (big.vy * vB + e.vy * dv) / (vB + dv);
    big.r = Math.min(rOf(vB + dv), this.maxR || 1e9);
    if (k >= 1) { sm.die = true; sm.r = 0; sm.eat = null; if (this.still) big.ex = big.ey = big.evx = big.evy = 0; }
    else sm.r = rOf(Math.max(vol(sm.r) - dv, 1e-3));
  }

  // 吸い込まれている途中の 1 フレーム：首が一気に広がり（はじめ速く、だんだんゆっくり）、小さい方は縮みながら大きい方の中へ。
  // 大きい方は合わさった向きに伸びていき、渡し終えたら楕円の揺れ（伸び縮み）を数回くり返して平たく落ち着く
  eatStep(sm, dt) {
    const e = sm.eat, big = e.to;
    if (big.die || !this.list.includes(big)) { sm.eat = null; return; }
    const g = (p) => 1 - (1 - p) ** 2;
    const p0 = e.p; e.p = Math.min(1, p0 + dt / e.dur);
    const dg = g(e.p) - g(p0);
    this.absorb(big, sm, e.p >= 1 ? 1 : dg);
    // 伸び：合わさった向き（θ）へ。楕円の揺れの大きさ×(cos 2θ, sin 2θ)
    const c2 = e.ux * e.ux - e.uy * e.uy, s2 = 2 * e.ux * e.uy;
    big.ex += e.E * dg * c2; big.ey += e.E * dg * s2;
    if (e.p < 1) {
      const dd = e.d0 * (1 - g(e.p) * 0.85);
      sm.x = big.x + e.ux * dd; sm.y = big.y + e.uy * dd;
    } else big.wv += 0.5;
  }

  render(scrollY, sceneK = this.sceneK) {
    const gl = this.gl;
    // スクロールバーが後から出入りしても、canvas の見える幅に合わせ直す
    if (this.canvas.clientWidth && Math.abs(this.canvas.clientWidth - this.cssW) > 0.5) this.resize();
    const W = this.cssW, H = this.cssH, sc = this.scale;
    let n = 0, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const b of this.list) {
      const R = b.r * Math.max(b.s, 0);
      if (R < 0.5) continue;
      const y = b.y - scrollY;
      const g = b.grow || 1;
      const m = R * 2.3 * g + Math.hypot(b.sx, b.sy) + 6;
      if (y + m < 0 || y - m > H || n >= MAX) continue;
      this.bBuf[n * 4] = b.x; this.bBuf[n * 4 + 1] = y; this.bBuf[n * 4 + 2] = R; this.bBuf[n * 4 + 3] = b.w;
      this.phBuf[n] = b.ph;
      this.gBuf[n] = g;
      this.eBuf[n * 2] = b.ex; this.eBuf[n * 2 + 1] = b.ey;
      // 大きいほど、蝋の上で縁が引っかかっていびつ（小さな粒はほぼ丸い）
      const irr = b.irr * (b.round ?? 1) * (0.35 + 0.65 * Math.min(1, Math.max(0, (R - 8) / 60)));
      this.sBuf[n * 4] = b.seed; this.sBuf[n * 4 + 1] = irr; this.sBuf[n * 4 + 2] = b.sx; this.sBuf[n * 4 + 3] = b.sy;
      x0 = Math.min(x0, b.x - m); x1 = Math.max(x1, b.x + m);
      y0 = Math.min(y0, y - m); y1 = Math.max(y1, y + m);
      n++;
    }
    if (!n) {
      if (this.drawn) { gl.disable(gl.SCISSOR_TEST); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.SCISSOR_TEST); this.drawn = false; }
      return;
    }
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    // 前のフレームの絵は全部消し、滴のある四角だけ描く
    gl.disable(gl.SCISSOR_TEST);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.SCISSOR_TEST);
    const sx = Math.max(0, Math.floor(x0 * sc)), sy = Math.max(0, Math.floor((H - y1) * sc));
    const sw = Math.min(this.canvas.width, Math.ceil(x1 * sc)) - sx, sh2 = Math.min(this.canvas.height, Math.ceil((H - y0) * sc)) - sy;
    if (sw <= 0 || sh2 <= 0) return;
    gl.scissor(sx, sy, sw, sh2);
    gl.useProgram(this.p);
    const u = this.u;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.sceneTex);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.env.tex);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.paperTex || this.sceneTex);
    gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, this.scene2Tex);
    gl.uniform4fv(u.uScene2R, this.scene2R);
    gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, this.scene3Tex);
    // 区画の今の画面の位置（sticky の見出しも合うように毎フレーム。滴が描かれるときだけ）
    let nb = 0;
    const fz = this.frozen;
    for (const [bi, bk] of this.blocks.entries()) {
      const r = (fz && fz.blocks[bi]) || bk.el.getBoundingClientRect();   // 12/11：止めた後に足された区画（About を直に開いて戻ったとき）は今の位置で
      if (r.bottom + bk.pad < y0 || r.top - bk.pad > y1 || r.width < 2) continue;
      this.blkBuf.set([r.left - bk.pad, r.top - bk.pad, r.width + bk.pad * 2, r.height + bk.pad * 2], nb * 4);
      this.blkUVBuf.set(bk.uv, nb * 4);
      nb++;
    }
    gl.uniform1i(u.uNB, nb);
    if (nb) { gl.uniform4fv(u.uBlk, this.blkBuf); gl.uniform4fv(u.uBlkUV, this.blkUVBuf); }
    gl.uniform1f(u.uEnvOn, this.env.on);
    // 景色のわずかな回転：ポインタの位置で横に、スクロールで上下に（動きを止める設定では動かさない）
    const vw = this.view;
    if (!this.still) {
      const t = performance.now(), dt = Math.min(0.1, (t - (vw.t || t)) / 1000); vw.t = t;
      const tx = (vw.px - 0.5) * 0.22, ty = (vw.py - 0.5) * 0.1 + Math.sin(scrollY / 700) * 0.05;
      const k = 1 - Math.exp(-dt * 3);
      vw.x += (tx - vw.x) * k; vw.y += (ty - vw.y) * k;
    } else { vw.x = vw.y = 0; vw.t = 0; }
    gl.uniform2f(u.uView, vw.x, vw.y);
    gl.uniform1f(u.uPaperOn, this.paperTex ? 1 : 0);
    gl.uniform1f(u.uTile, this.tile || 1024);
    gl.uniform2f(u.uRes, W, H);
    gl.uniform1f(u.uScale, sc);
    gl.uniform1f(u.uScroll, scrollY);
    gl.uniform1i(u.uN, n);
    gl.uniform4fv(u.uB, this.bBuf);
    gl.uniform4fv(u.uS, this.sBuf);
    gl.uniform1fv(u.uPh, this.phBuf);
    gl.uniform2fv(u.uE, this.eBuf);
    gl.uniform1fv(u.uG, this.gBuf);
    gl.uniform1f(u.uSceneH, this.sceneH);
    gl.uniform1f(u.uSceneK, sceneK);
    const av = this.frozen ? this.frozen.av : this.avoid;
    if (av) gl.uniform4f(u.uAv, av.left, av.top, av.right, av.bottom); else gl.uniform4f(u.uAv, -1, -1, -1, -1);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    this.drawn = true;
  }
}
