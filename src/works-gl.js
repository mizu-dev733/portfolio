// 作品の切り替え：2 枚の画像を WebGL のテクスチャにして、シェーダーで入れ替える（自前 WebGL2）
// 次の作品は、紙に落ちた水が広がるように 1 点から染み出す。広がる「水際」では
// 画が水に引っぱられて縦に流れ、色が少しずれ、際に藍が細くたまる。
// スクロールが速いと、止まっている画もゆらぐ（速度で変形）。
import { dprCap } from './gpu.js';

const VERT = `#version 300 es
in vec2 aPos; out vec2 vUv;
void main(){ vUv = aPos*0.5+0.5; gl_Position = vec4(aPos,0.,1.); }`;

const FRAG = `#version 300 es
precision highp float;
uniform sampler2D uA, uB;     // 今の作品／次の作品
uniform vec4 uFitA, uFitB;    // cover の縮尺 xy と object-position xy
uniform vec2 uRes;            // canvas の CSS px
uniform vec2 uOrigin;         // 広がり始める所（0..1、上から）
uniform float uP;             // 進み 0..1
uniform float uVel;           // スクロール速度（-1..1）
uniform float uT;
uniform float uSeed;
uniform int uOct;
uniform float uWax;            // 1 = 紙B（蝋引き紙）：水際はにじまず、なめらかな水の縁
in vec2 vUv; out vec4 o;

float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7)) + uSeed)*43758.5453); }
float n(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f*f*(3. - 2.*f);
  return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p){
  float s = 0., a = .5;
  for(int i=0;i<5;i++){ if(i >= uOct) break; s += a*n(p); p = p*2.03 + 7.1; a *= .5; }
  return s;
}
vec2 cover(vec2 uv, vec4 fit){ return (uv - fit.zw)*fit.xy + fit.zw; }
vec3 tex3(sampler2D t, vec2 uv, vec4 fit, vec2 sh){
  // 色ずれ：R と B を逆向きに
  vec2 a = cover(uv, fit);
  return vec3(texture(t, a + sh).r, texture(t, a).g, texture(t, a - sh).b);
}

void main(){
  vec2 uv = vec2(vUv.x, 1. - vUv.y);            // 上から
  float asp = uRes.x/uRes.y;
  vec2 q = vec2(uv.x*asp, uv.y);

  // 水の広がり：原点からの距離を、ゆがんだ紙の目（fbm）で崩す
  float nz = fbm(q*2.6 + vec2(0., uT*.05));
  float d = length((uv - uOrigin)*vec2(asp, 1.)) + (nz - .5)*mix(.62, .16, uWax);
  float maxD = length(vec2(asp, 1.)) + .35;
  float e = uP*uP*(3. - 2.*uP);
  float th = mix(-.35, maxD, e);
  float edge = d - th;                            // < 0 が次の作品
  float m = smoothstep(.015, -.015, edge);
  float band = exp(-abs(edge)*7.)*step(.001, uP)*step(uP, .999);  // 水際

  // 縦に流れる筋：横は細かく、縦は長い
  float streak = n(vec2(uv.x*46., uv.y*1.6 + uSeed)) - .5;
  float streak2 = n(vec2(uv.x*9., uv.y*.7 - uSeed)) - .5;
  float pull = band*(streak*.24 + streak2*.16);
  // スクロール速度：横にゆらぐ波
  float wave = sin(uv.y*9. + uT*2.2)*uVel*.008 + streak*abs(uVel)*.008;

  vec2 chroma = vec2(0., band*.012 + abs(uVel)*.004);

  // 今の作品：水に押され奥へ少し沈む（拡大して暗く）、水際の手前で下へ流れる
  vec2 ua = (uv - .5)/(1. + .07*e) + .5;
  ua += vec2(wave, pull*(1. - m));
  vec3 a = tex3(uA, ua, uFitA, chroma)*(1. - .35*e);

  // 次の作品：大きめから等倍へ。水際の内側で上へ引かれる
  vec2 ub = (uv - uOrigin)/(1.28 - .28*e) + uOrigin;
  ub += vec2(wave, -pull*.8*m);
  vec3 b = tex3(uB, ub, uFitB, chroma*1.4);

  vec3 col = mix(a, b, m);
  float act = step(.001, uP)*step(uP, .999);
  if(uWax > .5){
    // 紙B：水の縁（メニスカス）。内側に細い光、すぐ外に屈折の暗い線。藍はたまらず、外ににじまない
    float hl = exp(-abs(edge + .007)*150.)*act;
    float dk = exp(-abs(edge - .009)*110.)*act;
    col = col*(1. - dk*.38) + hl*.42;
  } else {
    // 水際に藍がたまる（細く、乾いた輪のように）
    vec3 indigo = vec3(.11, .17, .30);
    float rim = exp(-abs(edge + .012)*60.)*act;
    col = mix(col, col*indigo*2.2, rim*.55);
    // 水際の外側に淡いにじみ
    col *= 1. - smoothstep(.0, .12, edge)*smoothstep(.2, .0, edge)*.12*act;
  }
  o = vec4(col, 1.);
}`;

