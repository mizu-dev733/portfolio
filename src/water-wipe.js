// 紙B（蝋引き紙）のページ内移動の幕：押した所から藍の水の膜が画面を覆い、覆っている間に移動して、
// 膜に穴が開いて（はじかれて）引いていく。残った水は網目の角に集まって玉になり、小さくなって消える。にじまない。
// 1 枚のシェーダーだけ。高さ（膜の厚み）を式で決め、近くの 2 点との差で法線を出して、縁の締まりと窓の映り込みを付ける。

const VERT = `#version 300 es
in vec2 aPos; void main(){ gl_Position = vec4(aPos,0.,1.); }`;

const FRAG = `#version 300 es
precision highp float;
uniform vec2 uRes;      // CSS px
uniform float uScale;   // canvas px / CSS px
uniform vec2 uO;        // 始まりの点（CSS px、上から）
uniform float uR;       // 覆いきる半径（CSS px）
uniform float uCover;   // 0 → 1 覆う
uniform float uDry;     // 0 → 1 はじかれて引く
uniform float uSeed;
uniform float uCell;    // 穴の網目の大きさ（px）
uniform vec3 uK;        // 藍の吸収
uniform vec3 uPaperC;
out vec4 o;
const vec3 L = vec3(-.47, .55, .69);
vec2 hash22(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
// 網目の中心までの距離（px）と、その中心の開く早さ
vec2 cell(vec2 p){
  vec2 g = p/uCell + uSeed;
  vec2 i = floor(g), f = fract(g);
  float d = 9., k = 0.;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){
    vec2 c = vec2(x, y);
    vec2 h = hash22(i + c);
    vec2 r = c + .15 + .7*h - f;
    float e = dot(r, r);
    if(e < d){ d = e; k = h.x; }
  }
  return vec2(sqrt(d)*uCell, k);
}
// 膜の厚み（0..~1.3）
float film(vec2 p){
  vec2 v = p - uO;
  float d = length(v);
  float a = atan(v.y, v.x);
  // 水の前線：にじみの指は出さず、表面張力でなめらかに丸い（ゆるく揺れるだけ）
  float rf = uCover*uR*1.08*(1. + .018*sin(5.*a + uSeed) + .012*sin(9.*a - uSeed*2.));
  float w = 12.;
  float x = rf - d;
  float h = smoothstep(0., w, x);
  h += .55*exp(-pow((x - w*.7)/(w*.8), 2.))*step(uCover, .999);   // 前線の盛り上がり
  if(uDry > 0.){
    // はじかれる：膜は網目ごとに真ん中へ寄って丸い玉になり（境目から紙が見えてくる）、玉は小さくなって消える。
    // 押した所に近い玉ほど早い
    vec2 c = cell(p);
    float k = clamp(uDry*1.15 - .1*(1. - d/uR) + .12*(c.y - .5), 0., 1.);
    float rb = uCell*1.35*pow(1. - k, 1.25)*(.85 + .3*c.y);
    float x2 = c.x/max(rb, 1e-3);
    float bead = x2 < 1. ? pow(1. - x2*x2*x2, 1./3.) : 0.;
    h = min(h, 1.)*bead*mix(1., clamp(rb/uCell, 0., 1.), smoothstep(.0, .5, uDry));
  }
  return h;
}
vec3 env(vec3 r){
  float up = clamp(r.z, -1., 1.);
  vec3 c = mix(vec3(.36, .36, .37), vec3(.7, .71, .72), smoothstep(-.9, .05, up));
  c = mix(c, vec3(.97, .975, .98), smoothstep(.1, .9, up));
  vec3 l = normalize(L);
  vec3 bx = normalize(cross(vec3(0., 0., 1.), l));
  vec3 by = cross(l, bx);
  float d = dot(r, l);
  vec2 w = vec2(dot(r, bx), dot(r, by))/max(d, .05);
  vec2 a = abs(w);
  float win = smoothstep(.36, .3, a.x)*smoothstep(.48, .4, a.y)*step(0., d);
  float bars = smoothstep(.012, .03, abs(w.x))*smoothstep(.012, .03, abs(w.y + .04));
  return c + win*mix(.6, 9., bars);
}
void main(){
  vec2 p = vec2(gl_FragCoord.x, uRes.y*uScale - gl_FragCoord.y)/uScale;
  float e = 1.5;
  float h = film(p);
  float hx = film(p + vec2(e, 0.)), hy = film(p + vec2(0., e));
  if(h < .002 && hx < .002 && hy < .002){ o = vec4(0.); return; }
  // 法線（y 上向き）。厚み 1 を網目の 0.3 倍の高さとして傾きを出す（玉になったとき、縁が立って光る）
  vec2 g = vec2(hx - h, -(hy - h))/e*uCell*.3;
  // 覆っている面には、押した所から広がるゆるい波（窓の光が流れる）
  float d = length(p - uO);
  g += vec2(p - uO)/max(d, 1.)*vec2(1., -1.)*sin(d*.045 - uCover*9. - uDry*6.)*.05*smoothstep(.1, .5, h);
  vec3 n = normalize(vec3(-g, 1.));
  float th = clamp(h, 0., 1.6);
  vec3 ab = exp(-uK*th*2.3);
  float edge = clamp(length(g)*.25, 0., 1.);
  vec3 under = uPaperC*ab*(1. - edge*.5);
  float cosT = max(n.z, 0.);
  float F = .02 + .98*pow(1. - cosT, 5.);
  vec3 c = under*(1. - F) + env(reflect(vec3(0., 0., -1.), n))*F;
  float a = smoothstep(.0, max(.025, fwidth(h)*1.6), h);   // 縁のぎざぎざを抑える（スマホは低い解像度で描くため）
  o = vec4(c*a, a);
}`;

