"""End-to-end keyboard, phone, reset, empty and CSV tests on the actual static demo.
Run from the repo using PLAYWRIGHT_CHROMIUM=/path/to/chromium python tests/browser.py.
"""
from functools import partial
import http.server
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

docs=Path(__file__).resolve().parents[1]/'docs'
handler=partial(http.server.SimpleHTTPRequestHandler,directory=str(docs))
with http.server.ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        options={'args':['--no-sandbox','--disable-dev-shm-usage']}
        if binary:=os.environ.get('PLAYWRIGHT_CHROMIUM'):
            options['executable_path']=binary
        b=p.chromium.launch(**options)
        for width in (1440,390,320):
            page=b.new_page(viewport={'width':width,'height':850},is_mobile=width<600,has_touch=width<600,reduced_motion='reduce' if width==320 else 'no-preference',accept_downloads=True)
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            assert page.goto(f'http://127.0.0.1:{server.server_port}/',wait_until='networkidle').ok
            expect(page.get_by_role('heading',level=1)).to_have_text('DisputeEvidence Desk.')
            expect(page.locator('#scope select')).to_have_count(8)
            expect(page.locator('#scope-meta')).to_contain_text('4,800 synthetic records')
            initial=page.locator('#count-set').inner_text()
            assert int(initial)>0
            def timeline(used, total):
                durations=page.locator('.shift-block').evaluate_all("(nodes)=>nodes.map(n=>[+n.dataset.minutes,n.classList.contains('r4')])")
                assert sum(n for n,_ in durations)==total,(durations,total)
                assert sum(n for n,idle in durations if not idle)==used
                expect(page.locator('#shift-summary')).to_contain_text(f'{used} min scheduled')
                if total:
                    widths=page.locator('.shift-block').evaluate_all("(nodes)=>nodes.map(n=>n.getBoundingClientRect().width)")
                    assert all(abs(w/ sum(widths) - d[0]/total)<.006 for w,d in zip(widths,durations))
            timeline(476,480)
            page.get_by_text('Inspect scheduled intervals',exact=True).focus()
            page.get_by_text('Inspect scheduled intervals',exact=True).press('Enter')
            expect(page.locator('#shift-intervals li').last).to_contain_text('476–480 min')
            expect(page.locator('#shift-intervals li').last).to_contain_text('Unused capacity')
            page.get_by_text('Inspect scheduled intervals',exact=True).press('Enter')
            page.locator('#reason').focus()
            page.locator('#reason').press('ArrowDown')
            expect(page.locator('#reason')).to_have_value('0')
            expect(page.locator('#change')).to_contain_text('Scope filter')
            page.locator('#channel').select_option('1')
            page.locator('#minCents').select_option('20000')
            page.locator('#capacity').select_option('240')
            expect(page.locator('#change')).to_contain_text('Planning scenario')
            expect(page.locator('#time-set')).to_contain_text('/ 240')
            used=int(page.locator('#time-set').inner_text().split('/')[0])
            timeline(used,240)
            if width==320:
                assert page.locator('#shift-strip').evaluate('e=>e.getAnimations().length')==0
            page.locator('#capacity').select_option('0')
            expect(page.locator('#shift-summary')).to_contain_text('No analyst time')
            expect(page.locator('.shift-block')).to_have_count(0)
            page.locator('#capacity').select_option('240')
            with page.expect_download() as d:
                page.get_by_role('button',name='Export scoped CSV').click()
            result=d.value.path().read_text().splitlines()
            assert len(result)>1 and ',Delivery,Web,' in result[1]
            assert all(r.endswith(',74,24,15,20000,240,risk') for r in result[1:])
            page.locator('#minCents').select_option('150000')
            expect(page.get_by_role('button',name='Export scoped CSV')).to_be_disabled()
            expect(page.get_by_text('Nothing matches.',exact=False)).to_be_visible()
            page.get_by_role('button',name='Reset inputs').click()
            expect(page.locator('#count-set')).to_have_text(initial)
            expect(page.locator('#change')).to_contain_text('Reset')
            assert page.evaluate('document.documentElement.scrollWidth<=document.documentElement.clientWidth+1')
            assert not errors,errors
            if width in (1440,390) and os.environ.get('DISPUTE_SCREEN_DIR'):
                page.screenshot(path=str(Path(os.environ['DISPUTE_SCREEN_DIR'])/f'Dispute-{width}.png'),full_page=True)
            page.close()
            print(f'{width}px: eight inputs, keyboard, combined scenarios, CSV, proportional timeline, empty state, reset, no page overflow')
