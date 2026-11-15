# Frame-rate probe for the 3D web app. Serve web/dist on :8710, then: python scripts/audit_fps.py
# Needs: pip install playwright && playwright install chromium (or set CHROME_PATH). Numbers depend on the GPU.
import os
import asyncio, json
from playwright.async_api import async_playwright
FPS="""new Promise(r=>{const ts=[];let last=performance.now();const t0=last;function f(t){ts.push(t-last);last=t;if(t-t0<6000)requestAnimationFrame(f);else{ts.sort((a,b)=>a-b);const mean=ts.reduce((a,b)=>a+b,0)/ts.length;r({fps:+(1000/mean).toFixed(1),p95ms:+ts[Math.floor(ts.length*.95)].toFixed(1),frames:ts.length})}}requestAnimationFrame(f)})"""
async def main():
    res={}
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None,args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
        for vw,vh,tag in [(1440,900,'desktop'),(390,844,'mobile')]:
            pg=await b.new_page(viewport={"width":vw,"height":vh}); await pg.goto(os.environ.get("APP_URL","http://localhost:8710/"),wait_until="networkidle")
            await pg.mouse.move(5,5); await pg.mouse.down(); await pg.mouse.up()  # interaction starts hero
            await pg.wait_for_timeout(5000)
            res[f'{tag} hero']=await pg.evaluate(FPS)
            for sec in ['galaxy','orbit','terrain']:
                await pg.evaluate(f"document.getElementById('{sec}').scrollIntoView()"); await pg.wait_for_selector(f'#{sec} .stage3d', timeout=20000)
                await pg.evaluate(f"document.querySelector('#{sec} .stage3d').scrollIntoView({{block:'center'}})"); await pg.wait_for_timeout(5000)
                res[f'{tag} {sec}']=await pg.evaluate(FPS)
            await pg.evaluate("document.getElementById('trust').scrollIntoView()"); await pg.wait_for_timeout(1500)
            res[f'{tag} no scene in view (paused)']=await pg.evaluate(FPS)
            heap=await pg.evaluate("performance.memory? Math.round(performance.memory.usedJSHeapSize/1e6):null"); res[f'{tag} JS heap MB']=heap
            await pg.close()
        await b.close()
    for k,v in res.items(): print(k, v)
    json.dump(res,open('fps-results.json','w'),indent=1)
asyncio.run(main())
