# axe-core accessibility audit (WCAG 2.0/2.1/2.2 A+AA + best practice) in light, dark, 2D, palette and mobile states.
# Serve web/dist on :8710; run from a folder with `npm i axe-core`: python scripts/audit_axe.py
import os
import asyncio, json
from playwright.async_api import async_playwright
AXE=open('node_modules/axe-core/axe.min.js').read()
async def run(pg, label):
    await pg.add_script_tag(content=AXE)
    r = await pg.evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']}}).then(r=>({v:r.violations.map(v=>({id:v.id,impact:v.impact,n:v.nodes.length,help:v.help,t:v.nodes.slice(0,3).map(n=>n.target.join(' '))})),p:r.passes.length,i:r.incomplete.map(v=>v.id)}))")
    print(f"[{label}] passes={r['p']} violations={len(r['v'])} incomplete={r['i']}")
    for v in r['v']: print("   ", v['impact'], v['id'], v['n'], v['help'], v['t'])
    return r
async def main():
    out={}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        for theme in ['light','dark']:
            ctx = await b.new_context(viewport={"width":1440,"height":900}, color_scheme=theme)
            pg = await ctx.new_page(); await pg.goto(os.environ.get("APP_URL","http://localhost:8710/"), wait_until="networkidle")
            for sec in ['story','galaxy','orbit','terrain','score','trust']:
                await pg.evaluate(f"document.getElementById('{sec}').scrollIntoView()"); await pg.wait_for_timeout(1200)
            await pg.wait_for_timeout(1500)
            out[theme]=await run(pg, theme+" full page")
            if theme=='light':
                await pg.click("text=2D mode"); await pg.wait_for_timeout(800); out['2d']=await run(pg,"2D mode")
                await pg.keyboard.press("Control+k"); await pg.wait_for_timeout(300); out['palette']=await run(pg,"command palette open")
                await pg.keyboard.press("Escape")
                # keyboard: tab order reaches skip link first, focus visible
                await pg.evaluate("window.scrollTo(0,0)"); await pg.keyboard.press("Tab")
                f = await pg.evaluate("document.activeElement.className + '|' + document.activeElement.textContent")
                print("first Tab focus:", f)
                n=0; seen=set()
                for _ in range(80):
                    await pg.keyboard.press("Tab"); t=await pg.evaluate("document.activeElement.tagName+':'+(document.activeElement.getAttribute('aria-label')||document.activeElement.textContent||'').slice(0,30)"); seen.add(t); n+=1
                print("distinct focusable reached in 80 tabs:", len(seen))
            await ctx.close()
        m = await (await b.new_context(viewport={"width":390,"height":844})).new_page()
        await m.goto(os.environ.get("APP_URL","http://localhost:8710/"), wait_until="networkidle"); await m.wait_for_timeout(2000); out['mobile']=await run(m,"mobile 390px")
        await m.screenshot(path="audit-mobile.png")
        await b.close()
    json.dump(out, open('axe-results.json','w'), indent=1)
asyncio.run(main())
