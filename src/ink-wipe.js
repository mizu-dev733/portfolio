// ページ内移動の幕：押した所から藍がにじんで画面を覆い、覆っている間に移動して、乾くように薄れて現れる
// 1 枚のシェーダーだけ（水のシミュレーションはしない）。動いている間だけ描く。解像度は低め（にじみなのでぼけてよい）

const VERT = `#version 300 es
in vec2 aPos; void main(){ gl_Position = vec4(aPos,0.,1.); }`;

const FRAG = `#version 300 es
precision highp float;
uniform vec2 uRes;      // CSS px
uniform float uScale;   // canvas px / CSS px
uniform vec2 uO;        // 始まりの点（CSS px、上から）
uniform float uR;       // 覆いきる半径（CSS px）
uniform float uCover;   // 0 → 1 広がる
uniform float uDry;     // 0 → 1 乾いて薄れる
uniform float uSeed;
uniform vec3 uK;        // 藍の吸収
out vec4 o;
float hash(vec2 p){ p = fract(p*vec2(123.34,456.21)); p += dot(p,p+45.32); return fract(p.x*p.y); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),u.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x), u.y); }
float fbm(vec2 p){ float v=0., a=.5; for(int i=0;i<4;i++){ v+=a*noise(p); p*=2.03; a*=.5; } return v; }
void main(){
  vec2 p = vec2(gl_FragCoord.x, uRes.y*uScale - gl_FragCoord.y)/uScale;
  vec2 s = vec2(uSeed*17.3, uSeed*7.1);
  float d = length(p - uO)/uR;
  // 水際：紙の繊維に沿って指のように伸びる
  float n1 = fbm(p/170. + s);
  float n2 = fbm(p/38. + s*1.7);
  float edge = uCover*1.3 - d + ((n1 - .5)*.38 + (n2 - .5)*.07)*min(uCover*4., 1.);
  float inside = smoothstep(0., .01, edge);
  // 広がっている水際に顔料がたまる（輪じみ）
  float rim = exp(-max(edge, 0.)*26.)*inside*(1. - uDry);
  // 乾く：場所ごとにむらをもって水が引き、引いた所は消える。引き際にもうっすら輪が残る
  float q = fbm(p/260. + s*2.3)*.75 + (1. - d)*.2 + n2*.12;
  float wet = q - (uDry*1.35 - .2);
  float alive = smoothstep(0., .06, wet);
  float drim = exp(-max(wet, 0.)*22.)*alive*step(.001, uDry)*.6;
  // 濃さ：大きなむら＋紙の目の粒（谷に沈む）
  float body = .95 + .45*(fbm(p/320. + s*3.1) - .5);
  float gran = .86 + .28*noise(p/2.3);
  float dens = (body + rim*.9 + drim*.8)*gran*(1. - uDry*.55);
  vec3 col = exp(-uK*dens*1.25);
  float a = inside*alive;
  o = vec4(col*a, a);
}`;

function compile(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}

export class InkWipe {
  constructor({ mobile = false, ink = [0x2a, 0x45, 0x70] } = {}) {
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
      ['uRes', 'uScale', 'uO', 'uR', 'uCover', 'uDry', 'uSeed', 'uK'].forEach((n) => { this.u[n] = gl.getUniformLocation(p, n); });
      gl.useProgram(p);
      this.gl = gl;
    } catch (e) {
      // WebGL がないときは、藍の円が広がって、薄れて消えるだけ
      console.warn('[ink-wipe] css:', e.message);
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

  // 始まりの点を決めて、幕を出す
  start(x, y) {
    const W = innerWidth, H = innerHeight;
    this.o = [x, y];
    this.R = Math.max(Math.hypot(x, y), Math.hypot(W - x, y), Math.hypot(x, H - y), Math.hypot(W - x, H - y));
    this.seed = Math.random() * 10;
    this.canvas.style.visibility = 'visible';
    if (!this.gl) return;
    // PC は CSS px の 0.75、スマホは 0.5（にじみなので低くてよい）
    const sc = this.mobile ? 0.5 : 0.75;
    const w = Math.max(1, Math.round(W * sc)), h = Math.max(1, Math.round(H * sc));
    if (this.canvas.width !== w || this.canvas.height !== h) { this.canvas.width = w; this.canvas.height = h; }
    this.scale = sc;
  }

  render(cover, dry) {
    if (!this.gl) {
      const s = this.canvas.style;
      const r = cover * this.R * 1.05;
      s.clipPath = `circle(${r.toFixed(1)}px at ${this.o[0]}px ${this.o[1]}px)`;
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
    gl.uniform3fv(u.uK, this.k);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  hide() {
    this.canvas.style.visibility = 'hidden';
    if (this.gl) { this.gl.clearColor(0, 0, 0, 0); this.gl.clear(this.gl.COLOR_BUFFER_BIT); }
  }
}
