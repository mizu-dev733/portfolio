// 紙B の水滴の映り込みと光：実在の部屋の HDRI から作った環境マップ
// 試作36：Poly Haven「Brown Photostudio 02」（Sergej Majboroda、CC0。https://polyhaven.com/a/brown_photostudio_02）。
// 黒い壁に大きな格子窓のある部屋で、明暗の差がはっきりしている（試作20〜35 の「Lebombo」は明るい部屋で、滴の中で形が分からなかった）。
// public/env/photostudio-512.webp（512×256、可逆 WebP、約 99KB）。tools/hdri36.py で 1k の .hdr を縮め、x/(1+x) とガンマで 8bit に押し込んだもの。
// 見る人はほぼ真上から紙を見るので、そのままだと天井しか映らない。少し斜めから見ている体で、窓が左上（光の向き）に来るよう回す。

// 試作47：About の「こっち側」と同じ部屋（Blender で作った仕事部屋）に。public/env/room-blender-512.webp（512×256、可逆 WebP、tools/room47.py）。
// 窓の外の空だけ、カメラから見える分を 15 倍に明るくしてレンダー（部屋を照らす光はそのまま）。窓がいちばん明るい（最大 74、前の画は 114）。
// 部屋の中の明るさ（中央値）は前の画とそろえてある。窓は u 0.49・地平の 0.06 rad 上（前の画は上の方の高窓）。桟のない一枚窓に白いレースのカーテン。
// 前の画に戻すとき：ENV_URL を photostudio-512.webp に、下の 5 つの定数を「前：」の値に。
// 試作48：磨いた部屋（tools/room48.py）。窓の外の空だけカメラから 15 倍、窓の外を抑える板も外して書き出し（render_env_v2.py）＝窓がいちばん明るい（最大 68）。
//   窓の形と位置は試作47 と同じなので、下の定数はそのまま（明るい所の重心は葉のすき間の空で u 0.53 と少し右）。前：room-blender-512.webp
// 試作50：本物の素材の部屋（tools/room50.py、render_env_v3.py）。窓の外の HDRI はカメラから 1.5 倍＝窓が最大 71 で v2（68）とそろえた。
//   窓の形と位置は同じなので、下の定数はそのまま（明るい所の重心は u 0.54）。前：room-blender-v2-512.webp
// 試作51：見ている人の時間帯の部屋（room-time.js、tools/room51.py、render_v4.py の env）。明るさの掛け方は 4 枚とも昼の画と同じ
//   （夜は暗いまま。窓の外が暗いので、吊り照明がいちばん明るい点として映る）。窓の形と位置は同じなので、下の定数はそのまま。前：room-blender-v3-512.webp
import { roomTime } from './room-time.js';
import { ROOM_GRADE_GLSL } from './room-grade.js';
// 試作53：v5 の部屋（机にモニター 2 台など。tools/room53.py）。窓の形と位置は同じなので、下の定数はそのまま。前：room-blender-v4-<時間帯>-512.webp
//   当面は昼だけ（部屋の画と同じ。other-side.js の RT_IMG）。朝・夕方・夜の v5 の 512 は書き出してあるので、時間帯ごとに戻すときは 'day' を roomTime() に
// 試作59：v7（サイドボードにみずさんのカメラ・壁の照明と吊り鉢なし・左のモニターはエディタ。tools/room59.py）。前：room-blender-v6-day-512.webp
// 試作57：v6（額にみずさんの写真・本棚の作り込み。昼だけ、tools/room57.py）。窓の形と位置は同じなので定数はそのまま。前：room-blender-v5-day-512.webp
export const ENV_URL = `${import.meta.env.BASE_URL}env/room-blender-v10-day-512.webp`;   // 試作72：v10（机の右にレザーの名刺ケースと名刺、絵の具を外した）。前：v9。試作70：v9（机の上の名刺）。前：v8。試作63：v8（前：v7）

