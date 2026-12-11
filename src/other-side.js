// 試作45〜：ページの「こっち側」の部屋。three.js の場面（About の背景と、トップからの場面転換で同じものを使う）。
//
// 空間（1 = 約 1m のつもり。中心は原点）：
//   ・部屋：半径 10 の球の内側に、部屋のパノラマ（正距円筒）を貼る。見る人の側（+z）が部屋の正面（ROOM.u）。
//   ・見出し：球の少し内側（半径 9.2）の円筒の一部に、大きく「About」。湾曲した壁に沿って曲がって見える。
// カメラ：少し奥（z = -2.2）から +z（こっち側）を向き、湾曲した壁を見る。About はそこからポインタとスクロールで少し見回す。
//
// 試作49：トップからは「水に入り込む」。drop(s) が、画面の上の円（滴）の中に部屋を描く 1 枚のシェーダー（球と同じ画を、同じカメラの光線で引く）。
//   滴の中は最初はレンズで逆さまに小さく結んだ部屋（紙B の滴の映り込みと同じ向き）→ 寄るほど像が大きくなり、焦点を越える所で一度ぼけて、
//   正立の部屋（About の 1 画面目と同じ絵）に入れ替わる。縁は屈折（外側ほど広い向きが詰まって映り、色が少しずれる）・暗い縁・光の輪・左上の光。
//   円が画面の隅を越えて広がりきると、ふつうの描き方（render）と同じ絵になる。円の外は透明（下のページがそのまま見える）。
//
// 部屋の画は段階読み込み：まず 2K（room.webp、90KB）で描き始め、高解像度（PC 8K＝room-8k.webp 700KB／スマホ 4K＝room-4k.webp 250KB）が
//   届いて画になったら差し替える（About で。トップでは押した時に読み込みを始めておくだけ）。
//   必要な幅：PC 1920px・縦の画角 48°（横 76°）で、カメラが球の中心から外れている分を入れて、画面の横 ≒ パノラマの 62°。
//   1920 / 62° × 360° ≒ 11,000px → GPU の上限と重さから 8K。スマホ 390px（横 ≒ 26°）は 390×1.25 / 26° × 360° ≒ 6,800px → 4K。
// 自分の部屋の 360 度写真に替えるとき：横:縦 = 2:1 の正距円筒の画を public/env/ の 3 つ（2K・4K・8K）に置くだけ（tools/room44.py で作れる）。
//   正面がずれていたら ROOM.u を直す。
import { ROOM_GRADE_GLSL } from './room-grade.js';
import {
  WebGLRenderer, Scene, PerspectiveCamera, OrthographicCamera, Mesh, SphereGeometry, CylinderGeometry, PlaneGeometry, RawShaderMaterial, GLSL3,
  Texture, CanvasTexture, ExternalTexture, BackSide, NoBlending, Matrix3, Vector3, LinearMipmapLinearFilter, LinearFilter, RepeatWrapping, ClampToEdgeWrapping,
} from 'three';
import { roomTime } from './room-time.js';
import { DESK } from './desk-page.js';

// 試作47：Blender で作った仕事部屋（blender-lab/portfolio-room/portfolio-room.blend、Cycles の正距円筒カメラ、tools/room47.py）。
//   北欧風の仕事部屋：桟のない大きな一枚窓に白いレースのカーテン、木の机（水彩紙・藍の絵の具・筆・水のグラス・マグ・ノート）、
//   濃いめの木の床と天井の梁、紙の吊り照明、藍の布張りの椅子、丸いジュートのラグ、本棚とレコード、植物。正面（画の真ん中）が窓と机。
//   見る位置は部屋の中央より 1.1m 後ろ（窓と机が About の 1 画面目に両方入るように）。
//   前の Poly Haven「Brown Photostudio 02」に戻すとき：url・hi8k・hi4k を room.webp・room-8k.webp・room-4k.webp に、u を 0.6 に。
// 試作48：同じ部屋を磨いた画（portfolio-room-v2.blend、tools/room48.py）。ものを足し（植物・本の積み・器・キャンドル・かご・壁の絵・椅子の布）、
//   木目・布の織り目・ラグの編み目・漆喰のムラを細かく、窓の外はレース越しに白樺と葉と空がうっすら見えるように、照明は少し強く夕方寄りに。
//   カメラの位置・向きは試作47 と同じ。試作47 の画に戻すとき：url・hi8k・hi4k を「前：」の名前に。
// 試作50：中身を本物の素材に置き換えた画（portfolio-room-v3.blend、Poly Haven CC0、tools/room50.py）。床・木・漆喰・布・ラグを写真のテクスチャに、
//   アームチェア・サイドボード・鉢植え・花瓶・かご・スツールなどを Poly Haven のモデルに、窓の外はレース越しにぼけた林（HDRI）に。
//   部屋の構成・色・光・カメラは試作48 と同じ。試作48 の画に戻すとき：url・hi8k・hi4k を「前：」の名前に。
// 試作51：見ている人の時間で変わる部屋（portfolio-room-v4.blend、room-time.js、tools/room51.py）。朝・昼・夕方・夜の 4 枚から、その時間帯の 1 枚だけ読む。
//   v3 から：机の左に低い本棚と古い無線機、机の左奥に積んだ本と作りかけのブックスタンド、机の紙は白い紙（ページの画をここで重ねる）。
//   作り込み：机（先細りの脚・四方の幕板・引き出し）、椅子の丸棒の脚、壁の棚の本のばらつきと帯・棚受け、和紙のしわ、額のマットの厚み、レースの裾と縫い目、漆喰を細かく。
//   カメラは試作47 から同じ。試作50 の画に戻すとき：url・hi8k・hi4k を room-blender-v3(-8k/-4k).webp に。
// 試作53：みずさんの今の机に近づけた部屋（portfolio-room-v5.blend、tools/room53.py）。画板の紙をやめ、机にモニター 2 台（左：白いベゼルの一体型、
//   右：黒い細いベゼル＋Web カメラ。右の画面にさっきまで見ていたページを重ねる）、白いキーボード・黒いマウス・オーディオミキサー・スマホスタンド・
//   有線のイヤホン・金色のロボットのフィギュア。左の壁の棚はマトリョーシカの棚（Lab「Bookends」）、鉢に湿った黒土とバーク、ラジオは Tivoli 風。
//   試作51 の画に戻すとき：url・hi8k・hi4k の v5 を v4 に（desk-page.js の DESK・MARKS も「前：」の値に）。
//   当面は昼の 1 枚だけ（みずさん 12/10「一旦昼だけでいい。多分直すので」）。時間帯の仕組み（room-time.js・?time=）は残し、どの時間帯も v5 の昼を出す
//   （v4 の朝・夕方・夜とは部屋の物が違うので混ぜない）。時間帯ごとに戻すとき：RT_IMG を RT に。
const RT = roomTime();
const RT_IMG = 'day';
export const ROOM = {
  time: RT,
  url: `${import.meta.env.BASE_URL}env/room-blender-v10-${RT_IMG}.webp`,       // 2K（最初に描く）。試作72：v10（机の右、マウスの右の絵の具を外してレザーの名刺ケースと名刺。キーボード左の名刺立ては外した）。前：v9。試作70：v9（机の上、キーボードの左に名刺と名刺立て）。前：v8。試作63：v8（サイドボードの窓側の端の鉢とポトスをしまい、そこへカメラを移した・フードを実寸に）。前：v7。試作59：v7（サイドボードにみずさんのカメラ・壁の照明と吊り鉢なし・左のモニターはエディタ）。前：room-blender-v6-<時間帯>.webp。試作57：v6（額にみずさんの写真・本棚の作り込み）。前：room-blender-v5-<時間帯>.webp
  hi8k: `${import.meta.env.BASE_URL}env/room-blender-v10-${RT_IMG}-8k.webp`,   // PC。前：v9。前：v8。前：v7。前：v6。前：room-blender-v5-<時間帯>-8k.webp
  hi4k: `${import.meta.env.BASE_URL}env/room-blender-v10-${RT_IMG}-4k.webp`,   // スマホ（前：v9）（前：v8）（前：v7・v6）・GPU の上限が 8K 未満。前：room-blender-v5-<時間帯>-4k.webp
  u: 0.5,        // 正面（こっち側）にする向き（画の横の位置）。窓と机
  pitch: 0.05,   // About で少し上向き（rad）
};
// About の景色（入りきった所）。lod は 2K の画で数えたぼかし（負＝2K より細かい。高解像度の画のときだけ効く）。
// 高解像度にしたので、ぼかしと暗さは最小限（1 画面目はほぼそのまま、読む所で少しだけ）
export const ABOUT_VIEW = { lod: -1.5, dim: 0.74, sat: 0.9 };   // 試作57：白は room-grade.js で中立に（明るさは変えない。みずさん 12/10）
export const READ_VIEW = { lod: 0.6, dim: 0.46 };
const R_ROOM = 10, R_TITLE = 9.2, Z_END = -2.2;
const HAZE = [0.17, 0.16, 0.15];

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const sstep = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const lerp = (a, b, t) => a + (b - a) * t;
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
export const easeOut = bezier(0.22, 1, 0.36, 1);
// 試作49：滴に入る進み（t は時間の割合 0〜1）。ゆっくり寄り始め（重さ）、ease-out で一気に吸い込まれて重く止まる
// 試作53：溜めを短く（寄り始めの重さ 0.4 → 0.18）。終わりの ease-out（縁が抜けて重く止まる）はそのまま
export function diveK(t) {
  return easeOut(t) * sstep(0, 0.18, t);
}


