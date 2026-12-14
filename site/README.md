# Pied Piper on GitHub Pages

The homepage uses the same DM Sans typography, color tokens and line icons as the canvas. JavaScript and CSS are local. The sample canvas runs offline and uses the same generator as the plugin. The site uses the public demo data and never reads a visitor’s repository. Installation commands only run when a visitor runs them.

## Preview from the repository root

Use a new output directory. Setup requires Python 3.10+ and npm. Browser checks need Python Playwright and Chromium. Set CHROMIUM if using a system binary, and AXE to a local axe.min.js to include accessibility checks.

```sh
python3 -I plugins/pied-piper/skills/team-desk/scripts/lab.py setup
python3 site/build.py release-web
python3 site/test_site.py release-web
python3 -m http.server --bind 127.0.0.1 --directory release-web 8000
```

The published site is a static snapshot. Publish only the contents of the verified output directory at the root of the gh-pages branch, including .nojekyll. Keep generated bundles out of main. Rebuild after changes to the canvas or demo screenshots.

## Design references

The galaxy is an original seeded particle render. The build ships the compressed still, so the browser only animates the orbits and a slow drift. Reduced motion keeps the scene still. To regenerate it, run the command in [spiral.cjs](spiral.cjs) with Node and ImageMagick.

The [Astra introduction](https://openai.com/index/gpt-6-astra/), [HorizonX backgrounds](https://horizonx.so/shaders), [Kobra motion components](https://kobra.systems/) and [Transitions](https://transitions.dev/) informed the composition, pointer lighting and tab transitions. These interactions use local CSS and JavaScript.

The build versions stylesheet and script URLs by content hash so a new page cannot reuse stale versions of those files. The dependency diagram declares its stroke and fill in SVG as a fallback.

The interactive change map uses a sample save across four repositories. Each file button reveals its own review question or finding.

The latency chart adapts the polygon geometry and animation of [EvilCharts’ isometric bar chart](https://github.com/legions-developer/evilcharts/blob/main/src/registry/blocks/recharts/b-isometric-bar-chart.tsx) to browser SVG ([MIT notice](evilcharts-MIT.txt)).

DM Sans is bundled under the SIL Open Font License in the [shared style directory](../plugins/pied-piper/skills/team-desk/lab/press/). The canvas contains its own notices.

## Installation references

- [Claude Code plugins](https://code.claude.com/docs/en/discover-plugins)
- [Codex plugins](https://developers.openai.com/codex/plugins/)
- [ChatGPT workspace marketplace import](https://help.openai.com/en/articles/20001504-importing-and-syncing-plugin-marketplaces-from-github)
- [Cursor team marketplace import](https://forum.cursor.com/t/cursor-2-6-team-marketplaces-for-plugins/153484)
