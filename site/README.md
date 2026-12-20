# Pied Piper on GitHub Pages

The homepage uses the same Geist and Geist Mono typography, color tokens and line icons as the canvas. JavaScript and CSS are local. The sample canvas runs offline and uses the same generator as the plugin. The site uses the public demo data and never reads a visitor’s repository. Installation commands only run when a visitor runs them.

## Preview from the repository root

Use a new output directory. Setup requires Python 3.10+ and npm. Browser checks need Python Playwright and Chromium. Set CHROMIUM if using a system binary, and AXE to a local axe.min.js to include accessibility checks.

```sh
python3 -I plugins/pied-piper/skills/team-desk/scripts/lab.py setup
python3 site/build.py release-web
python3 site/test_site.py release-web
python3 ui/design_smoke.py release-web
python3 -m http.server --bind 127.0.0.1 --directory release-web 8000
```

The published site is a static snapshot. Publish only the contents of the verified output directory at the root of the gh-pages branch, including .nojekyll. Keep generated bundles out of main. Rebuild after changes to the canvas or demo screenshots.

## Design references

The homepage opens on a five-step example of the two-tab save from the Space demo. The feature section shows the team discussion beside the running example. Opening the demo starts a new, scripted session. Change the retry strategy, follow each request and compare the results. The example shares the Space simulator and never writes to a project.

The connected paths draw on [Bencho](https://bencho.dev/) and [Kobra](https://kobra.systems/) interaction patterns. The AI reply and explicit pin action take cues from [affectUI](https://www.affectui.com/) and [BoardUI](https://boardui.com/). The site uses original HTML, SVG and JavaScript for these interactions.

The build versions stylesheet and script URLs by content hash so a new page cannot reuse stale versions of those files. The dependency diagram declares its stroke and fill in SVG as a fallback.

The workflow tour has five sections. Each example pairs a prompt with a screenshot or an illustrative output. A link such as [contract checks](https://solanki-aman.github.io/developer-workflow/#review/contract-checks) opens the selected example. The editable [recovery canvas](../examples/conflict/recovery.json) opens through **Open** on the standalone canvas.

The review map uses four fictional repositories. It deliberately marks the agent checkout as unavailable. The contract example mirrors the two fields in [the check profile](../checks/feature.json) and simulates a correction in the browser. The [retry probe](../examples/conflict/probe.py) is a separate in-memory simulation. The slide brief and storyboard illustrate the written deliverables.

The latency chart adapts the polygon geometry and animation of [EvilCharts’ isometric bar chart](https://github.com/legions-developer/evilcharts/blob/main/src/registry/blocks/recharts/b-isometric-bar-chart.tsx) to browser SVG ([MIT notice](evilcharts-MIT.txt)).

Geist and Geist Mono are bundled under the SIL Open Font License in the [shared style directory](../plugins/pied-piper/skills/team-desk/lab/press/). The canvas contains its own notices.

## Installation references

- [Claude Code plugins](https://code.claude.com/docs/en/discover-plugins)
- [Codex plugins](https://developers.openai.com/codex/plugins/)
- [ChatGPT workspace marketplace import](https://help.openai.com/en/articles/20001504-importing-and-syncing-plugin-marketplaces-from-github)
- [Cursor team marketplace import](https://forum.cursor.com/t/cursor-2-6-team-marketplaces-for-plugins/153484)

The [Motion](https://github.com/motiondivision/motion) mini build is local. To reproduce it, run `npm ci --ignore-scripts && npm run build` in `tools/motion`. Keep the MIT notices alongside the bundle. The default motion only illustrates state changes. The reduced-motion path supports manual stepping and skips directly to the result on Run.