// 試作51：机の上の紙に、さっきまで見ていたトップのページ（desk-page.js）を重ねる。
//   パノラマを撮ったカメラ（球の中心）からの光線 d が、机の紙の平面（Blender から書き出した 4 隅）に当たる所の、紙の uv を出す。
//   ページの画は「部屋の画の紙 × ページ／ページの紙の色」で重ねる（紙の上の光・影・凹凸はそのまま、インクの所だけ暗く）
const PAGE_GLSL = `
uniform sampler2D uPage;
uniform float uPageOn, uPageLod;
uniform vec3 uP0, uPU, uPV, uPageBg;
uniform vec4 uPageRect;
float gPageM = 0.;   // 試作53：画面の上か（0〜1）。画面は光っているので、部屋を暗くする量をここだけ戻す
vec3 deskPage(vec3 d, vec3 c){
  if(uPageOn < .5) return c;
  vec3 n = cross(uPU, uPV);
  float dn = dot(d, n);
  float t = dot(uP0, n)/(abs(dn) < 1e-6 ? 1e-6 : dn);
  vec3 q = d*t - uP0;
  vec2 st = vec2(dot(q, uPU)/dot(uPU, uPU), dot(q, uPV)/dot(uPV, uPV));
  vec2 fs = max(fwidth(st)*1.2, vec2(1e-4));
  gPageM = smoothstep(0., fs.x, st.x)*smoothstep(0., fs.y, st.y)*smoothstep(0., fs.x, 1. - st.x)*smoothstep(0., fs.y, 1. - st.y)*step(0., t);   // 画面全体
  vec2 pu = (st - uPageRect.xy)/(uPageRect.zw - uPageRect.xy);
  vec2 fw = max(fwidth(pu)*1.2, vec2(1e-4));
  float m = smoothstep(vec2(0.), fw, pu).x*smoothstep(vec2(0.), fw, pu).y*smoothstep(vec2(0.), fw, 1. - pu).x*smoothstep(vec2(0.), fw, 1. - pu).y;
  m *= step(0., t);
  vec3 pg = texture(uPage, clamp(pu, 0., 1.), uPageLod).rgb;
  vec3 k = min(pg/max(uPageBg, vec3(.05)), vec3(1.12));
  return mix(c, c*k, m);
}`;

// 試作60：水の中・表面を抜けるゆらぎ（dive.js の diveState が uWater・uShim を決める）。部屋の描き方（SPHERE_F）と滴（DROP_F）で同じ絵になるよう、
//   どちらも画面の点（CSS px）からカメラの光線を引き直す（rayDir）。揺れは画面の点をずらし、青み・水の中の光の筋（コースティクス）・明るさの揺らめきを足す。
//   波紋（同心の輪）は入れない（みずさん 12/10 で外したもの）
const WATER_GLSL = `
uniform vec2 uRes;          // canvas px
uniform float uScale;       // canvas px / CSS px
uniform vec3 uCamPos;
uniform mat3 uCamRot;
uniform float uTan, uAspect;
uniform float uWater, uShim, uWT;   // 水の中（0〜1）・表面を抜ける一瞬（0〜1）・時間（秒）
float hsh(vec2 q){ return fract(sin(dot(q, vec2(127.1, 311.7)))*43758.5453); }
float vnz(vec2 q){ vec2 i = floor(q), f = fract(q); f = f*f*(3. - 2.*f);
  return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 q){ return .5*vnz(q) + .3*vnz(q*2.03 + 7.1) + .2*vnz(q*4.1 + 3.3); }
// 画面の点（CSS px）→ カメラの光線 → 球に当たる所の向き（球の描き方と同じ）
vec3 rayDir(vec2 s){
  vec2 n = vec2(s.x/(uRes.x/uScale)*2. - 1., 1. - s.y/(uRes.y/uScale)*2.);
  vec3 r = normalize(uCamRot*vec3(n.x*uTan*uAspect, n.y*uTan, -1.));
  float b = dot(uCamPos, r), c = dot(uCamPos, uCamPos) - 100.;
  float t = -b + sqrt(max(b*b - c, 0.));
  return normalize(uCamPos + r*t);
}
// 揺れ（CSS px）：大きくゆっくりうねる。表面を抜ける一瞬が一番強い
vec2 wWarp(vec2 px){
  float a = uWater*.45 + uShim;
  if(a < .002) return vec2(0.);
  float H = uRes.y/uScale;
  vec2 q = px/H*2.6;
  vec2 n = vec2(fbm(q + vec2(uWT*.45, 1.7)), fbm(q + vec2(5.2, -uWT*.4))) - .5;
  return n*a*H*.05;
}
// 青み・光の筋・明るさの揺らめき
vec3 wTint(vec3 c, vec2 px){
  float a = uWater + uShim;
  if(a < .002) return c;
  float H = uRes.y/uScale;
  vec2 q = px/H*2.2;
  float f1 = fbm(q + vec2(uWT*.3, -uWT*.22)), f2 = fbm(q*1.5 + vec2(-uWT*.2, uWT*.26) + 3.7);
  float cs = pow(1. - abs(sin((f1 + f2)*4.2)), 4.)*smoothstep(.25, .75, fbm(q*.7 - uWT*.15));   // 水の中の光のゆらめき（やわらかく、まだらに）
  float top = 1. - smoothstep(0., 1.1, px.y/H);                       // 上（水面）から差す光
  float g = dot(c, vec3(.2126, .7152, .0722));
  c = mix(c, mix(vec3(g), c, .6)*vec3(.8, .94, 1.06) + vec3(.0, .015, .03), uWater*.6);
  c += vec3(.78, .9, 1.)*cs*(uShim*.11 + uWater*.03)*(.4 + .6*top);
  c += vec3(.55, .7, .8)*uWater*.05*top;
  c *= 1. + uShim*.09*(fbm(vec2(uWT*9., px.y/H*2.)) - .5)*2.;         // 光の揺らめき
  return c;
}`;