function compile(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}

export class WaterWipe {
  constructor({ mobile = false, ink = [0x2a, 0x45, 0x70], paper = [0.966, 0.96, 0.937] } = {}) {
    this.mobile = mobile;
    this.k = ink.map((v) => -Math.log(Math.max(v / 255, 0.02)));
    const cv = document.createElement('canvas');
    cv.className = 'ink-wipe';
    cv.setAttribute('aria-hidden', 'true');
    document.body.appendChild(cv);
    this.canvas = cv;
    this.gl = null;
    try {
      const gl = cv.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false });
      if (!gl) throw new Error('webgl2 unavailable');
      const p = gl.createProgram();
      gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, VERT));
      gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, FRAG));
      gl.bindAttribLocation(p, 0, 'aPos');
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
      const vb = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, vb);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      this.u = {};
      ['uRes', 'uScale', 'uO', 'uR', 'uCover', 'uDry', 'uSeed', 'uCell', 'uK', 'uPaperC'].forEach((n) => { this.u[n] = gl.getUniformLocation(p, n); });
      gl.useProgram(p);
      gl.uniform3fv(this.u.uK, this.k);
      gl.uniform3fv(this.u.uPaperC, paper);
      this.gl = gl;
    } catch (e) {
      // WebGL がないときは、藍の円が広がって、薄れて消えるだけ
      console.warn('[water-wipe] css:', e.message);
      cv.remove();
      this.canvas = document.createElement('div');
      this.canvas.className = 'ink-wipe ink-wipe-css';
      this.canvas.setAttribute('aria-hidden', 'true');
      document.body.appendChild(this.canvas);
    }
    this.o = [0, 0];
    this.R = 1;
    this.seed = 0;
  }

  start(x, y) {
    const W = innerWidth, H = innerHeight;
    this.o = [x, y];
    this.R = Math.max(Math.hypot(x, y), Math.hypot(W - x, y), Math.hypot(x, H - y), Math.hypot(W - x, H - y));
    this.seed = Math.random() * 10;
    this.canvas.style.visibility = 'visible';
    if (!this.gl) return;
    // 膜の縁はくっきりしているので、にじみの幕より少し細かく（PC 0.75、スマホ 0.6）
    const sc = this.mobile ? 0.6 : 0.75;
    const w = Math.max(1, Math.round(W * sc)), h = Math.max(1, Math.round(H * sc));
    if (this.canvas.width !== w || this.canvas.height !== h) { this.canvas.width = w; this.canvas.height = h; }
    this.scale = sc;
  }

  render(cover, dry) {
    if (!this.gl) {
      const s = this.canvas.style;
      s.clipPath = `circle(${(cover * this.R * 1.05).toFixed(1)}px at ${this.o[0]}px ${this.o[1]}px)`;
      s.opacity = String(1 - dry);
      return;
    }
    const gl = this.gl, u = this.u;
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.uniform2f(u.uRes, innerWidth, innerHeight);
    gl.uniform1f(u.uScale, this.scale);
    gl.uniform2f(u.uO, this.o[0], this.o[1]);
    gl.uniform1f(u.uR, this.R);
    gl.uniform1f(u.uCover, cover);
    gl.uniform1f(u.uDry, dry);
    gl.uniform1f(u.uSeed, this.seed);
    gl.uniform1f(u.uCell, Math.max(innerWidth, innerHeight) * (this.mobile ? 0.2 : 0.13));
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  hide() {
    this.canvas.style.visibility = 'hidden';
    if (this.gl) { this.gl.clearColor(0, 0, 0, 0); this.gl.clear(this.gl.COLOR_BUFFER_BIT); }
  }
}
