const { chromium } = require('playwright');
(async () => {
  const [dir, times, outp, tr] = process.argv.slice(2);
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--allow-file-access-from-files','--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('console', m => { if (!/Driver/.test(m.text())) console.log('console:', m.text()); });
  p.on('pageerror', e => console.log('PAGEERROR', e.message));
  await p.route('https://cdn.jsdelivr.net/**', r => r.fulfill({ path: '/root/hf/test/gsap_stub.js', contentType: 'text/javascript' }));
  await p.goto('file://' + dir + '/index.html');
  await p.waitForLoadState('load');
  for (const t of JSON.parse(times)) {
    await p.evaluate(async t => { const v = document.querySelector('video'); if (v) { v.currentTime = Math.min(t, 12.39); await new Promise(r => { v.onseeked = r; setTimeout(r, 1500); }); }
      Object.values(window.__timelines)[0].seek(t); }, t);
    await p.screenshot({ path: `${outp}_${t}.png`, omitBackground: tr === '1' });
    console.log('shot', t);
  }
  await b.close();
})();