const SPHERE_V = `
in vec3 position;
uniform mat4 modelViewMatrix, projectionMatrix;
out vec3 vDir;
void main(){ vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`;
const SPHERE_F = `
precision highp float;
in vec3 vDir;
${PAGE_GLSL}
${ROOM_GRADE_GLSL}
${WATER_GLSL}
uniform sampler2D uTex;
uniform float uOn, uU0, uLod, uBias, uDim, uSat, uHaze, uGl;
uniform vec3 uHazeCol;
out vec4 o;
const float PI = 3.1415927;
void main(){
  vec3 d = normalize(vDir);
  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y)/uScale;
  if(uWater + uShim > .002) d = rayDir(px + wWarp(px));   // 試作60：水の中の揺れ（滴の描き方と同じ光線）
  // 見る人の側（+z）で、右が画の右になるように（-x を右に）
  float u = atan(-d.x, d.z)/(2.*PI) + uU0;
  float v = acos(clamp(d.y, -1., 1.))/PI;
  float side = smoothstep(-.15, -.85, d.z);   // ページの側（真後ろの所だけ。横の壁は部屋が見える）
  // 机の紙を見ているとき（uGl）は、部屋だけ少しぼかす（紙にピントが合っている）
  vec3 c = uOn > .5 ? textureLod(uTex, vec2(fract(u), v), max(uLod + uBias + 2.6*side*uHaze + 1.3*uGl, 0.)).rgb
                    : mix(vec3(.30, .28, .26), vec3(.78, .76, .72), smoothstep(-.5, .6, d.y));
  c = deskPage(d, c);
  c = roomGrade(c);   // 試作57：白を中立に（木の色はそのまま）
  float g = dot(c, vec3(.2126, .7152, .0722));
  c = mix(vec3(g), c, uSat) * uDim;
  c *= 1. + gPageM*(1./max(uDim, .2) - 1.)*.75;   // 試作53：モニターの画面は暗くしすぎない（光っている）
  c = mix(c, uHazeCol, side*uHaze*.7);
  vec2 vv = (gl_FragCoord.xy/uRes - .5)*vec2(1.2, 1.4);
  c *= 1. - .3*smoothstep(0., .9, dot(vv, vv));
  c = wTint(c, px);
  o = vec4(c, 1.);
}`;
const TITLE_V = `
in vec3 position;
in vec2 uv;
uniform mat4 modelViewMatrix, projectionMatrix;
out vec2 vUv;
void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`;
// 試作56：一文の後ろに、うっすら暗いぼかし（読みやすく。照明や明るい壁に重なっても）。板は一文のまわりに少し余白をとって大きく
//   （uBox が板の中の文字の四角、uPx が板の大きさ CSS px）。ぼかしは文字の形をぼかしたもの＋文字の四角のまわりのやわらかい影。
//   試作56 の途中で波紋（WebGL の水面）を試したが、みずさんの判断（12/10）でやめた。出方は前と同じ「左から現れる」
const TITLE_F = `
precision highp float;
in vec2 vUv;
uniform sampler2D uMap;
uniform float uReveal, uAlpha, uShade;
uniform vec3 uColor;
uniform vec4 uBox;     // 板の uv の中の文字の四角（u0, v0, u1, v1。u は左右反転）
uniform vec2 uPx;      // 板の大きさ（CSS px）
out vec4 o;
void main(){
  // 画は左右反転して描いてある（円筒の内側から見るので）。左（u = 1）から右へ現れる
  vec2 bu = (vUv - uBox.xy)/(uBox.zw - uBox.xy);
  float inb = step(0., bu.x)*step(0., bu.y)*step(bu.x, 1.)*step(bu.y, 1.);
  float a = texture(uMap, clamp(bu, 0., 1.)).a*inb;
  float soft = textureLod(uMap, clamp(bu, 0., 1.), 4.).a;
  float x = 1. - vUv.x;
  float r = smoothstep(x - .18, x, uReveal*1.18);
  // 読みやすく：文字の四角のまわりのやわらかい影（端は消える）＋文字の形のぼかし
  vec2 bc = (uBox.xy + uBox.zw)*.5, bh = abs(uBox.zw - uBox.xy)*.5;
  vec2 pb = (vUv - bc)*uPx/(bh*uPx + 30.);
  float halo = (1. - smoothstep(.55, 1.15, length(pb)))*.34 + soft*.38;
  float vis = r*uAlpha;
  float sh = clamp(halo*uShade, 0., .62)*vis;
  float ta = a*vis;
  o = vec4(uColor*ta, ta + sh*(1. - ta));
}`;

