import sys
from playwright.sync_api import sync_playwright
p = sys.argv[1]
HEAD = '<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>[hidden]{display:none!important}</style>'
open('local.html', 'w').write(HEAD + open(p).read())
with sync_playwright() as pw:
    for name, launch in (("chromium", pw.chromium), ("firefox", pw.firefox)):
        try:
            b = launch.launch()
            break
        except Exception as e:
            print(name, "unavailable:", str(e).splitlines()[0])
    print("using", name)
    errs = []
    for w, tag in ((1200, "wide"), (390, "phone")):
        pg = b.new_page(viewport={"width": w, "height": 900})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + __import__("os").path.abspath("local.html"))
        pg.wait_for_timeout(1500)
        secs = pg.locator("section.swap")
        print(tag, "swap sections", secs.count(), "scrollW", pg.evaluate("document.documentElement.scrollWidth"), "broken", pg.evaluate("[...document.images].filter(i=>i.complete&&!i.naturalWidth).length"))
        if tag == "wide":
            for i in range(secs.count()):
                secs.nth(i).screenshot(path=f"s{i}_op.png")
                secs.nth(i).locator("button[data-set=van]").click()
                pg.wait_for_timeout(200)
                secs.nth(i).screenshot(path=f"s{i}_van.png")
            pg.locator("section.stack").filter(has_text="Villagers and other mobs").screenshot(path="mobs.png")
            pg.locator("section.status").screenshot(path="status.png")
        else:
            secs.nth(0).screenshot(path="phone_items.png")
            secs.nth(1).screenshot(path="phone_doors.png")
    print("errors", errs)
    b.close()