function sh(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}

export class WorksGL {
  constructor(canvas, imgs, { mobile = false } = {}) {
    this.c = canvas;
    this.mobile = mobile;
    this.imgs = imgs;
    const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' });
    if (!gl) throw new Error('no webgl2');
    this.gl = gl;
    const p = gl.createProgram();
    gl.attachShader(p, sh(gl, gl.VERTEX_SHADER, VERT));
    gl.attachShader(p, sh(gl, gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    this.p = p;
    gl.useProgram(p);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(p, 'aPos');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    this.u = {};
    ['uA', 'uB', 'uFitA', 'uFitB', 'uRes', 'uOrigin', 'uP', 'uVel', 'uT', 'uSeed', 'uOct', 'uWax'].forEach((k) => { this.u[k] = gl.getUniformLocation(p, k); });
    gl.uniform1i(this.u.uA, 0);
    gl.uniform1i(this.u.uB, 1);
    gl.uniform1i(this.u.uOct, mobile ? 3 : 5);
    // 画像 → テクスチャ（読み込み済みでなければ待つ）
    this.tex = imgs.map((img) => {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([240, 240, 238, 255]));
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.MIRRORED_REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.MIRRORED_REPEAT);
      const up = () => {
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
        this.dirty = true;
      };
      if (img.complete && img.naturalWidth) up();
      else img.addEventListener('load', up, { once: true });
      return t;
    });
    this.dirty = true;
    this.wax = 0;
    this.resize();
  }

  // 紙B（蝋引き紙）では水際をにじませない
  setWax(on) {
    this.wax = on ? 1 : 0;
    this.dirty = true;
  }

  resize() {
    const r = this.c.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, dprCap(this.mobile ? 1.5 : 2));
    this.w = r.width; this.h = r.height;
    this.c.width = Math.max(1, Math.round(r.width * dpr));
    this.c.height = Math.max(1, Math.round(r.height * dpr));
    this.gl.viewport(0, 0, this.c.width, this.c.height);
    this.dirty = true;
  }

  // object-fit: cover と object-position を、テクスチャの uv に置き換える
  fit(k) {
    const img = this.imgs[k];
    const iw = img.naturalWidth || 16, ih = img.naturalHeight || 9;
    const ca = this.w / this.h, ia = iw / ih;
    const sx = ca < ia ? ca / ia : 1, sy = ca < ia ? 1 : ia / ca;
    const pos = (getComputedStyle(img).objectPosition || '50% 50%').split(' ').map((v) => parseFloat(v) / 100);
    const px = isNaN(pos[0]) ? 0.5 : pos[0], py = isNaN(pos[1]) ? 0.5 : pos[1];
    return [sx, sy, px, py];
  }

  // i：今の作品、p：次の作品への進み、vel：スクロール速度、origin：広がり始める所
  render(i, p, vel, origin, t) {
    const n = this.imgs.length;
    const j = Math.min(i + 1, n - 1);
    const moving = Math.abs(vel) > 0.002;
    if (!this.dirty && !moving && i === this.li && Math.abs(p - this.lp) < 1e-4 && (p <= 0 || p >= 1)) return;
    this.dirty = false; this.li = i; this.lp = p;
    const gl = this.gl, u = this.u;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex[i]);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.tex[j]);
    gl.uniform4fv(u.uFitA, this.fit(i));
    gl.uniform4fv(u.uFitB, this.fit(j));
    gl.uniform2f(u.uRes, this.w, this.h);
    gl.uniform2f(u.uOrigin, origin[0], origin[1]);
    gl.uniform1f(u.uP, p);
    gl.uniform1f(u.uVel, vel);
    gl.uniform1f(u.uT, t);
    gl.uniform1f(u.uSeed, i * 3.17 + 1.3);
    gl.uniform1f(u.uWax, this.wax);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
}