// 試作49：滴の中の部屋（画面いっぱいの 1 枚。円の外は透明）
const DROP_V = `
in vec3 position;
void main(){ gl_Position = vec4(position.xy, 0., 1.); }`;
const DROP_F = `
precision highp float;
${PAGE_GLSL}
${ROOM_GRADE_GLSL}
${WATER_GLSL}
uniform sampler2D uTex;
uniform float uOn, uU0, uBias;
uniform vec3 uHazeCol;
uniform vec2 uC;            // 円の中心（CSS px、上から）
uniform float uR;           // 円の半径（CSS px）
uniform float uSz;          // 正立の部屋の縮み（1 = 画面と同じ大きさ。大きいほど広い景色が円に詰まる）
uniform float uM;           // 0 = 逆さまのレンズ像、1 = 正立の部屋
uniform float uFocus;       // 焦点を越える所のぼけ（lod に足す）
uniform float uDown, uLensTh, uInvZoom;   // レンズ像の向き（下へ rad）・縁の角度・逆さまの像の大きさ
uniform float uLod, uDim, uSat, uAlpha, uRim, uHl, uGl;
uniform float uInk, uWet, uSeed;   // 試作53：紙A の「にじんで溶ける」型（1）。uWet：濡れて透ける進み 0〜1
// 試作61：押した水玉（beads.js）と同じ形。uBS：いびつさ・形のたね・揺れ・揺れの位相、uBE：楕円の伸び、uBStr：転がる伸び（向き x, y・強さ）
//   uSee：部屋が見えてくる進み（0 = 水玉そのまま、1 = 部屋で満ちる）。uEdge：水玉の縁は下の beads.js の滴のまま見せる（縁が画面の外へ出たら 0）
uniform vec4 uBS;
uniform vec2 uBE;
uniform vec3 uBStr;
uniform float uSee, uEdge, uBead;
out vec4 o;
const float PI = 3.1415927;
vec3 pano(vec3 d, float lod){
  if(uOn < .5) return mix(vec3(.30, .28, .26), vec3(.78, .76, .72), smoothstep(-.5, .6, d.y));
  float u = atan(-d.x, d.z)/(2.*PI) + uU0;
  float v = acos(clamp(d.y, -1., 1.))/PI;
  float side = smoothstep(-.15, -.85, d.z);
  vec3 c = textureLod(uTex, vec2(fract(u), v), max(lod + uBias + 2.6*side + 1.3*uGl, 0.)).rgb;
  c = deskPage(d, c);
  return mix(c, uHazeCol, side*.7);
}
// 逆さま：円の中の位置 p（長さ 1 で縁、y 下）→ 魚眼で結んだ向き（右 → 部屋の左、下 → 部屋の上）
vec3 lensDir(vec2 p){
  vec3 fw = uCamRot*vec3(0., 0., -1.), up = uCamRot*vec3(0., 1., 0.), rt = uCamRot*vec3(1., 0., 0.);
  vec3 f = normalize(fw*cos(uDown) - up*sin(uDown));
  vec3 u2 = normalize(up*cos(uDown) + fw*sin(uDown));
  float l = max(length(p), 1e-4);
  float th = l*uLensTh/uInvZoom;
  vec2 d = p/l;
  return normalize(cos(th)*f + sin(th)*(-d.x*rt + d.y*u2));
}
vec3 look(vec2 p, vec2 px, float lod){
  vec3 up = pano(rayDir(uC + p*uR*uSz), lod + uFocus*(1. - uM));
  if(uM >= 1.) return up;
  vec3 inv = pano(lensDir(p), lod + .25 + uFocus);
  return mix(inv, up, uM);
}
// 試作53：紙A。押した所から藍がにじんで広がり、濡れた所ほど紙が水のように透けて部屋が見え、そのまま広がって部屋になる。
//   縁は顔料がたまった濃い輪（water.js のにじみの縁と同じ考え）、紙目のざらつき。滴の縁の屈折・光の輪・影はなし。
vec4 inkMain(vec2 px, vec2 p, float rr, vec2 pw){
  vec2 pd = p/max(rr, 1e-4);
  // 縁の形：向きによって少し出入りする（大きく広がっても形が崩れないよう、向きだけで決める）
  float wob = fbm(pd*1.6 + uSeed) - .5, wob2 = vnz(pd*6. + uSeed*1.7) - .5;
  float re = rr/(1. + .22*wob + .06*wob2);
  vec3 paper = vec3(.98, .98, .972);
  vec3 ink = vec3(.36, .45, .66);                                     // 藍の薄い所
  float fade = 1. - smoothstep(.55, .95, uWet);                       // 進むほど顔料は画面の外へ
  // 縁の外：顔料が紙目に沿って淡くにじみ出す（輪の外へやわらかく消える）
  float halo = (1. - smoothstep(1., 1.22, re))*step(1., re);
  float grainB = fbm(px*.045 + uSeed);                                 // 大きなむら
  if(re >= 1.){
    float a = halo*.32*(.55 + .45*grainB)*fade;
    return vec4(paper*mix(vec3(1.), ink, .8)*a, a);
  }
  float grain = vnz(px*.6)*.6 + vnz(px*1.8)*.4;                       // 紙目
  vec3 room = roomGrade(look(pw, px, uLod));   // 試作57：白を中立に
  float g = dot(room, vec3(.2126, .7152, .0722));
  room = mix(vec3(g), room, uSat)*uDim;
  room *= 1. + gPageM*(1./max(uDim, .2) - 1.)*.75;
  vec2 vv = (gl_FragCoord.xy/uRes - .5)*vec2(1.2, 1.4);
  room *= 1. - .3*smoothstep(0., .9, dot(vv, vv));
  room = wTint(room, px);   // 試作60
  // 濡れて透ける：真ん中から、進むほど外まで。大きなむらに沿って
  float wetR = mix(.1, 1.3, uWet) + .18*(grainB - .5);
  float see = smoothstep(wetR, wetR - .5, re);
  see = max(see, smoothstep(.72, 1., uWet));
  vec3 wash = paper*mix(vec3(1.), ink, (.35 + .3*grainB + .1*grain)*fade);
  vec3 c = mix(wash, room, see);
  // 縁に顔料がたまった輪（内側へやわらかく、紙目でかすれる）
  float ring = smoothstep(.72, .97, re)*smoothstep(1.005, .96, re);
  c = mix(c, c*vec3(.42, .5, .72), ring*(.45 + .3*grain)*fade);
  float inside = 1. - smoothstep(1. - 2./uR, 1., re);
  float a = mix(.32*(.55 + .45*grainB)*fade, 1., inside);
  return vec4(c*a, a);
}
void main(){
  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y)/uScale;
  vec2 p = (px - uC)/uR;
  float rr = length(p);
  vec2 pw = p + wWarp(px)/uR;   // 試作60：水の中の揺れ（部屋の絵だけ。縁の形はそのまま）
  if(uInk > .5){ vec4 k = inkMain(px, p, rr, pw); float a = k.a*uAlpha; o = vec4(k.rgb*uAlpha, a); return; }
  if(uBead > .5){
    // 試作61：別の球を重ねず、下に見えている水玉（beads.js が同じ大きさ・同じ形で描いている）の中に、部屋が奥からにじんで満ちてくる
    vec2 q = p;
    if(uBStr.z > 0.){ float a0 = dot(q, uBStr.xy); q -= uBStr.xy*a0*uBStr.z*(a0 < 0. ? .95 : .55); }
    float ang = atan(q.y, q.x);
    float fw = (1. + uBS.x*(.55*sin(2.*ang + uBS.y) + .35*sin(3.*ang + uBS.y*2.3) + .2*sin(5.*ang + uBS.y*4.1))
                + uBS.z*sin(3.*ang + uBS.w) + uBS.z*.6*sin(2.*ang - uBS.w*1.3))*(1. + uBE.x*cos(2.*ang) + uBE.y*sin(2.*ang));
    float rb = length(q)/max(fw, .05);
    float inB = smoothstep(1., 1. - 1.5/uR, rb);
    if(inB <= 0.){ o = vec4(0.); return; }
    vec2 pn = q/max(fw, .05);
    vec2 pwb = pn + wWarp(px)/uR;
    // 水玉の縁の近くほど外の景色（ページ）を強く曲げて映すので、部屋は真ん中から見えてくる。屈折の奥にあるので、最初はぼけている
    float f0 = mix(-.2, 1.7, uSee);
    float aS = smoothstep(f0, f0 - .75, rb)*smoothstep(0., .3, uSee);
    aS *= 1. - uEdge*smoothstep(.84, .99, rb);
    aS *= inB;
    if(aS <= .002){ o = vec4(0.); return; }
    float lodS = uLod + 2.6*(1. - smoothstep(.15, .9, uSee));
    vec3 c = look(pwb*(1. + .25*rb*rb*(1. - uSee)), px, lodS);
    c = roomGrade(c);
    float g = dot(c, vec3(.2126, .7152, .0722));
    c = mix(vec3(g), c, uSat)*uDim;
    c *= 1. + gPageM*(1./max(uDim, .2) - 1.)*.75;
    vec2 vv = (gl_FragCoord.xy/uRes - .5)*vec2(1.2, 1.4);
    c *= 1. - .3*smoothstep(0., .9, dot(vv, vv));
    c = wTint(c, px);
    float a = aS*uAlpha;
    o = vec4(c*a, a);
    return;
  }
  // 円の外：紙に落ちる滴の影（右下へ少しずれる）
  float sh = (1. - smoothstep(.96, 1.22, length(p - vec2(.05, .08))))*.2*uRim;
  float inside = smoothstep(1., 1. - 1.5/uR, rr);
  if(inside <= 0.){ o = vec4(0., 0., 0., sh); return; }
  // 縁の屈折：外側ほど広い向きが詰まって映る。色ごとに少しずらす
  float s = smoothstep(.6, 1., rr)*uRim;
  vec2 pd = p/max(rr, 1e-4);
  vec3 c;
  if(s > .001){
    float k = s*s;
    c = vec3(look(pw*(1. + .62*k), px, uLod).r, look(pw*(1. + .7*k), px, uLod).g, look(pw*(1. + .8*k), px, uLod).b);
  } else c = look(pw, px, uLod);
  c = roomGrade(c);   // 試作57：白を中立に
  float g = dot(c, vec3(.2126, .7152, .0722));
  c = mix(vec3(g), c, uSat)*uDim;
  c *= 1. + gPageM*(1./max(uDim, .2) - 1.)*.75;   // 試作53：モニターの画面（ふつうの描き方と同じ）
  vec2 vv = (gl_FragCoord.xy/uRes - .5)*vec2(1.2, 1.4);
  c *= 1. - .3*smoothstep(0., .9, dot(vv, vv));
  c = wTint(c, px);   // 試作60
  // 縁：暗く締まり、内側に光の輪（光の来る左上で明るい）、右下の底に集まる光、左上の照り
  float li = .5 + .5*dot(pd, normalize(vec2(-.6, -.8)));
  c *= 1. - .55*smoothstep(.82, 1., rr)*uRim;
  c += uRim*vec3(.96, .97, 1.)*exp(-pow((rr - .905)/.03, 2.))*(.12 + .4*li);
  c += uRim*vec3(.7, .8, .95)*smoothstep(.72, .95, rr)*smoothstep(1., .95, rr)*max(dot(pd, normalize(vec2(.6, .8))), 0.)*.3;
  vec2 hl = p - vec2(-.4, -.46);
  c += uRim*uHl*vec3(.97, .98, 1.)*smoothstep(.2, .0, length(hl*vec2(1., 1.5)))*.6;
  float a = inside*uAlpha;
  o = vec4(c*a, a + sh*(1. - a));
}`;

