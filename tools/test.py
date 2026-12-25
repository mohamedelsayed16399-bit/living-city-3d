import sys, json
from playwright.sync_api import sync_playwright
# Simulation: seeded published save must load intact into the upgraded build,
# gameplay systems must run, no external requests (offline), no page errors.
url = sys.argv[1]
errs, external, out = [], [], {}
SEED = """() => {
  localStorage.setItem('livingCityV3', JSON.stringify({money:12345, day:7, hour:10.5,
    weather:'cloudy', constrFloors:0,
    plots:[['0,0,0','house'],['0,0,1','shop'],['1,1,0','park'],['2,2,0','mosque'],['3,3,0','office']]}));
  localStorage.setItem('livingCityCouncil', JSON.stringify({tax:17, police:2, fire:1, parks:3, happy:66}));
  localStorage.setItem('mayor_xp_v1', '432');
  localStorage.setItem('livingCityLowPower', '0');
}"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
        args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
        user_agent="Mozilla/5.0 (Linux; Android 14; SM-A165F) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("console", lambda m: errs.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    pg.on("request", lambda r: external.append(r.url) if not r.url.startswith("http://127.0.0.1") and not r.url.startswith("data:") else None)
    pg.goto(url, wait_until="commit", timeout=150000)
    pg.evaluate(SEED)
    pg.reload(wait_until="commit", timeout=150000)
    pg.wait_for_function("window.__city && window.__scene", timeout=150000)
    out['seeded'] = pg.evaluate("""() => { const c = window.__city;
      return {money: c.state.money, day: c.state.day, hour: c.state.hour, weather: c.state.weather,
        plots: [...c.state.plots.entries()].map(([k, r]) => [k, r.type]),
        councilTax: c.council.tax, mayorXp: c.mayor.xp,
        citizens: c.citizens.length, cars: c.cars.length}; }""")
    # start the game (dismiss help) -> triggers saveGame with the same key
    pg.evaluate("document.getElementById('startBtn').click()")
    out['afterStartSave'] = pg.evaluate("() => JSON.parse(localStorage.getItem('livingCityV3'))")
    # build on an empty plot through the game's own API, then save via start flow interval path
    out['build'] = pg.evaluate("""() => { const c = window.__city;
      const before = c.state.plots.size;
      c.placeBuilding('house', '0,1,0', false);
      return {before, after: c.state.plots.size, type: c.state.plots.get('0,1,0')?.type}; }""")
    # press-every-button: speed, weather, camera, perf, help open/close, tools select
    out['buttons'] = pg.evaluate("""() => { const r = {};
      for (const id of ['spd4','spd1','spd0','spd1']) document.getElementById(id).click();
      r.speed = window.__city.state.speed;
      document.getElementById('weatherBtn').click(); r.weather = window.__city.state.weather;
      document.getElementById('camBtn').click();
      r.cam = window.__city.camera.position.toArray().map(v => Math.round(v));
      document.querySelector('[data-tool="shop"]').click(); r.tool = window.__city.state.tool;
      document.querySelector('[data-tool="shop"]').click(); r.toolOff = window.__city.state.tool;
      document.getElementById('perfBtn').click();
      r.lowPower = localStorage.getItem('livingCityLowPower');
      document.getElementById('perfBtn').click();
      document.getElementById('helpBtn').click();
      r.helpShown = document.getElementById('helpOverlay').style.display;
      document.getElementById('startBtn').click();
      r.helpHidden = document.getElementById('helpOverlay').style.display;
      return r; }""")
    # orbit drag (touch) must rotate the camera
    cam0 = pg.evaluate("() => window.__city.camera.position.toArray()")
    pg.touchscreen.tap(195, 400)
    pg.evaluate("""() => { const el = window.__renderer.domElement;
      const opts = (x, y) => ({pointerId: 7, clientX: x, clientY: y, bubbles: true, pointerType: 'touch'});
      el.dispatchEvent(new PointerEvent('pointerdown', opts(120, 400)));
      for (let i = 1; i <= 8; i++) el.dispatchEvent(new PointerEvent('pointermove', opts(120 + i * 18, 400 - i * 4)));
      el.dispatchEvent(new PointerEvent('pointerup', opts(264, 368)));
      window.__city.controls.update(); }""")
    cam1 = pg.evaluate("() => window.__city.camera.position.toArray()")
    out['orbitMoved'] = sum(abs(a - b) for a, b in zip(cam0, cam1))
    # let the sim run, then sanity: finite citizens/cars, time advances, save persists
    pg.wait_for_timeout(6000)
    out['sim'] = pg.evaluate("""() => { const c = window.__city;
      const bad = c.citizens.filter(z => !isFinite(z.x) || !isFinite(z.z)).length
        + c.cars.filter(z => !isFinite(z.pos)).length;
      let instanced = 0; window.__scene.traverse(o => { if (o.isInstancedMesh) instanced++; });
      return {hour: c.state.hour, day: c.state.day, money: Math.floor(c.state.money),
        visCitizens: c.citizens.filter(z => z.visible).length, bad, instanced,
        keys: Object.keys(localStorage).sort()}; }""")
    # reload: the upgraded build's own save must come back
    pg.reload(wait_until="commit", timeout=150000)
    pg.wait_for_function("window.__city && window.__scene", timeout=150000)
    out['reloaded'] = pg.evaluate("""() => { const c = window.__city;
      return {day: c.state.day, plots: c.state.plots.size,
        builtKept: c.state.plots.get('0,1,0')?.type || null,
        seededKept: c.state.plots.get('2,2,0')?.type || null}; }""")
    b.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
print("EXTERNAL:", json.dumps(external))
print("ERRORS:", json.dumps(errs, ensure_ascii=False))
assert not external, external
assert not errs, errs
s = out['seeded']
assert s['day'] == 7 and abs(s['hour'] - 10.5) < 1.5 and s['money'] >= 12345, s
assert dict(s['plots'])['2,2,0'] == 'mosque' and s['councilTax'] == 17, s
seeded_plots = dict(out['afterStartSave']['plots'])
assert out['afterStartSave']['day'] == 7 and seeded_plots.get('2,2,0') == 'mosque' and seeded_plots.get('0,0,0') == 'house'
assert out['build']['after'] == out['build']['before'] + 1 and out['build']['type'] == 'house'
assert out['buttons']['tool'] == 'shop' and out['buttons']['lowPower'] == '1'
assert out['orbitMoved'] > 5, out['orbitMoved']
assert out['sim']['bad'] == 0 and out['sim']['visCitizens'] > 0
assert out['reloaded']['builtKept'] == 'house' and out['reloaded']['seededKept'] == 'mosque'
print("TEST PASS")
