import sys, json
from playwright.sync_api import sync_playwright
url, prefix = sys.argv[1], sys.argv[2]
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
        args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--no-sandbox"])
    pg=b.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,
        user_agent="Mozilla/5.0 (Linux; Android 14; SM-A165F) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36")
    pg.on("console",lambda m: errs.append(f"{m.type}: {m.text}") if m.type=="error" else None)
    pg.on("pageerror",lambda e: errs.append(f"pageerror: {e}"))
    pg.on("requestfailed",lambda r: errs.append(f"reqfail: {r.url}"))
    pg.goto(url,wait_until="commit",timeout=60000)
    try:
        pg.wait_for_function("window.__city && window.__scene",timeout=120000)
        print("BOOTED")
    except Exception as e:
        print("BOOT TIMEOUT",e)
    pg.wait_for_timeout(3000)
    pg.screenshot(path=f"{prefix}-menu.png",timeout=90000)
    try:
        pg.wait_for_function("document.getElementById('loading').style.display==='none'",timeout=60000)
    except Exception as e: print("loading wait",e)
    pg.evaluate("document.getElementById('startBtn').click()")
    pg.wait_for_timeout(6000)
    pg.screenshot(path=f"{prefix}-game.png",timeout=90000)
    # closeup: move camera near a visible citizen / center
    try:
        info=pg.evaluate("""()=>{const c=window.__city; const vis=c.citizens.filter(z=>z.visible);
          const z=vis.find(v=>v.state==='walk')||vis[0]||{x:0,z:0}; c.state.hour=10.5;
          c.camera.position.set(z.x+4,10,z.z+5); c.controls.target.set(z.x,1.2,z.z); c.controls.update();
          return {citizens:c.citizens.length,vis:vis.length,cars:c.cars.length,money:c.state.money,day:c.state.day,hour:c.state.hour,plots:c.state.plots.size,pop:c.state.population};}""")
        print("INFO",json.dumps(info,ensure_ascii=False))
    except Exception as e: print("info err",e)
    pg.wait_for_timeout(7000)
    pg.screenshot(path=f"{prefix}-closeup.png",timeout=90000)
    b.close()
print("ERRORS",json.dumps(errs[:20],ensure_ascii=False))