let imgP = null;
export function roomImage() {
  if (!imgP) {
    imgP = new Promise((res, rej) => {
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => res(img);
      img.onerror = rej;
      img.src = ROOM.url;
    });
  }
  return imgP;
}

const hiImgs = {};
const hiDone = {};
// 試作51：もう画になっているか（トップで、届いていれば場面転換の前に 4K に差し替える）
export const hiReady = (url) => !!hiDone[url];
// 試作55：<img> と img.decode() ではなく、fetch と createImageBitmap（ブラウザの別スレッドで CPU に展開）で用意する。
//   img.decode() は、ページの描画用にも画を GPU へ載せてしまい（WebGL とは別に）、8K では About に入った所で 90ms 止まっていた
export function hiImage(url) {
  if (!hiImgs[url]) {
    hiImgs[url] = fetch(url)
      .then((r) => { if (!r.ok) throw new Error(`${r.status} ${url}`); return r.blob(); })
      .then((b) => createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))
      .then((bm) => { bm.url = url; hiDone[url] = true; return bm; });
  }
  return hiImgs[url];
}
// 先に読み込みだけ始めておく（トップで押した時。About で差し替える）
export function prefetchHi(mobile) {
  hiImage(mobile ? ROOM.hi4k : ROOM.hi8k).catch(() => {});
}

// CSS の値（vw・clamp など）を px に
function cssPx(v) {
  const el = document.createElement('div');
  el.style.cssText = `position:absolute;visibility:hidden;width:${v}`;
  document.body.appendChild(el);
  const w = el.getBoundingClientRect().width;
  el.remove();
  return w;
}

// 試作55：大きな画を、何コマかに分けて GPU に載せる。ミップマップの各段は createImageBitmap で縮め（ブラウザの別スレッド）、
//   1 コマに載せるのは px 画素まで（PC 2M＝8MB・スマホ 1M）。generateMipmap（8K では重い）は使わない
//   flipY：上下を返して載せる（CanvasTexture と同じ向き）。wrap：横を回すか。aniso：異方性フィルタ
async function streamTexture(renderer, img, { px = 1 << 21, flipY = false, wrap = true, aniso = 1 } = {}) {
  const gl = renderer.getContext();
  const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
  const levels = Math.floor(Math.log2(Math.max(W, H))) + 1;
  const tex = gl.createTexture();
  const bind = () => renderer.state.bindTexture(gl.TEXTURE_2D, tex);
  bind();
  gl.texStorage2D(gl.TEXTURE_2D, levels, gl.RGBA8, W, H);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap ? gl.REPEAT : gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const af = aniso > 1 && renderer.extensions.get('EXT_texture_filter_anisotropic');
  if (af) gl.texParameterf(gl.TEXTURE_2D, af.TEXTURE_MAX_ANISOTROPY_EXT, aniso);
  const opt = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
  const bopt = flipY ? { ...opt, imageOrientation: 'flipY' } : opt;
  const nextFrame = () => new Promise((res) => requestAnimationFrame(res));
  let budget = 0, frames = 0, worst = 0, prev = 0;
  let src = img;
  for (let lv = 0; lv < levels; lv++) {
    const w = Math.max(1, W >> lv), h = Math.max(1, H >> lv);
    // この段の画（1 つ上の段から半分に）
    const lvImg = lv === 0 ? img : await createImageBitmap(src, { ...opt, resizeWidth: w, resizeHeight: h, resizeQuality: 'high' });
    if (src !== img && src !== lvImg) src.close();
    src = lvImg;
    const band = Math.max(1, Math.floor(px / w));
    for (let y = 0; y < h; y += band) {
      const bh = Math.min(band, h - y);
      const part = bh === h && lv > 0 && !flipY ? lvImg : await createImageBitmap(lvImg, 0, y, w, bh, bopt);
      if (budget + w * bh > px) {
        const now = await nextFrame();
        if (prev) worst = Math.max(worst, now - prev);
        prev = now; frames++; budget = 0;
      }
      budget += w * bh;
      bind();
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
      gl.texSubImage2D(gl.TEXTURE_2D, lv, 0, flipY ? h - y - bh : y, w, bh, gl.RGBA, gl.UNSIGNED_BYTE, part);
      if (part !== lvImg) part.close();
    }
  }
  if (src !== img) src.close();
  return { tex, frames, worst: Math.round(worst) };
}

// 試作60：CPU で描いた canvas（机の画面）を、帯ごとに getImageData で読んで何コマかに分けて載せる（上下は返して＝CanvasTexture と同じ向き）。
//   ミップマップは最後に GPU で作る（2K ほどの画なら一瞬）
async function streamCanvas(renderer, canvas, { px = 1 << 20, aniso = 1 } = {}) {
  const gl = renderer.getContext();
  const x = canvas.getContext('2d', { willReadFrequently: true });
  const W = canvas.width, H = canvas.height;
  const levels = Math.floor(Math.log2(Math.max(W, H))) + 1;
  const tex = gl.createTexture();
  const bind = () => renderer.state.bindTexture(gl.TEXTURE_2D, tex);
  bind();
  gl.texStorage2D(gl.TEXTURE_2D, levels, gl.RGBA8, W, H);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const af = aniso > 1 && renderer.extensions.get('EXT_texture_filter_anisotropic');
  if (af) gl.texParameterf(gl.TEXTURE_2D, af.TEXTURE_MAX_ANISOTROPY_EXT, aniso);
  const band = Math.max(1, Math.floor(px / W));
  let frames = 0, worst = 0, prev = 0;
  for (let y = 0; y < H; y += band) {
    if (y > 0) {
      const now = await new Promise((res) => requestAnimationFrame(res));
      if (prev) worst = Math.max(worst, now - prev);
      prev = now; frames++;
    }
    const bh = Math.min(band, H - y);
    const d = x.getImageData(0, y, W, bh);
    bind();
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, H - y - bh, W, bh, gl.RGBA, gl.UNSIGNED_BYTE, d.data);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  }
  bind();
  gl.generateMipmap(gl.TEXTURE_2D);
  return { tex, frames, worst: Math.round(worst) };
}

