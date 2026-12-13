# Pied Piper on GitHub Pages

The homepage uses the same fonts, color tokens, and illustrated cards and scenery as the canvas. JavaScript and CSS are local. The sample canvas runs offline and uses the same generator as the plugin. The site uses the public demo data and never reads a visitor’s repository. Installation commands only run when a visitor runs them.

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

The canvas and site bundle [beUI confetti](https://beui.dev/r/confetti.json) compiled to browser JavaScript ([MIT notice](../plugins/pied-piper/skills/team-desk/lab/press/beui-MIT.txt)). The latency chart adapts the polygon geometry and animation of [EvilCharts’ isometric bar chart](https://github.com/legions-developer/evilcharts/blob/main/src/registry/blocks/recharts/b-isometric-bar-chart.tsx) to browser SVG ([MIT notice](evilcharts-MIT.txt)). The other references informed original artwork and interactions.

| Reference | Application |
| --- | --- |
| [Kobra](https://kobra.systems/) | Halftone printing, gesture feedback and snapping the placement preview to a grid |
| [Bencho](https://bencho.dev/) | Working examples visitors can interact with |
| [Transitions](https://transitions.dev/transitions/) | Staged entrances, motion preferences and short transitions |
| [HorizonX](https://horizonx.so/) | Print textures and layered surfaces |
| [beUI](https://beui.dev/) | Card tilt and hover interactions |
| [BoardUI](https://boardui.com/) | Clear grouping of evidence and actions |
| [Arc UI](https://uiarc.dev/) | Reusable elements shared by full screens |
| [affectUI](https://www.affectui.com/) | Visible agent suggestions and explicit user choices |
| [EvilCharts](https://evilcharts.com/) | Animated and labeled before/after latency values |

DM Sans and Instrument Serif are bundled under their respective SIL Open Font Licenses in the [shared style directory](../plugins/pied-piper/skills/team-desk/lab/press/). The canvas contains its own notices.

## Installation references

- [Claude Code plugins](https://code.claude.com/docs/en/discover-plugins)
- [Codex plugins](https://developers.openai.com/codex/plugins/)
- [ChatGPT workspace marketplace import](https://help.openai.com/en/articles/20001504-importing-and-syncing-plugin-marketplaces-from-github)
- [Cursor team marketplace import](https://forum.cursor.com/t/cursor-2-6-team-marketplaces-for-plugins/153484)
