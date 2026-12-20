"""Build a static Pages directory from reviewed files and a standalone sample canvas."""
from pathlib import Path
import hashlib
import shutil,subprocess,sys,base64
site=Path(__file__).resolve().parent
root=site.parent
desk=root/'plugins/pied-piper/skills/team-desk'
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=False)
for name in ('site.js','site.css','index.html','evilcharts-MIT.txt'):
    shutil.copy(site/name,out/name)

shutil.copy(desk/'assets/flow.js',out)
shutil.copytree(desk/'lab/press',out/'press',ignore=shutil.ignore_patterns('confetti.js','beui-MIT.txt','italic*'))
for name in ('reviewer','debate','think-aloud','self-review'):
    shutil.copy(root/f'assets/claude-code/{name}.png',out)
for name in ('canvas-branches','study','canvas'):
    shutil.copy(root/f'examples/research/{name}.png',out)
for name in ('recovery.webp','recovery.json'):
    shutil.copy(root/'examples/conflict'/name,out)
shutil.copy(root/'assets/space-canvas.webp',out)
shutil.copy(root/'assets/space.webp',out)
for shot in ('impact','resume','timeline','secure','pulse','review','dots','incubator','outcomes'):
    shutil.copy(root/f'assets/{shot}.webp',out)
logo=out/'piper.png'
shutil.copy(root/'assets/pied-piper.png',logo)
canvas=out/'canvas.html'
subprocess.run([sys.executable,'-I',str(desk/'scripts/lab.py'),'canvas','--out',str(canvas)],check=True)
html=canvas.read_text().replace('data:image/png;base64,'+base64.b64encode(logo.read_bytes()).decode(),'piper.png').replace('img-src data:',"img-src 'self' data:")
logo_url="piper.png?v="+hashlib.sha256(logo.read_bytes()).hexdigest()[:12]
canvas.write_text(html.replace('piper.png',logo_url))
(out/'.nojekyll').touch()

# Keep cached resources in sync with the markup on GitHub Pages.
css=out/'press/press.css'
font_version=hashlib.sha256((out/'press/sans.woff2').read_bytes()).hexdigest()[:12]
css.write_text(css.read_text().replace('"sans.woff2"',f'"sans.woff2?v={font_version}"'))
index=out/'index.html'
page=index.read_text()
for asset in ('press/press.css','press/press.js','press/motion.js','flow.js','site.css','site.js','piper.png','space.webp'):
    version=hashlib.sha256((out/asset).read_bytes()).hexdigest()[:12]
    page=page.replace(f'"{asset}"',f'"{asset}?v={version}"')
index.write_text(page)