export class OtherSide {
  constructor(canvas, { maxDpr = 1.5, mobile = false, hi = false, alpha = false } = {}) {
    this.cv = canvas;
    this.mobile = mobile;
    this.maxDpr = maxDpr;
    // alpha：トップでページの上に重ねるとき（滴の外は透明）
    const r = new WebGLRenderer({ canvas, antialias: !mobile, alpha, premultipliedAlpha: true, powerPreference: 'high-performance' });
    r.autoClear = true;
    r.setClearColor(0x2b2925, 1);
    this.renderer = r;
    this.scene = new Scene();
    this.cam = new PerspectiveCamera(50, 1, 0.05, 60);
    this.cam.rotation.order = 'YXZ';

    // 部屋
    const tex = new Texture();
    tex.flipY = false;
    tex.wrapS = RepeatWrapping; tex.wrapT = ClampToEdgeWrapping;
    tex.minFilter = LinearMipmapLinearFilter; tex.magFilter = LinearFilter;
    this.su = {
      uTex: { value: tex }, uOn: { value: 0 }, uU0: { value: ROOM.u },
      uLod: { value: ABOUT_VIEW.lod }, uBias: { value: 0 }, uDim: { value: ABOUT_VIEW.dim }, uSat: { value: ABOUT_VIEW.sat },
      uHaze: { value: 1 }, uHazeCol: { value: new Vector3(...HAZE) }, uRes: { value: [1, 1] }, uGl: { value: 0 },
      // 試作60：カメラの光線（水の中の揺れで引き直す）と、水の中・表面のゆらぎ（dive.js）
      uScale: { value: 1 }, uCamPos: { value: new Vector3() }, uCamRot: { value: new Matrix3() }, uTan: { value: 1 }, uAspect: { value: 1 },
      uWater: { value: 0 }, uShim: { value: 0 }, uWT: { value: 0 },
      // 試作51：机の紙のページ（setPage で載せる）
      uPage: { value: null }, uPageOn: { value: 0 }, uPageLod: { value: 0 }, uPageBg: { value: new Vector3(0.95, 0.94, 0.91) },
      uP0: { value: new Vector3(...DESK.p0) }, uPU: { value: new Vector3(...DESK.p1).sub(new Vector3(...DESK.p0)) },
      uPV: { value: new Vector3(...DESK.p2).sub(new Vector3(...DESK.p0)) }, uPageRect: { value: [0, 0, 1, 1] },
    };
    const sphere = new Mesh(
      new SphereGeometry(R_ROOM, mobile ? 48 : 72, mobile ? 24 : 36),
      new RawShaderMaterial({ glslVersion: GLSL3, vertexShader: SPHERE_V, fragmentShader: SPHERE_F, uniforms: this.su, side: BackSide, depthWrite: false }),
    );
    sphere.renderOrder = 0;
    this.scene.add(sphere);

    // 見出し（形は resize で決める）
    this.tu = { uMap: { value: null }, uReveal: { value: 1 }, uAlpha: { value: 0.94 }, uColor: { value: new Vector3(0.957, 0.949, 0.925) },
      // 試作56：後ろのぼかし（TITLE_F）
      uShade: { value: 1 }, uBox: { value: [0, 0, 1, 1] }, uPx: { value: [1, 1] } };
    this.titleMat = new RawShaderMaterial({ glslVersion: GLSL3, vertexShader: TITLE_V, fragmentShader: TITLE_F, uniforms: this.tu, side: BackSide, transparent: true, depthTest: false, depthWrite: false, premultipliedAlpha: true });
    this.title = null;

    // 試作49：滴の中の部屋（drop）。球と同じ画・同じカメラの光線
    this.du = {
      uTex: this.su.uTex, uOn: this.su.uOn, uU0: this.su.uU0, uBias: this.su.uBias, uHazeCol: this.su.uHazeCol, uRes: this.su.uRes, uGl: this.su.uGl,
      uPage: this.su.uPage, uPageOn: this.su.uPageOn, uPageLod: this.su.uPageLod, uPageBg: this.su.uPageBg,
      uP0: this.su.uP0, uPU: this.su.uPU, uPV: this.su.uPV, uPageRect: this.su.uPageRect,
      uScale: this.su.uScale, uCamPos: this.su.uCamPos, uCamRot: this.su.uCamRot, uTan: this.su.uTan, uAspect: this.su.uAspect,
      uWater: this.su.uWater, uShim: this.su.uShim, uWT: this.su.uWT,
      uC: { value: [0, 0] }, uR: { value: 1 }, uSz: { value: 1 }, uM: { value: 1 }, uFocus: { value: 0 },
      uDown: { value: 0 }, uLensTh: { value: 2.1 }, uInvZoom: { value: 1 },
      uLod: { value: ABOUT_VIEW.lod }, uDim: { value: ABOUT_VIEW.dim }, uSat: { value: ABOUT_VIEW.sat }, uAlpha: { value: 1 }, uRim: { value: 1 }, uHl: { value: 1 },
      uInk: { value: 0 }, uWet: { value: 0 }, uSeed: { value: 0 },
      uBead: { value: 0 }, uBS: { value: [0, 0, 0, 0] }, uBE: { value: [0, 0] }, uBStr: { value: [1, 0, 0] }, uSee: { value: 1 }, uEdge: { value: 0 },
    };
    this.dropScene = new Scene();
    this.dropCam = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const dq = new Mesh(new PlaneGeometry(2, 2), new RawShaderMaterial({ glslVersion: GLSL3, vertexShader: DROP_V, fragmentShader: DROP_F, uniforms: this.du, depthTest: false, depthWrite: false, blending: NoBlending }));
    dq.frustumCulled = false;
    this.dropScene.add(dq);

    this.ready = roomImage().then((img) => {
      tex.image = img;
      tex.needsUpdate = true;
      this.su.uOn.value = 1;
      this.tex = tex;
      if (hi) this.useHi();
    }).catch(() => {});
    this.fontReady = (document.fonts ? Promise.all([document.fonts.load(`500 100px "Noto Sans JP"`, '意図を汲み、心が動く形に'), document.fonts.load(`500 100px "Inter Tight"`, 'Web')]).catch(() => {}) : Promise.resolve()).then(() => { this.titleKey = ''; this.layoutTitle(); });
    this.look = { yaw: 0, pitch: 0 };
    this.glance = 0;   // 試作51：1 = 机の紙を見ている（場面転換の終わり。About で部屋全体へ引く）
    this.dolly = 0;    // 試作60：入りきった所より後ろにいる量（転換の間、前へ進み続ける。dive.js）
    this.wx = { w: 0, shim: 0, time: 0, lod: 0, dim: 1 };   // 試作60：水の中・表面のゆらぎ（dive.js の diveState）
    this.fx = { lod: ABOUT_VIEW.lod, dim: ABOUT_VIEW.dim, sat: ABOUT_VIEW.sat, reveal: 1, titleAlpha: 0.94 };
    this.resize();
  }

  // 高解像度の画：届いて画になったら差し替える（ぼかしの数え方は 2K のまま。uBias で合わせる）
  hiUrl() {
    const max = this.renderer.capabilities.maxTextureSize || 4096;
    return !this.mobile && max >= 8192 ? ROOM.hi8k : ROOM.hi4k;
  }
  // 試作54：トップ（4K）と About（PC は 8K）で同じ部屋を使うので、大きい方へは替え直せる（小さい方へは戻さない）
  // 試作55：GPU へは何コマかに分けて載せる（一度に載せると PC の 8K で 0.13 秒、トップの 4K でも 1〜2 コマ止まっていた）。
  //   載せ切るまでは今の画のまま描き、載せ切ったコマで差し替える
  useHi(url = this.hiUrl()) {
    const rank = (u) => (u === ROOM.hi8k ? 2 : 1);
    if (this.hiP && rank(url) <= rank(this.hiWant)) return this.hiP;
    this.hiWant = url;
    const t0 = performance.now();
    this.hiP = hiImage(url).then(async (img) => {
      if (this.hiWant !== url) return this.hiLog;   // もっと大きい画を頼んだあとに届いた
      const t1 = performance.now();
      const up = await streamTexture(this.renderer, img, { px: this.mobile ? 1 << 20 : 1 << 21 });
      const iw = img.width;
      img.close();   // GPU に載せたので、CPU の画（8K で 128MB）は手放す（同じ画を二度載せることはない：hiP で受ける）
      if (this.hiWant !== url) { this.renderer.getContext().deleteTexture(up.tex); return this.hiLog; }
      // three.js には外で作ったテクスチャとして渡す（載せ直さない）
      const old = this.tex, oldGl = this.hiGl;
      const t = new ExternalTexture(up.tex);
      this.tex = t;
      this.hiGl = up.tex;
      this.su.uTex.value = t;
      this.su.uBias.value = Math.log2(iw / 2048);
      if (old) old.dispose();
      if (oldGl) this.renderer.getContext().deleteTexture(oldGl);
      this.hiLog = { url: img.url.split('/').pop(), w: iw, loadMs: Math.round(t1 - t0), uploadMs: Math.round(performance.now() - t1), frames: up.frames, worstMs: up.worst };
      return this.hiLog;
    }).catch(() => null);
    return this.hiP;
  }

