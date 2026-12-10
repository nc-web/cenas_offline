import json, os, shutil
ROOT='/root/hf/out/GrowUp_Universe_HyperFrames'
VARS=[
 {"id":"rotacaoSegundos","type":"number","label":"Segundos por volta do planeta","default":None},
 {"id":"sentido","type":"number","label":"Sentido (-1 esquerda, 1 direita)","default":-1},
 {"id":"intensidadeOrbitas","type":"number","label":"Intensidade dos riscos de luz","default":1},
 {"id":"filtroCinema","type":"number","label":"Filtro de cinema (0 a 1)","default":1},
 {"id":"vinheta","type":"number","label":"Vinheta (0 a 1)","default":0.5},
 {"id":"corBrilho","type":"color","label":"Cor do brilho dos riscos","default":"#ff6e28"},
]
ORB_WM=[[0.66,1.00,[[0.3,3],[3.4,3]]],[0.78,1.00,[[1.2,2],[4.3,2]]],[0.90,1.00,[[2.0,2],[5.1,2]]],[1.00,1.02,[[0.7,1],[3.9,1]]]]
def page(cid, title, dur, period, transp, intro=False, orbitas=None):
    vars_=[dict(v) for v in VARS]; vars_[0]['default']=period
    if transp: vars_=[v for v in vars_ if v['id']!='vinheta']
    imgs='\n'.join(f'      <img class="hf-asset" data-asset="{n}" src="assets/{n}" alt="" />' for n in ['planet_albedo.png','planet_tables.png','fundo.jpg','luz_planeta.png','logo.png','texto.png'])
    media=''
    if intro:
        media='''      <video id="formacao" class="clip" src="assets/intro_v9_formacao.mp4" muted playsinline
        data-start="0" data-duration="12.4" data-track-index="0"></video>
      <audio id="musica" src="assets/musica_intro.wav" data-start="0" data-duration="16" data-volume="1" data-track-index="2"></audio>
'''
    cs = '12' if intro else '0'; cd = f'{dur-12:g}' if intro else f'{dur:g}'
    bg = 'transparent' if transp else '#000'
    opts = {"transparente": transp, "periodoLoop": period}
    if orbitas: opts["orbitas"]=orbitas
    if transp: opts["halo"]=1
    js_state = '''      // Intro: o planeta começa a girar aos 11 s (aceleração suave), as órbitas aparecem entre 11,4 e 12,4 s
      const sst = (a, b, x) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };
      function estado(t) {
        const d = Math.max(0, t - 11), w = 2 * Math.PI / V.rotacaoSegundos;
        const q = (t - 13.6) / 1.0, gl = (t > 13.6 && t < 14.6) ? Math.sin(Math.PI * q) : 0;
        return { phi: w * (d - 0.35 * (1 - Math.exp(-d / 0.35))), tOrb: t - 11, pk: sst(11.0, 11.3, t), ck: sst(11.4, 12.4, t),
                 glint: gl, glintPos: 900 + q * 3400 };
      }''' if intro else f'''      // Loop perfeito: o planeta dá uma volta a cada "rotacaoSegundos" e as órbitas fecham o ciclo em {period:g} s
      function estado(t) {{
        return {{ phi: 2 * Math.PI * t / V.rotacaoSegundos, tOrb: t, pk: 1, ck: 1 }};
      }}'''
    fade = '\n      tl.fromTo("#cena", { opacity: 0 }, { opacity: 1, duration: 0.2, ease: "none" }, 12.0);' if intro else ''
    return f'''<!doctype html>
<html lang="pt" data-resolution="landscape" data-composition-variables='{json.dumps(vars_, ensure_ascii=False)}'>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>{title}</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <script src="universe.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: {bg}; }}
      #root {{ position: relative; width: 1920px; height: 1080px; }}
      .clip {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }}
      #formacao {{ object-fit: cover; z-index: 1; }}
      #cena {{ z-index: 2; display: block; }}
      .hf-asset {{ position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }}
    </style>
  </head>
  <body>
    <!--
      {title}
      Camadas (todas geradas em tempo real a partir do tempo t, por isso qualquer frame pode ser renderizado):
        fundo (espaço, nebulosa, Terra, texto) -> riscos de luz atrás -> planeta a girar -> riscos à frente -> logo -> filtro de cinema
      Edite os valores em "data-composition-variables" (no topo) ou no painel de variáveis do Studio.
    -->
    <div id="root" data-composition-id="{cid}" data-start="0" data-duration="{dur:g}" data-width="1920" data-height="1080">
{media}      <canvas id="cena" class="clip" data-start="{cs}" data-duration="{cd}" data-track-index="1"></canvas>
{imgs}
    </div>
    <script>
      const V = Object.assign({json.dumps({v['id']:v['default'] for v in vars_}, ensure_ascii=False)},
        (window.__hyperframes && window.__hyperframes.getVariables) ? window.__hyperframes.getVariables() : {{}});
      const hex = (h) => [1, 3, 5].map((i) => parseInt(String(h).slice(i, i + 2), 16));
      const OPC = Object.assign({json.dumps(opts)}, {{
        sentido: Number(V.sentido) < 0 ? -1 : 1,
        intensidadeOrbitas: Number(V.intensidadeOrbitas),
        filtroCinema: Number(V.filtroCinema),
        vinheta: V.vinheta == null ? 0 : Number(V.vinheta),
        corBrilho: hex(V.corBrilho || "#ff6e28"),
      }});
{js_state}
      let U = null;
      const relogio = {{ t: 0 }};
      function iniciar() {{
        if (U) return true;
        const ims = GrowUpUniverse.NAMES.map((n) => document.querySelector('img.hf-asset[data-asset="' + n + '"]'));
        if (ims.some((i) => !i || !i.complete || !i.naturalWidth)) {{
          if (!window.__guAviso) {{ window.__guAviso = 1; console.warn("[GrowUp] a aguardar imagens: " + ims.map((i, k) => GrowUpUniverse.NAMES[k] + "=" + (i ? (i.complete + "/" + i.naturalWidth) : "falta")).join(", ")); }}
          return false;
        }}
        U = GrowUpUniverse.createSync(document.getElementById("cena"), ims, OPC);
        return true;
      }}
      function desenhar() {{ if (iniciar()) U.render(estado(relogio.t)); }}
      const tl = gsap.timeline({{ paused: true }});
      tl.to(relogio, {{ t: {dur:g}, duration: {dur:g}, ease: "none", onUpdate: desenhar }}, 0);{fade}
      window.__timelines = window.__timelines || {{}};
      window.__timelines["{cid}"] = tl;
      window.addEventListener("load", () => {{ if (!U) desenhar(); }});
      document.querySelectorAll("img.hf-asset").forEach((i) => i.addEventListener("load", () => {{ if (!U) desenhar(); }}));
      window.addEventListener("hf-seek", (e) => {{ if (e && e.detail && typeof e.detail.time === "number") {{ relogio.t = e.detail.time; desenhar(); }} }});
      tl.seek(0);
    </script>
  </body>
</html>
'''
for folder, cid, title, dur, period, transp, intro, orb in [
    ('intro_v9', 'intro', 'Grow uP Universe — Intro V9', 16, 40, False, True, None),
    ('fundo_stream', 'fundo-stream', 'Grow uP Universe — Fundo de stream (loop 40 s)', 40, 40, False, False, None),
    ('marca_agua', 'marca-agua', 'Grow uP Universe — Marca de água transparente (loop 20 s)', 20, 20, True, False, ORB_WM)]:
    d=f'{ROOT}/{folder}'; os.makedirs(d+'/assets', exist_ok=True)
    open(d+'/index.html','w').write(page(cid,title,dur,period,transp,intro,orb))
    shutil.copy('/root/hf/universe.js', d+'/universe.js')
    for n in os.listdir('/root/hf/assets'): shutil.copy('/root/hf/assets/'+n, d+'/assets/'+n)
    json.dump({"$schema":"https://hyperframes.heygen.com/schema/hyperframes.json","registry":"https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry","paths":{"blocks":"compositions","components":"compositions/components","assets":"assets"},"media":{"autoProxy":True}}, open(d+'/hyperframes.json','w'), indent=2)
    json.dump({"id":f"growup-universe-{folder.replace('_','-')}","name":title}, open(d+'/meta.json','w'), indent=2, ensure_ascii=False)
    fmt = '--format mov' if transp else ''
    json.dump({"name":f"growup-universe-{folder.replace('_','-')}","private":True,"type":"module","scripts":{"dev":"npx --yes hyperframes@0.9.104 preview","check":"npx --yes hyperframes@0.9.104 check","render":f"npx --yes hyperframes@0.9.104 render {fmt}".strip(),"render:4k":f"npx --yes hyperframes@0.9.104 render --resolution landscape-4k {fmt}".strip()}}, open(d+'/package.json','w'), indent=2)
print('ok')
