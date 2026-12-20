"""Exercise the built site over localhost. Set CHROMIUM to select a browser."""
import functools, http.server, os, pathlib, sys, threading
from playwright.sync_api import sync_playwright,expect

class Local(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Local,directory=sys.argv[1]))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    for width,height in [(1400,910),(390,844),(320,715)]:
        tab=browser.new_page(viewport=dict(width=width,height=height),reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
        errors=[]
        tab.set_default_timeout(4500)
        tab.on("pageerror",lambda e:errors.append(str(e)))
        tab.on('response',lambda r:errors.append(r.url) if r.status>=400 else None)
        tab.goto(url)
        tab.evaluate('document.fonts.ready')
        assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert tab.evaluate("""() => [...document.querySelectorAll('link[rel=stylesheet],script[src]')].every(
            el=>new URL(el.href||el.src).searchParams.has('v'))""")
        assert tab.locator('.network svg').get_attribute('fill')=='none'
        assert tab.locator('.network path').evaluate("el=>getComputedStyle(el).fill=='none'")
        expect(tab.locator('#stations button')).to_have_count(5)
        if os.getenv("PP_SCREEN"):
            tab.screenshot(path=os.environ['PP_SCREEN']+f'/home-{width}.png',full_page=True)
        if os.getenv('AXE'):
            tab.add_script_tag(path=os.environ['AXE'])
            results=tab.evaluate("async()=> (await axe.run()).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])")
            assert not results,results
        tab.emulate_media(color_scheme='dark')
        expect(tab.locator('html')).to_have_attribute('data-theme','dark')
        assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if os.getenv('AXE'):
            assert not tab.evaluate("async()=> (await axe.run()).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])")
        tab.click('header [data-mode=light]')
        tab.reload()
        expect(tab.locator('html')).to_have_attribute('data-theme','light')
        if width==1400:
            tab.emulate_media(reduced_motion="no-preference")
            tab.click("#runTrace")
            expect(tab.locator("#stepCount")).to_have_text("2 / 5")
            tab.click("#runTrace")
            expect(tab.locator("#runTrace")).to_have_text("Continue")
            tab.emulate_media(reduced_motion="reduce")
            tab.click("#restartTrace")
        tab.click("#runTrace")
        expect(tab.locator("#traceTitle")).to_contain_text("gone")
        tab.select_option("#strategy","same")
        tab.click("#nextStep")
        expect(tab.locator("#wire")).to_contain_text("412")
        tab.click("#backStep")
        tab.click("#runTrace")
        expect(tab.locator("#traceTitle")).to_contain_text("survives")
        tab.click("#restartTrace")
        expect(tab.locator("#stepCount")).to_have_text("1 / 5")
        tab.click('[data-choice="1"]')
        expect(tab.locator('#ship [data-plan="name"]')).to_have_text("Keep a separate copy")
        expect(tab.locator('#understand [data-plan="name"]')).to_have_text("Keep a separate copy")
        tab.click('.scrubTools button:last-of-type')
        expect(tab.locator('.moment')).to_contain_text("reopen his copy")
        tab.click('[data-choice="0"]')
        expect(tab.locator('.moment')).to_contain_text("both titles")
        for i, term in enumerate(('Stale draft','retry behavior','local draft','unchanged caller')):
            file_button=tab.locator('.network button').nth(i)
            file_button.click()
            expect(file_button).to_have_attribute('aria-pressed','true')
            expect(tab.locator('#finding')).to_contain_text(term)
        expect(tab.locator('#reason')).to_contain_text('No agent checkout supplied')
        for stage,count in [('brainstorm',5),('team',7),('understand',3),('review',7),('ship',5)]:
            chapter=tab.locator('#'+stage)
            choices=chapter.locator('.choices button')
            expect(choices).to_have_count(count)
            for category in choices.all():
                category.click()
                expect(category).to_have_attribute('aria-pressed','true')
                expect(chapter.locator('.choices [aria-pressed=true]')).to_have_count(1)
                chapter.locator('.visual img').evaluate_all("imgs=>Promise.all(imgs.map(img=>img.decode()))")
                assert chapter.locator('.source').get_attribute('href')
                chapter.locator('.ask button').click()
                assert tab.evaluate('navigator.clipboard.readText()')==chapter.locator('blockquote').text_content()
                assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth')
                if stage=='review' and category.inner_text()=='Cross-repo review':
                    assert tab.locator('.network').evaluate("""net=>[...net.querySelectorAll('button')].every(b=>
                        b.getBoundingClientRect().right<=net.parentElement.getBoundingClientRect().right &&
                        b.scrollWidth<=b.clientWidth)""")
        tab.goto(url+'/#review/contract-checks')
        tab.reload()
        expect(tab.locator('#eventName')).to_have_text("canvas_update")
        tab.click('#matchEvent')
        expect(tab.locator('#eventName')).to_have_text("canvas_updated")
        expect(tab.locator('.verdict')).to_contain_text("still need runtime tests")
        tab.click('#matchEvent')
        expect(tab.locator('.verdict')).to_contain_text("Mismatch")
        expect(tab.locator('.samples a')).to_have_count(7)
        with tab.expect_download() as download:
            tab.locator('.download').click()
        recovery=download.value.path().read_bytes()
        for i in range(4):
            tab.locator('#clients button').nth(i).click()
            tab.click('#copyCode')
            assert tab.evaluate('navigator.clipboard.readText()')==tab.inner_text('#code')
            assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
        with tab.expect_popup() as demo:
            tab.locator('.verdictPane a[href="canvas.html?space=demo"]').click()
        preview=demo.value
        expect(preview.locator('#spacePanel')).to_be_visible()
        board=preview
        board.goto(url+'/canvas.html')
        board.wait_for_load_state()
        expect(board.locator('#deck button')).to_have_count(7)
        assert board.locator(".hero").evaluate('img=>img.naturalWidth>0')
        board.set_input_files('#file',dict(name='recovery.json',mimeType='application/json',buffer=recovery))
        expect(board.locator('#list option')).to_have_count(6)
        expect(board.locator('#title')).to_have_text('Two-tab saves')
        for i,kind in enumerate("Idea Question Comment Text Component API Decision".split()):
            board.goto(url+'/' + tab.locator('.samples a').nth(i).get_attribute("href"))
            expect(board.locator("#kind")).to_have_value(kind)
            expect(board.locator("#stamp svg")).to_have_count(1)
            board.fill("#draft","Keep my note")
            board.locator("#starters button").last.click()
            assert board.input_value("#draft").startswith("Keep my note\n")
            assert board.locator("#editor").evaluate("""el=>el.querySelector(".sheet").scrollWidth<=el.clientWidth &&
                el.querySelector("#results").getBoundingClientRect().right<=innerWidth &&
                el.getBoundingClientRect().top>=document.querySelector('header').getBoundingClientRect().bottom""")
            board.click("#new")
        board.keyboard.press("n")
        board.fill("#draft","My decision")
        tab.click('header [data-mode=dark]')
        expect(board.locator('html')).to_have_attribute('data-theme','dark')
        expect(board.locator('#draft')).to_have_value('My decision')
        if os.getenv('AXE'):
            board.add_script_tag(path=os.environ['AXE'])
            violations=board.evaluate("async()=> (await axe.run()).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])");assert not violations,violations
        board.click("#add")
        expect(board.locator('#list option').last).to_contain_text("My decision")
        board.goto(url+'/canvas.html?space=demo')
        expect(board.locator('html')).to_have_attribute('data-theme','dark')
        board.fill('#say','Unsent message')
        toggle='#spacePanel' if width < 1000 else '#rail'
        board.click(toggle+' [data-mode=light]')
        expect(board.locator('#say')).to_have_value('Unsent message')
        expect(tab.locator('html')).to_have_attribute('data-theme','light')
        board.click(toggle+' [data-mode=system]')
        expect(tab.locator('html')).to_have_attribute('data-theme','dark')
        board.emulate_media(color_scheme='dark')
        if os.getenv('AXE'):
            board.add_script_tag(path=os.environ['AXE'])
            violations=board.evaluate("async()=> (await axe.run()).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])");assert not violations,violations
        if width < 1000:
            board.click('.compact [data-view=run]')
        for save in board.locator('.tabsDemo form button').all():
            save.click()
        expect(board.locator('#requestLog')).to_contain_text('412')
        expect(board.locator('#versionNo')).to_have_text('v8')
        compare=board.locator('.tabsDemo form > button').last
        expect(compare).to_have_text('Compare')
        compare.click()
        expect(compare).to_have_text('Use latest')
        expect(board.locator('#draftTab1')).to_have_value('Launch checklist')
        compare.click()
        expect(board.locator('#draftTab1')).to_have_value('Launch plan — Q4')
        board.click('.workBar [data-view=files]')
        with board.expect_download() as notes:
            board.click('#downloadNotes')
        assert 'PATCH /title' in notes.value.path().read_text()
        board.click('#returnChat' if width < 1000 else '#closePane')
        expect(board.locator('#say')).to_have_value('Unsent message')
        if width >= 1000:
            board.click('#startCanvas')
            expect(board.locator('body')).to_have_attribute('data-view','canvas')
        pin=board.locator('#thread .ai button[data-message-id]')
        board.locator('#thread .ai').hover()
        pin.click()
        expect(pin).to_have_text('View on canvas')
        expect(board.locator('#list option')).to_have_count(5)
        if width < 1000:
            board.click('#spaceToggle')
        board.locator('#thread .ai').hover()
        pin.click()
        expect(board.locator('#list option')).to_have_count(5)
        assert board.input_value('#list')
        board.locator('#menu summary').first.click()
        board.click('#remove')
        expect(pin).to_have_text('Pin to canvas')
        expect(board.locator('#list option')).to_have_count(4)
        board.close()
        assert not errors,errors
        tab.close()
        print('Passed',width)
    browser.close()
server.shutdown()