  resize() {
    const dpr = Math.min(devicePixelRatio || 1, this.maxDpr);
    // 試作55：大きさが変わっていなければ canvas を作り直さない（転換・About に入るたびに呼ぶので）
    const same = this.w === innerWidth && this.h === innerHeight && this.dpr === dpr;
    this.w = innerWidth; this.h = innerHeight; this.dpr = dpr;
    if (!same) {
      this.renderer.setPixelRatio(dpr);
      this.renderer.setSize(this.w, this.h, false);
    }
    this.aspect = this.w / this.h;
    this.portrait = this.aspect < 0.9;
    // 試作81（みずさん 12/11、実機のスマホ）：縦長の画面では、左の 2 つの物（ラジオ・本棚＝01 経歴・03 大切にしていること）が画面の外にあり、
    //   端の小さな点だけで押せなかった。部屋の物 5 つが 1 画面目に収まるよう、画角を少し広げ（62 → 72°）、少し左を向く（yaw0）
    this.fov0 = this.portrait ? 72 : 48;
    this.yaw0 = this.portrait ? 0.075 : 0;
    this.su.uRes.value = [this.w * this.renderer.getPixelRatio(), this.h * this.renderer.getPixelRatio()];
    this.layoutTitle();
  }

  // カメラ（入りきった所＝About の 1 画面目。look で少し見回す）
  pose() {
    const p = { x: 0, y: 0, z: Z_END - this.dolly, yaw: -Math.PI + this.yaw0, pitch: ROOM.pitch, roll: 0, fov: this.fov0 };
    const g = this.glance;
    if (g > 0) {
      const a = this.glanceAim();
      p.yaw = lerp(p.yaw, a.yaw, g); p.pitch = lerp(p.pitch, a.pitch, g); p.fov = lerp(p.fov, a.fov, g);
    }
    return p;
  }

  // 試作51：机の紙を見る向き。試作53：右のモニターの画面の真ん中を
  glanceAim() {
    const c = new Vector3(...DESK.p1).add(new Vector3(...DESK.p2)).multiplyScalar(0.5);   // 右下と左上の真ん中＝画面の中心
    const t = c.normalize().multiplyScalar(R_ROOM).sub(new Vector3(0, 0, Z_END));
    let yaw = Math.atan2(-t.x, -t.z);
    if (yaw > 0) yaw -= Math.PI * 2;
    const pitch = Math.atan2(t.y, Math.hypot(t.x, t.z));
    // 試作53：モニターの画面の幅（球の中心から見た角度。約 10°）が、画面の横の 6 割ほど
    const wDeg = (new Vector3(...DESK.p0).angleTo(new Vector3(...DESK.p1)) * 180) / Math.PI;
    const hf = wDeg / 0.6;
    const fov = (2 * Math.atan(Math.tan((hf * Math.PI) / 360) / this.aspect) * 180) / Math.PI;
    return { yaw, pitch, fov: Math.min(fov, this.fov0) };
  }

  // 試作51：机の紙にページの画を載せる（canvas、紙の uv の四角、ページの紙の色）
  // 試作55：何コマかに分けて GPU に載せ、載せ切ったら差し替える（一度に載せると、転換の最初のコマが PC で 35〜50ms 止まっていた）
  async setPage({ canvas, rect, bg }) {
    const n = (this.pageN = (this.pageN || 0) + 1);
    // 試作60：canvas（CPU で描いたもの）から帯ごとに画素を読んで載せ、ミップマップは GPU で作る（streamCanvas）。
    //   前の createImageBitmap で切り出す形は、CPU の画では上下を返す・縮める所がメインスレッドで走り、PC でも 0.2 秒止まっていた
    //   （試作60 で転換の途中に机の画面を用意するようにしたので目立った）
    const up = await streamCanvas(this.renderer, canvas, { px: this.mobile ? 1 << 19 : 1 << 20, aniso: Math.min(8, this.renderer.capabilities.getMaxAnisotropy()) });
    const gl = this.renderer.getContext();
    if (n !== this.pageN) { gl.deleteTexture(up.tex); return; }   // あとから別のページを頼まれた
    if (this.su.uPage.value) this.su.uPage.value.dispose();
    if (this.pageGl) gl.deleteTexture(this.pageGl);
    this.pageGl = up.tex;
    this.su.uPage.value = new ExternalTexture(up.tex);
    this.su.uPageRect.value = rect;
    this.su.uPageBg.value.set(...bg);
    this.su.uPageOn.value = 1;
  }

  // 試作51：球の中心からの向き dir の所が、今の絵の画面のどこか（CSS px）。後ろや画面の外は on: false
  screenOf(dir) {
    const v = new Vector3(...dir).normalize().multiplyScalar(R_ROOM);
    const cv = v.clone().applyMatrix4(this.cam.matrixWorldInverse);
    v.project(this.cam);
    return { x: (v.x * 0.5 + 0.5) * this.w, y: (-v.y * 0.5 + 0.5) * this.h, front: cv.z < 0 };
  }
  // 見かけの角度（rad）→ 画面の px（今の画角で）
  pxPerRad() {
    return this.h / 2 / Math.tan((this.cam.fov * Math.PI) / 360);
  }

  // About の見え方に戻す（入りきった所）
  setK() {
    this.fx.lod = ABOUT_VIEW.lod; this.fx.dim = ABOUT_VIEW.dim; this.fx.sat = ABOUT_VIEW.sat;
  }

  applyCamera() {
    const p = this.pose();
    const c = this.cam;
    c.fov = p.fov;
    c.aspect = this.aspect;
    c.updateProjectionMatrix();
    c.position.set(p.x, p.y, p.z);
    c.rotation.set(p.pitch + this.look.pitch, p.yaw + this.look.yaw, p.roll);
    c.updateMatrixWorld(true);
    return p;
  }

  // 試作60：カメラの光線と水のゆらぎ（render と drop で同じ）
  water() {
    const s = this.su, w = this.wx;
    s.uScale.value = this.renderer.getPixelRatio();
    s.uCamPos.value.copy(this.cam.position);
    s.uCamRot.value.setFromMatrix4(this.cam.matrixWorld);
    s.uTan.value = Math.tan((this.cam.fov * Math.PI) / 360);
    s.uAspect.value = this.aspect;
    s.uWater.value = w.w; s.uShim.value = w.shim; s.uWT.value = w.time;
  }

  render() {
    this.applyCamera();
    this.water();
    this.su.uLod.value = this.fx.lod + this.wx.lod;
    this.su.uDim.value = this.fx.dim * this.wx.dim;
    this.su.uSat.value = this.fx.sat;
    this.su.uGl.value = this.glance;
    this.su.uPageLod.value = Math.max(0, this.fx.lod) * 1.6 + this.wx.lod * 1.4;
    this.tu.uReveal.value = this.fx.reveal;
    this.tu.uAlpha.value = this.fx.titleAlpha;
    if (this.title) this.title.visible = this.fx.reveal > 0.001 && this.fx.titleAlpha > 0.001;
    this.renderer.setClearColor(0x2b2925, 1);
    this.renderer.render(this.scene, this.cam);
  }

