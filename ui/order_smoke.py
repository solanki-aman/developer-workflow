"""Exercise async preparation and real layout at desktop and mobile widths."""

import os, runpy
from pathlib import Path
from playwright.sync_api import sync_playwright

desk = Path(__file__).resolve().parents[1] / "plugins/pied-piper/skills/team-desk"
check = runpy.run_path(str(desk / "scripts/quality.py"))["check_order"]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for width in (375, 1280):
        page = browser.new_page(viewport={"width": width, "height": 750})
        page.set_content(
            '<main style="display:flex;flex-direction:column"></main><ol aria-live="polite" aria-relevant="additions"></ol>'
        )
        page.add_script_tag(
            content=(desk / "assets/order.mjs")
            .read_text()
            .replace("export function", "function")
        )
        result = page.evaluate("""async () => {
          const t = createOrderTrace(), send = orderedCommit(), paint = orderedCommit();
          const main = document.querySelector('main'), log = document.querySelector('ol');
          const prepared = [], commits = [];
          const frame = () => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
          const tasks = ['chart','text','chart','table','answer'].map((key,index) => {
            const n = t.arrive(key);
            return send(async () => {
              await new Promise(resolve => setTimeout(resolve,n === 1 ? 60 : 0));
              prepared.push(n);
              return n;
            }, () => {
              t.sent(n);
              t.received(n);
              commits.push(paint(async () => {
                if(n===1) await new Promise(resolve => setTimeout(resolve,60));
                if(n===4) throw Error('fixture failure');
                return 'Result '+n;
              }, async state => {
                let node = document.getElementById(key);
                if(!node) {
                  node = document.createElement('article');
                  node.id = key;
                  main.append(node);
                }
                node.textContent=state.ok ? state.value : 'Unable to load table';
                const item = document.createElement('li');
                item.textContent = n+' '+node.textContent;
                log.append(item);
                t.announced(Number(item.textContent.split(' ')[0]));
                await frame();
                const nodes = [...main.children].filter(el => el.getBoundingClientRect().height>0);
                const reading = nodes.map(el=>el.id);
                const visual = nodes.sort((a,b)=>a.getBoundingClientRect().top-b.getBoundingClientRect().top).map(el=>el.id);
                t.revealed(n,visual,reading);
              }));
            });
          });
          await Promise.all(tasks);
          await Promise.all(commits);
          return {prepared,trace:t.snapshot()};
        }""")
        assert result["prepared"][0] != 1
        assert result["trace"]["arrivals"] == [1, 2, 1, 3, 4]
        assert not check(result["trace"]), result
        assert page.locator("article").all_text_contents() == [
            "Result 3",
            "Result 2",
            "Unable to load table",
            "Result 5",
        ]
        assert page.locator("ol li").count() == 5
        page.close()
    browser.close()
print("Stream order, layout, DOM and live-region insertion passed at both widths")
