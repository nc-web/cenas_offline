/* Grow uP Universe — layered real-time scene (WebGL2), driven only by time.
   Layers: fundo (space + Earth + text) | órbitas atrás | planeta (gira p/ a esquerda) + luz | órbitas à frente | logo | filtro de cinema.
   All motion is a pure function of t (seconds) so HyperFrames can seek any frame. */
(function () {
  const DEF = {
    rotacaoSegundos: 40,              // segundos por volta completa do planeta
    sentido: -1,                      // -1 = gira para a esquerda, +1 = direita
    periodoLoop: 40,                  // duração do loop (órbitas fecham o ciclo neste tempo)
    orbitas: [                        // [escala, achatamento, [[fase, voltas por loop], ...]]
      [0.66, 1.00, [[0.3, 5], [3.4, 5]]],
      [0.78, 1.00, [[1.2, 4], [4.3, 4]]],
      [0.90, 1.00, [[2.0, 3], [5.1, 3]]],
      [1.00, 1.02, [[0.7, 2], [3.9, 2]]],
    ],
    corNucleo: [255, 245, 235],       // núcleo dos riscos de luz (RGB)
    corBrilho: [255, 110, 40],        // brilho laranja dos riscos
    intensidadeOrbitas: 1.0,
    filtroCinema: 1.0,                // 0 = sem filtro, 1 = filtro completo
    vinheta: 0.5,
    transparente: false,              // true = só planeta + órbitas + logo + texto (marca de água)
    mostrarFundo: true,
    escala: 2,                        // 2 = desenha em 4K (nítido), 1 = 1080p (mais leve)
  };

  const VS = `#version 300 es
  in vec2 p; out vec2 uv;
  void main(){ uv = p*0.5+0.5; gl_Position = vec4(p,0.,1.); }`;

  // pass 1: composite (values in 0..255-ish, linear-ish like the original pipeline)
  const FS1 = `#version 300 es
  precision highp float;
  in vec2 uv; out vec4 o;
  uniform sampler2D tAlb, tTab, tFundo, tLuz, tLogo, tTexto, tOrbF, tOrbB;
  uniform float phi, pk, transp, albMax, halo_k;
  const float PI = 3.14159265;
  const vec2 PC = vec2(1868., 880.); const float PR = 680.; const float TILT = 0.20943951;
  float albAt(vec2 t){ vec4 a = texture(tAlb, t); return (a.b*255. + a.g*65280.)/65535.*albMax; } // RGBA: r=0, g=hi, b=lo (BGR png)
  vec3 lut(float l){ return texture(tTab, vec2((clamp(l,0.,255.)+0.5)/256., 0.25)).rgb*255.; }
  float prof(float R){ return texture(tTab, vec2((clamp(R*100.,0.,99.)/99.*255.+0.5)/256., 0.75)).r*255.; }
  float samp(vec3 n, float ph, out float z2){
    float c = cos(TILT), s = sin(TILT);
    float x1 = n.x*c + n.y*s, y1 = -n.x*s + n.y*c, z1 = n.z;
    float cp = cos(-ph), sp = sin(-ph);
    float x2 = x1*cp + z1*sp; z2 = -x1*sp + z1*cp;
    float x3 = x2*c - y1*s, y3 = x2*s + y1*c;
    vec2 m = vec2(((934. + x3*340.) - 584.)*4., ((440. + y3*340.) - 90.)*4.) / 2800.;
    m = abs(m); m = 1. - abs(1. - m);            // reflect border
    return albAt(m);
  }
  void main(){
    vec2 px = vec2(uv.x, 1.-uv.y) * vec2(3840., 2160.);          // 4K pixel coords, y down
    vec2 iuv = vec2(uv.x, 1.-uv.y);
    vec3 base = texture(tFundo, iuv).rgb*255.;
    vec2 nn = (px - PC)/PR; float rr = dot(nn,nn); float R = sqrt(rr);
    vec3 n = vec3(nn, sqrt(clamp(1.-rr,0.,1.)));
    float DM = clamp((0.995 - R)/0.012, 0., 1.);
    vec3 col = base; float A = 1.;
    vec3 P = vec3(0.);
    if (DM > 0.) {
      float z; float alb = samp(n, phi, z);
      float w = clamp((0.42 - z)/0.3, 0., 1.);
      if (w > 0.) { float z_; alb = mix(alb, samp(n, phi - 1.15, z_), w); }
      P = lut(alb*prof(R)) + (texture(tLuz, iuv).rgb*255. - 128.)*2.;
    }
    float occ = 1. - clamp((1.02 - R)/0.03, 0., 1.);
    vec3 orb = texture(tOrbF, iuv).rgb*255.*1.5 + texture(tOrbB, iuv).rgb*255.*1.5*occ;
    vec4 lg = texture(tLogo, iuv);
    if (transp < 0.5) {
      float m = DM*pk;
      col = mix(base, P, m) + orb;
      col = mix(col, lg.rgb*255., lg.a);
      o = vec4(col/255., 1.);
    } else {
      // premultiplied: planet disk + light + text + logo
      vec3 C = P*DM; A = DM;
      float halo = exp(-max(R - 0.99, 0.)/0.045) * step(0.97, R) * halo_k;
      orb += halo * vec3(255.,110.,40.) * 0.85;
      float aL = clamp(max(max(orb.r,orb.g),orb.b)/255., 0., 1.);
      C = orb + C*(1.-aL); A = aL + A*(1.-aL);
      vec4 tx = texture(tTexto, iuv);
      C = tx.rgb*255.*tx.a + C*(1.-tx.a); A = tx.a + A*(1.-tx.a);
      C = lg.rgb*255.*lg.a + C*(1.-lg.a); A = lg.a + A*(1.-lg.a);
      o = vec4(C/255., A);                     // premultiplied, may exceed 1 (float target)
    }
  }`;

  // pass 2: cinema grade (same maths as the V9 offline grade, no grain) + halation from a blurred mip
  const FS2 = `#version 300 es
  precision highp float;
  in vec2 uv; out vec4 o;
  uniform sampler2D tSrc; uniform float amt, vign, transp, glint, glintPos, lod;
  uniform sampler2D tLogo;
  void main(){
    vec4 s = texture(tSrc, uv);
    float A = transp > 0.5 ? s.a : 1.;
    vec3 x0 = transp > 0.5 ? s.rgb/max(A,1e-4) : s.rgb;     // straight colour 0..>1 (x/255)
    // logo glint
    vec2 px = vec2(uv.x, 1.-uv.y)*vec2(3840.,2160.);
    float la = texture(tLogo, vec2(uv.x,1.-uv.y)).a;
    float band = exp(-pow(((px.x + 0.45*px.y) - glintPos)/70., 2.)) * la;
    x0 += band * vec3(255.,225.,210.)/255. * 0.5 * glint;
    vec3 x = max(x0, 0.) * 0.95;
    float lum = dot(x, vec3(0.299,0.587,0.114));
    x = lum + (x - lum)*0.80;
    vec3 xc = clamp(x,0.,1.); x = x*0.72 + xc*xc*(3.-2.*xc)*0.28;
    x = max((x - 0.018)/0.982, 0.);
    float l1 = clamp(lum,0.,1.); float sh = pow(1.-l1,3.), hi = l1*l1;
    x.b += 0.030*sh; x.g += 0.010*sh; x.r += 0.018*hi; x.b -= 0.012*hi;
    x = mix(x, 0.80 + 0.20*tanh((x-0.80)/0.20), step(0.80, x));
    // halation: blurred bright areas
    vec3 bl = vec3(0.); float tw = 0.;
    for (int i=-2;i<=2;i++) for (int j=-2;j<=2;j++){ vec2 d = vec2(float(i),float(j))*vec2(24./1920.,24./1080.);
      float wgt = exp(-float(i*i+j*j)/4.); bl += textureLod(tSrc, uv+d, lod).rgb*wgt; tw += wgt; }
    bl /= tw; if (transp > 0.5) bl = bl;
    float lb = dot(max(bl,0.)*0.95, vec3(0.299,0.587,0.114));
    x += clamp((lb-0.72)/0.28, 0., 4.) * vec3(0.11,0.05,0.02);
    vec2 v = (uv-0.5)*2.; float vr = clamp(length(v)/sqrt(2.),0.,1.);
    x *= mix(1., 1. - vign*pow(vr,2.4), transp > 0.5 ? 0. : 1.);
    vec3 g = mix(clamp(x0,0.,1.), clamp(x,0.,1.), amt);
    o = vec4(g*A, A);
  }`;

  function img(src) { return new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = src; }); }

  function createSync(canvas, ims, opts) {
    const C = Object.assign({}, DEF, opts || {});
    const S = C.escala || 2;                      // internal resolution: 2 = 3840x2160 (4K), 1 = 1920x1080
    const W = 1920 * S, H = 1080 * S;
    canvas.width = W; canvas.height = H;
    const gl = canvas.getContext('webgl2', { premultipliedAlpha: true, alpha: true, preserveDrawingBuffer: true, antialias: false });
    const flt = gl.getExtension('EXT_color_buffer_float');
    function tex(source, linear, mip) {
      const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, source);
      const f = linear ? gl.LINEAR : gl.NEAREST;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : f);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      if (mip) gl.generateMipmap(gl.TEXTURE_2D);
      return t;
    }
    // albedo stores 16-bit in two channels: must sample with NEAREST-free bilinear on combined value -> do linear on each channel is wrong at carries,
    // so decode needs nearest + manual bilinear. Simpler: linear filtering on hi/lo is acceptable only if lo doesn't wrap; we instead upload hi+lo as float.
    const T = {};
    {
      const cv = document.createElement('canvas'); const im = ims[0]; cv.width = im.naturalWidth || im.width; cv.height = im.naturalHeight || im.height;
      const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(im, 0, 0);
      const d = cx.getImageData(0, 0, cv.width, cv.height).data; const n = cv.width * cv.height;
      const f = new Float32Array(n);
      for (let i = 0; i < n; i++) f[i] = (d[i * 4 + 2] + d[i * 4 + 1] * 256) / 65535;   // png BGR -> canvas RGB: r=G? see note
      const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, cv.width, cv.height, 0, gl.RED, gl.FLOAT, f);
      const lin = gl.getExtension('OES_texture_float_linear') ? gl.LINEAR : gl.NEAREST;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, lin); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, lin);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      T.alb = t;
    }
    T.tab = tex(ims[1], true); T.fundo = tex(ims[2], true); T.luz = tex(ims[3], true); T.logo = tex(ims[4], true); T.texto = tex(ims[5], true);

    function prog(fs) {
      const p = gl.createProgram();
      for (const [ty, src] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, fs]]) {
        const s = gl.createShader(ty); gl.shaderSource(s, src); gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
        gl.attachShader(p, s);
      }
      gl.bindAttribLocation(p, 0, 'p'); gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
      return p;
    }
    // the albedo is a float texture now: patch shader decode
    const P1 = prog(FS1.replace('vec4 a = texture(tAlb, t); return (a.b*255. + a.g*65280.)/65535.*albMax;', 'return texture(tAlb, t).r*albMax;'));
    const P2 = prog(FS2);
    const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

    // offscreen float target with mipmaps for halation
    const rt = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, rt);
    const levels = 7;
    gl.texStorage2D(gl.TEXTURE_2D, levels, flt ? gl.RGBA16F : gl.RGBA8, W, H);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, rt, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);

    // orbit light streaks drawn with Canvas2D (front / back halves)
    const mk = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; };
    const cF = mk(), cB = mk(), gF = mk(), gB = mk();
    const xF = cF.getContext('2d'), xB = cB.getContext('2d'), yF = gF.getContext('2d'), yB = gB.getContext('2d');
    const otF = gl.createTexture(), otB = gl.createTexture();
    for (const t of [otF, otB]) { gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
    const RC = [925 * S, 425 * S], RA = 870 * S, RB = 215 * S, RT = -3.5 * Math.PI / 180;
    function ell(s, b, th) { const u = Math.cos(th) * RA * s, v = Math.sin(th) * RB * s * b;
      return [RC[0] + u * Math.cos(RT) - v * Math.sin(RT), RC[1] + u * Math.sin(RT) + v * Math.cos(RT)]; }
    function drawOrbits(t, amp) {
      for (const [x, c] of [[xF, cF], [xB, cB], [yF, gF], [yB, gB]]) { x.globalCompositeOperation = 'source-over'; x.fillStyle = '#000'; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'lighter'; x.lineCap = 'round'; }
      if (amp > 0) for (const [s, b, cs] of C.orbitas) for (const [ph, k] of cs) {
        const head = ph + 2 * Math.PI * k * t / C.periodoLoop, L = 0.9 + 0.25 * s, N = 140;
        let prev = ell(s, b, head);
        for (let i = 1; i < N; i++) {
          const th = head - L * i / (N - 1), p = ell(s, b, th), back = Math.sin(th) < 0;
          const a = Math.pow(1 - (i - 1) / (N - 1), 1.6) * amp;
          const core = back ? xB : xF, glow = back ? yB : yF;
          core.strokeStyle = `rgba(255,255,255,${Math.min(1, a)})`; core.lineWidth = (i < 25 ? 2 : 1) * S;
          core.beginPath(); core.moveTo(prev[0], prev[1]); core.lineTo(p[0], p[1]); core.stroke();
          glow.strokeStyle = `rgba(255,255,255,${Math.min(1, a)})`; glow.lineWidth = 9 * S;
          glow.beginPath(); glow.moveTo(prev[0], prev[1]); glow.lineTo(p[0], p[1]); glow.stroke();
          prev = p;
        }
      }
      // tint + blur: core (white-ish) + glow (orange) blurred twice
      for (const [x, g] of [[xF, gF], [xB, gB]]) {
        const cc = C.corNucleo, cg = C.corBrilho;
        x.globalCompositeOperation = 'multiply'; x.fillStyle = `rgb(${cc[0]},${cc[1]},${cc[2]})`; x.fillRect(0, 0, W, H);
        x.globalCompositeOperation = 'lighter';
        // glow tinted copies
        const tmp = tint(g, cg);
        x.filter = `blur(${7 * S}px)`; x.globalAlpha = Math.min(1, 1.4 * 1.2 / 1.5); x.drawImage(tmp, 0, 0);
        x.filter = `blur(${22 * S}px)`; x.globalAlpha = Math.min(1, 0.8 * 1.2 / 1.5 * 1.6); x.drawImage(tmp, 0, 0);
        x.filter = 'none'; x.globalAlpha = 1;
      }
    }
    const tc = mk(), tx = tc.getContext('2d');
    function tint(src, c) { tx.globalCompositeOperation = 'source-over'; tx.drawImage(src, 0, 0);
      tx.globalCompositeOperation = 'multiply'; tx.fillStyle = `rgb(${c[0]},${c[1]},${c[2]})`; tx.fillRect(0, 0, W, H);
      tx.globalCompositeOperation = 'source-over'; return tc; }
    function up(t, c) { gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c); }

    function U(p, n) { return gl.getUniformLocation(p, n); }
    function bindT(p, name, unit, t) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(U(p, name), unit); }
    const ALBMAX = C.albMax || 6.429655;

    /* render(state): state = {t, phi, pk, ck, glint, glintPos} */
    function render(st) {
      drawOrbits(st.tOrb, st.ck * C.intensidadeOrbitas);
      up(otF, cF); up(otB, cB);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, W, H);
      gl.useProgram(P1);
      bindT(P1, 'tAlb', 0, T.alb); bindT(P1, 'tTab', 1, T.tab); bindT(P1, 'tFundo', 2, T.fundo); bindT(P1, 'tLuz', 3, T.luz);
      bindT(P1, 'tLogo', 4, T.logo); bindT(P1, 'tTexto', 5, T.texto); bindT(P1, 'tOrbF', 6, otF); bindT(P1, 'tOrbB', 7, otB);
      gl.uniform1f(U(P1, 'phi'), C.sentido * st.phi); gl.uniform1f(U(P1, 'pk'), st.pk);
      gl.uniform1f(U(P1, 'transp'), C.transparente ? 1 : 0); gl.uniform1f(U(P1, 'halo_k'), C.halo == null ? 1 : C.halo); gl.uniform1f(U(P1, 'albMax'), ALBMAX);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.bindTexture(gl.TEXTURE_2D, rt); gl.generateMipmap(gl.TEXTURE_2D);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(P2);
      bindT(P2, 'tSrc', 0, rt); bindT(P2, 'tLogo', 1, T.logo);
      gl.uniform1f(U(P2, 'amt'), C.filtroCinema); gl.uniform1f(U(P2, 'lod'), 3.5 + S); gl.uniform1f(U(P2, 'vign'), C.vinheta);
      gl.uniform1f(U(P2, 'transp'), C.transparente ? 1 : 0);
      gl.uniform1f(U(P2, 'glint'), st.glint || 0); gl.uniform1f(U(P2, 'glintPos'), st.glintPos || 0);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.finish();
    }
    return { render, config: C };
  }
  const NAMES = ['planet_albedo.png', 'planet_tables.png', 'fundo.jpg', 'luz_planeta.png', 'logo.png', 'texto.png'];
  async function create(canvas, opts) {
    const base = (opts && opts.assets) || 'assets/';
    const ims = await Promise.all(NAMES.map(n => img(base + n)));
    return createSync(canvas, ims, opts);
  }
  window.GrowUpUniverse = { create, createSync, NAMES, DEF };
})();