  // 試作49：滴の中の部屋。s：{ cx, cy, r（CSS px）, sz, m, focus, down, invZoom, rim, hl, alpha, lod, dim, sat }
  drop(s) {
    this.applyCamera();
    this.water();
    const d = this.du;
    d.uC.value = [s.cx, s.cy];
    d.uR.value = Math.max(s.r, 0.5);
    d.uSz.value = s.sz ?? 1;
    d.uM.value = s.m ?? 1;
    d.uFocus.value = s.focus ?? 0;
    d.uDown.value = s.down ?? 0;
    d.uInvZoom.value = s.invZoom ?? 1;
    d.uRim.value = s.rim ?? 1;
    d.uHl.value = s.hl ?? 1;
    d.uAlpha.value = s.alpha ?? 1;
    d.uLod.value = (s.lod ?? ABOUT_VIEW.lod) + this.wx.lod;
    d.uDim.value = (s.dim ?? ABOUT_VIEW.dim) * this.wx.dim;
    d.uSat.value = s.sat ?? ABOUT_VIEW.sat;
    d.uInk.value = s.ink ? 1 : 0;
    d.uWet.value = s.wet ?? 0;
    d.uSeed.value = s.seed ?? 0;
    const bs = s.bead;   // 試作61：押した水玉の形（無ければ前の丸い球）
    d.uBead.value = bs ? 1 : 0;
    if (bs) {
      d.uBS.value = [bs.irr, bs.seed, bs.w, bs.ph];
      d.uBE.value = [bs.ex, bs.ey];
      d.uBStr.value = [bs.dx, bs.dy, bs.ks];
      d.uSee.value = s.see ?? 1;
      d.uEdge.value = s.edge ?? 0;
    }
    this.su.uGl.value = this.glance;
    this.su.uPageLod.value = this.wx.lod * 1.4;   // 試作60：水の中では机の画面もぼける
    this.renderer.setClearColor(0x000000, 0);
    this.renderer.render(this.dropScene, this.dropCam);
  }

  // About の見出しを、入りきった所（k = 1）で About ページの見出しと同じあたりに来るように、円筒の上に置く
  // 試作53：見出しは「About」の大きな英字から、何者かが伝わる一文（About ページの h1.ab-title）に。
  //   行の分け方・大きさ・位置は h1 と同じ（h1 の .ab-ln と <wbr> の所でだけ折り返す。左上、机の画面に重ならない所）
  layoutTitle() {
    if (!this.cam) return;
    const W = this.w, H = this.h;
    const el = document.querySelector('.ab-title');
    if (!el) return;
    const cs = getComputedStyle(el);
    const fs = parseFloat(cs.fontSize), lh = parseFloat(cs.lineHeight) || fs * 1.2;
    const r0 = el.getBoundingClientRect();
    const key = [W, H, fs, r0.left, r0.top + window.scrollY, r0.width, document.fonts && document.fonts.check(`500 10px "Noto Sans JP"`, '整')].join();
    if (key === this.titleKey) return;
    this.titleKey = key;
    // 折り返しの候補：.ab-ln の切れ目（必ず改行）と <wbr>（入らなければ改行）
    const blocks = [...el.querySelectorAll('.ab-ln')].map((ln) => {
      const segs = []; let cur = '';
      ln.childNodes.forEach((n) => { if (n.nodeName === 'WBR') { segs.push(cur); cur = ''; } else cur += n.textContent; });
      segs.push(cur);
      return segs;
    });
    // 文字の画は画面の 4 倍の細かさで描く（前は 160px 固定。試作55 で見出しが 15px になり、160px では大きすぎる画を毎回 GPU に載せていた）
    const K = Math.min(160 / fs, 4 * this.renderer.getPixelRatio());
    const font = `${cs.fontWeight} ${fs * K}px ${cs.fontFamily}`;
    const c = document.createElement('canvas');
    // 試作55：CPU で描く（GPU の canvas だと、見出しが初めて現れるコマで和文の字形をまとめて GPU で描き、PC でも 90ms 止まっていた）
    const x = c.getContext('2d', { willReadFrequently: true });
    const ls = parseFloat(cs.letterSpacing) || 0;
    const setFont = () => { x.font = font; if ('letterSpacing' in x) x.letterSpacing = `${ls * K}px`; };
    setFont();
    const maxW = r0.width * K;
    const lines = [];
    for (const segs of blocks) {
      let line = '';
      for (const sg of segs) {
        if (line && x.measureText(line + sg).width > maxW) { lines.push(line); line = sg; } else line += sg;
      }
      lines.push(line);
    }
    const padC = Math.ceil(fs * K * 0.15);
    const lhC = lh * K;
    const tw = Math.max(...lines.map((l) => x.measureText(l).width));
    c.width = Math.ceil(tw + padC * 2); c.height = Math.ceil(lhC * lines.length + padC * 2);
    setFont();
    x.fillStyle = '#fff';
    x.textBaseline = 'middle';
    x.translate(c.width, 0); x.scale(-1, 1);   // 円筒の内側から見るので、左右反転して描く
    lines.forEach((l, i) => x.fillText(l, padC, padC + lhC * (i + 0.5)));
    // 画面の上での四角（h1 と同じ。スクロール 0 の所）
    const sc = 1 / K;
    const wPx = c.width * sc, hPx = c.height * sc;
    const left = r0.left - padC * sc;
    const top = r0.top + window.scrollY - padC * sc;
    const bottom = top + hPx;
    // 入りきった所のカメラから、円筒に当たる所を出す
    const keepLook = this.look, keepG = this.glance, keepD = this.dolly;
    this.look = { yaw: 0, pitch: 0 }; this.glance = 0; this.dolly = 0;
    this.applyCamera();
    const hit = (sx, sy) => {
      const ndc = new Vector3((sx / W) * 2 - 1, -(sy / H) * 2 + 1, 0.5).unproject(this.cam);
      const o = this.cam.position.clone();
      const d = ndc.sub(o).normalize();
      const a = d.x * d.x + d.z * d.z, b = 2 * (o.x * d.x + o.z * d.z), cc = o.x * o.x + o.z * o.z - R_TITLE * R_TITLE;
      const t = (-b + Math.sqrt(b * b - 4 * a * cc)) / (2 * a);
      return o.add(d.multiplyScalar(t));
    };
    // 高さは左の端（壁がこちらへ回り込んで近く、大きく見える側）で合わせる。右へ行くほど遠く、少し小さく見える
    // 試作56：板は一文のまわりに少し余白をとる（後ろのぼかしの分）
    const midY = (top + bottom) / 2, nearX = left + wPx * 0.08;
    const PAD = 44;
    const L = left - PAD, R = left + wPx + PAD, T = top - PAD, B = bottom + PAD;
    const pl = hit(L, midY), pr = hit(R, midY), pt = hit(nearX, T), pb = hit(nearX, B);
    const th = (sx) => { const p = hit(sx, midY); return Math.atan2(p.x, p.z); };
    const yAt = (sy) => hit(nearX, sy).y;
    this.look = keepLook; this.glance = keepG; this.dolly = keepD;
    const thL = Math.atan2(pl.x, pl.z), thR = Math.atan2(pr.x, pr.z);
    const h = pt.y - pb.y;
    const uOf = (sx) => (th(sx) - thR) / (thL - thR), vOf = (sy) => (yAt(sy) - pb.y) / h;
    this.tu.uBox.value = [uOf(left + wPx), vOf(bottom), uOf(left), vOf(top)];
    this.tu.uPx.value = [R - L, B - T];
    if (this.title) { this.scene.remove(this.title); this.title.geometry.dispose(); }
    if (this.tu.uMap.value) this.tu.uMap.value.dispose();
    const t = new CanvasTexture(c);
    t.minFilter = LinearMipmapLinearFilter;
    t.anisotropy = 4;
    this.tu.uMap.value = t;
    this.renderer.initTexture(t);   // 見出しが現れる前に載せておく（小さい画なので一瞬）
    this.title = new Mesh(new CylinderGeometry(R_TITLE, R_TITLE, h, 96, 1, true, thR, thL - thR), this.titleMat);
    this.title.position.y = (pt.y + pb.y) / 2;
    this.title.renderOrder = 1;
    this.scene.add(this.title);
  }

  // 今の絵を小さな JPEG に（ページをまたぐ間、次のページの最初の 1 枚に敷く）
  snapshot(w = 720) {
    this.render();
    const c = document.createElement('canvas');
    c.width = w; c.height = Math.round((w * this.h) / this.w);
    const x = c.getContext('2d');
    x.drawImage(this.cv, 0, 0, c.width, c.height);
    try { return c.toDataURL('image/jpeg', 0.84); } catch { return null; }
  }
}