export const ENV_GLSL = `
${ROOM_GRADE_GLSL}
uniform sampler2D uEnv;
uniform float uEnvOn;       // 0 = まだ届いていない（やわらかい明暗だけで代わりに）
uniform vec2 uView;         // 景色のわずかな回転（ポインタ・スクロールで。x 横に回す、y 上下）
const vec3 ENV_L = vec3(-.47, .55, .69);   // 光（窓）の向き。画面の x 右・y 上・z 見る人の方
const float ENV_TILT = .701;              // 前：.227。窓（今の画は地平の 0.06 rad 上）を光の高さまで持ち上げる角度
const float ENV_U0 = .490;                 // 前：.624。マップの中の窓の位置（横）
const float ENV_WE = .06;                  // 前：.53。窓の中心の高さ（地平から、rad）
const float ENV_WC = .06, ENV_WP = 0.;     // 前：.5, .16。窓の明るい所（空の見える所）の中心（高さ・方位、rad）。幅 0.75・高さ 0.45 rad ほど
// 部屋の中の向き q（z が上、窓の方位が 0）→ 部屋の明るさ（光の強さ。窓は 1 を大きく超える）。lod を上げるほどぼけた光
vec3 envQ(vec3 q, float lod){
  if(uEnvOn < .5){
    float up = clamp(q.z, -1., 1.);
    vec3 col = mix(vec3(.4, .39, .37), vec3(.95, .94, .92), smoothstep(-.6, .6, up));
    return col + vec3(2.)*pow(max(dot(normalize(q), vec3(1., 0., .5)), 0.), 24.);
  }
  float ph = atan(q.y, q.x) + uView.x;
  vec2 uv = vec2(fract(ph/6.2831853 + ENV_U0), acos(clamp(q.z, -1., 1.))/3.1415927);
  vec3 y = textureLod(uEnv, uv, lod).rgb;
  vec3 t = min(pow(y, vec3(2.2)), vec3(.995));
  // 試作57：About の部屋と同じ色の直し（白を中立に、木はそのまま。room-grade.js）。滴の縁が茶〜橙に濃く出ていた（みずさん 12/10）
  //   それでも縁（木の床が映る所）の橙が強かったので、滴の映り込みだけ彩度を 8 割に（ほんの少しだけ）
  vec3 L = roomGrade(t/(1.0001 - t));
  return mix(vec3(dot(L, vec3(.2126, .7152, .0722))), L, .8);
}
// r：画面の向き（x 右・y 上・z 見る人の方）→ 部屋の明るさ
vec3 envS(vec3 r, float lod){
  vec2 h = normalize(ENV_L.xy);
  float a = dot(r.xy, h), b = r.z;
  float pp = dot(r.xy, vec2(-h.y, h.x));    // 光の向きと直交する横の成分
  float c = cos(ENV_TILT), s = sin(ENV_TILT);
  return envQ(vec3(a*c + b*s, pp, -a*s + b*c), lod);
}
// 小さな丸い滴はレンズになって、部屋（窓のある壁）を逆さまに小さく結ぶ。u：滴の中の位置（画面の向き、y 下。長さ 1 で縁）
// 見ている向きは窓より少し下。逆さまなので窓は滴の下半分に、床は上半分に出る
vec3 envLens(vec2 u, float lod){
  float e = ENV_WE - .95 + uView.y;          // 見ている向きの高さ
  float th = length(u)*2.1;                 // 縁で 120°（魚眼。窓は滴の 1/4 ほどの大きさ）
  vec2 d = u/max(length(u), 1e-4);
  vec3 f = vec3(cos(e), 0., sin(e));        // 正面（窓の方位）
  vec3 up = vec3(-sin(e), 0., cos(e));
  vec3 rt = vec3(0., -1., 0.);
  // 逆さま：画面の右 → 部屋の左、画面の下 → 部屋の上
  vec3 q = cos(th)*f + sin(th)*(-d.x*rt + d.y*up);
  return envQ(q, lod);
}
// 大きい滴の平らな上の面は鏡（試作37）。真上からの反射は約 2% なので暗い部屋はほぼ映らず、桁違いに明るい窓だけが正立で映る。
// a：窓の中心から見た向きのずれ（rad。x 画面の右、y 画面の下）→ 部屋の明るさ（くっきり見せるため、ぼかしは少しだけ）
vec3 envWin(vec2 a){
  float e = ENV_WC + uView.y - a.y;   // 画面の上 → 部屋の上（正立）
  float ph = ENV_WP + a.x;
  vec3 q = vec3(cos(e)*cos(ph), -cos(e)*sin(ph), sin(e));
  return envQ(q, .4);
}
`;

let imgP = null;
// 画は 1 回だけ読む（いくつかの WebGL から使う）
export function envImage() {
  if (!imgP) {
    imgP = new Promise((res, rej) => {
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => res(img);
      img.onerror = rej;
      img.src = ENV_URL;
    });
  }
  return imgP;
}

// gl の unit 番にテクスチャを作り、届いたら載せる。戻り値の on が 1 になったら使える
export function makeEnv(gl) {
  const env = { tex: gl.createTexture(), on: 0 };
  gl.bindTexture(gl.TEXTURE_2D, env.tex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([230, 228, 224, 255]));
  envImage().then((img) => {
    gl.bindTexture(gl.TEXTURE_2D, env.tex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    env.on = 1;
  }).catch(() => {});
  return env;
}
