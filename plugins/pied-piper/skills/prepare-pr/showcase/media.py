"""Author and assemble branded slides and silent demos locally."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

SCRIPTS = Path(__file__).resolve().parents[2]/"team-desk/scripts"
design = runpy.run_path(str(SCRIPTS/"design.py"))
check = design["check"]


def branding(args):
    team = runpy.run_path(str(SCRIPTS/"team.py"))
    ctx = team["load"](args.home/"desk.sqlite",args.user,include_design=True)["context"]
    check(ctx.get("management") in (None,"current"),"Review your managed assignment first")
    return design["media_tokens"](ctx["design"].items())


def local(root, name):
    check(isinstance(name,str) and not Path(name).is_absolute(),"Use a relative path")
    file = (root/name).resolve(strict=True)
    check(file.is_relative_to(root) and file.is_file() and file.stat().st_size <= 256*1024**2,
          "Missing, oversized or external asset")
    return file


def rect(values):
    x,y,w,h = values
    check(0<=x<x+w<=1 and 0<=y<y+h<=1,"Invalid crop or focus")
    return x,y,x+w,y+h


def brief(args):
    story = args.story.resolve(strict=True)
    data = json.loads(design["read"](story))
    check(data.get("approved") is True,"Review the story and mark approved first")
    scenes = data["scenes"]
    check(2<=len(scenes)<=12,"Supply 2–12 scenes")
    check(all(s["revision"]==data["revision"] for s in scenes),"Capture revision mismatch")
    poster = data.get("poster",len(scenes)-1)
    check(type(poster) is int and 0<=poster<len(scenes),"Invalid poster")
    def fields(obj, names):
        out = {}
        for name,size in names.items():
            value = obj[name]
            check(isinstance(value,str) and value.strip() and value.isprintable() and len(value)<=size,
                  "Check "+name)
            out[name] = value.strip()
        return out
    task = dict(layout="piper-1",brand=branding(args),poster=poster,scenes=[],
                slide=fields(data,dict(feature=64,revision=64,outcome=96,before=126,benefit=126)))
    files = []
    for i,s in enumerate(scenes,1):
        check(("image" in s)!=("clip" in s),"Choose one image or clip")
        clip = "clip" in s
        file = local(story.parent,s["clip" if clip else "image"])
        check(file.suffix.lower() in ((".mp4",".webm",".mov") if clip else (".png",".jpg",".jpeg",".webp")),
              "Unsupported capture")
        check(type(s["seconds"]) is int and 2<=s["seconds"]<=15,"Use 2–15 seconds")
        scene = fields(s,dict(title=58,caption=94))
        for key in ("crop","focus"):
            if key in s:
                check(not clip,"Crop and focus require a still")
                rect(s[key])
                scene[key] = s[key]
        scene.update(seconds=s["seconds"],frame=f"frame-{i}.png",clip=clip,
                     captureHash=hashlib.sha256(file.read_bytes()).hexdigest())
        task["scenes"].append(scene)
        files.append(file)
    return task,files


def ff(*args):
    subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe",*args],
                   check=True,timeout=180)


def still(file,scene):
    from PIL import Image
    if scene["clip"]:
        from io import BytesIO
        file = BytesIO(subprocess.check_output(["ffmpeg","-nostdin","-v","error","-protocol_whitelist",
            "file,pipe","-i",file,"-frames:v","1","-f","image2pipe","-vcodec","png","-"],timeout=60))
    with Image.open(file) as im:
        check(im.width*im.height<=32000000,"Capture too large")
        box = rect(scene.get("crop",[0,0,1,1]))
        cropped = im.crop(tuple(round(v*n) for v,n in zip(box,im.size*2)))
        check(min(cropped.size)>=40,"Capture too small")
        return cropped.convert("RGBA")


def font_path(family):
    """Resolve a real installed font. Fontconfig can silently substitute another family."""
    from PIL import ImageFont
    def matches(file):
        try:
            face, style = ImageFont.truetype(str(file), 32).getname()
            return face.casefold() == family.casefold() and style.lower() in (
                "regular", "normal", "book", "roman", "medium")
        except (OSError, ValueError):
            return False
    if shutil.which("fc-match"):
        file = subprocess.check_output(["fc-match","-f","%{file}",family], text=True,timeout=10)
        if file and matches(file):
            return file
    for folder in (Path.home()/"Library/Fonts",Path("/Library/Fonts"),Path("/System/Library/Fonts"),
                   Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts",Path.home()/".local/share/fonts",
                   Path("/usr/share/fonts"),Path("/usr/local/share/fonts")):
        if folder.is_dir():
            for file in sorted(folder.rglob("*")):
                if file.suffix.lower() in (".ttf",".otf",".ttc") and matches(file):
                    return str(file)
    raise ValueError("Install the approved regular font family before rendering: "+family)


def fit_text(path, text, width, height, maximum, minimum, single=False):
    from PIL import ImageFont
    for size in range(maximum,minimum-1,-1):
        font = ImageFont.truetype(path,size)
        lines = []
        for word in text.split():
            if font.getlength(word)>width:
                break
            if lines and font.getlength(lines[-1]+" "+word)<=width:
                lines[-1]+=" "+word
            else:
                lines.append(word)
        else:
            if (not single or len(lines)==1) and len(lines)*size*1.3<=height:
                return font,lines
    raise ValueError("Shorten this text for the approved font: "+text[:48])


def executive(task, folder, face):
    from PIL import Image
    from pptx import Presentation
    from pptx.util import Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR
    brand, copy = task["brand"],task["slide"]
    deck = Presentation()
    deck.slide_width,deck.slide_height = Pt(960),Pt(540)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    def color(key):
        return RGBColor.from_string(brand[key][1:].upper())
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color("background")
    def rule(x,y,w,h):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Pt(x),Pt(y),Pt(w),Pt(h))
        shape.fill.solid()
        shape.fill.fore_color.rgb = color("accent")
        shape.line.fill.background()
    def label(text,x,y,w,h,size,minimum,bold=False):
        font,lines = fit_text(face,text,w*(.89 if bold else .96),h,size,minimum)
        frame = slide.shapes.add_textbox(Pt(x),Pt(y),Pt(w),Pt(h)).text_frame
        frame.margin_left=frame.margin_top=frame.margin_bottom=frame.margin_right=0
        frame.word_wrap=False
        frame.auto_size=None
        frame.vertical_anchor=MSO_ANCHOR.TOP
        for index,line in enumerate(lines):
            p = frame.add_paragraph() if index else frame.paragraphs[0]
            p.text=line
            p.line_spacing=Pt(font.size*1.26)
            p.space_before=p.space_after=Pt(0)
            p.font.name=brand["font"]
            p.font.size=Pt(font.size)
            p.font.bold=bold
            p.font.color.rgb=color("text")
    rule(38,31,28,5)
    label(copy["feature"],78,24,844,24,13,10,True)
    label(copy["outcome"],38,59,884,99,36,23,True)
    for i,(title,key) in enumerate((("Before","before"),("What changes","benefit"))):
        y=178+155*i
        rule(38,y,4,18)
        label(title,52,y-1,292,24,15,13,True)
        label(copy[key],38,y+31,310,117,17,13)
    poster=folder/"poster.png"
    with Image.open(poster) as im:
        ratio=min(544/im.width,306/im.height)
        w,h=im.width*ratio,im.height*ratio
    slide.shapes.add_picture(str(poster),Pt(378+(544-w)/2),Pt(174+(306-h)/2),Pt(w),Pt(h))
    rule(38,496,884,1)
    label("Revision "+copy["revision"],38,505,884,20,11,9)
    deck.save(folder/"executive-summary.pptx")


def compose(overlay, capture, scene, brand):
    from PIL import ImageDraw,ImageOps
    im = ImageOps.contain(capture,(1776,784))
    x,y = (1920-im.width)//2,158+(784-im.height)//2
    overlay.alpha_composite(im,(x,y))
    if "focus" in scene:
        coords = [a+round(v*n) for a,v,n in zip((x,y)*2,rect(scene["focus"]),im.size*2)]
        ImageDraw.Draw(overlay).rectangle(coords,outline=brand["accent"],width=5)


def author(task,files,folder):
    from PIL import Image,ImageDraw
    brand=task["brand"]
    face=font_path(brand["font"])
    total=len(files)
    for i,(scene,file) in enumerate(zip(task["scenes"],files),1):
        capture=still(file,scene)
        if i-1==task["poster"]:
            capture.save(folder/"poster.png")
        frame=Image.new("RGBA",(1920,1080),brand["background"])
        draw=ImageDraw.Draw(frame)
        def line(value,x,y,w,maximum,minimum,bold=False):
            font,lines=fit_text(face,value,w,maximum*1.31,maximum,minimum,single=True)
            check(len(lines)==1,"Shorten the caption")
            draw.text((x,y),value,fill=brand["text"],font=font,anchor="lm",stroke_width=int(bold))
        draw.rectangle((72,36,111,43),fill=brand["accent"])
        line(task["slide"]["feature"],130,40,1460,26,19)
        line(f"{i:02}  /  {total:02}",1690,40,158,26,20)
        line(scene["title"],72,103,1776,50,32,True)
        line(scene["caption"],72,1002,1776,36,24)
        draw.rectangle((0,1070,round(1920*i/total)-1,1079),fill=brand["accent"])
        compose(frame,capture,scene,brand)
        frame.convert("RGB").save(folder/scene["frame"])
    executive(task,folder,face)
    validate_slide(folder/"executive-summary.pptx",task)


def validate_slide(path,task):
    with zipfile.ZipFile(path) as deck:
        check(sum(n.startswith("ppt/slides/slide") and n.endswith(".xml") for n in deck.namelist())==1,
              "Expected one executive slide")
        def xml(name):
            check(deck.getinfo(name).file_size<=8*1024**2,"Excessive slide XML")
            return ET.fromstring(deck.read(name))
        size = xml("ppt/presentation.xml").find("{*}sldSz")
        check(size is not None and abs(int(size.attrib["cx"])/int(size.attrib["cy"])-16/9)<.001,
              "Use a 16:9 slide")
        slide = xml("ppt/slides/slide1.xml")
        text = "".join(t.text or "" for t in slide.findall(".//{*}t"))
        for key in ("outcome","revision"):
            check("".join(task["slide"][key].split()) in "".join(text.split()),
                  "Missing editable "+key+" on slide")


def render(task,files,work,tmp):
    from PIL import Image
    dest = tmp/"export"
    dest.mkdir(mode=0o700)
    deck = local(work,"executive-summary.pptx")
    validate_slide(deck,task)
    shutil.copyfile(deck,dest/deck.name)
    parts = []
    for i,(scene,file) in enumerate(zip(task["scenes"],files)):
        with Image.open(local(work,scene["frame"])) as frame:
            check(frame.format=="PNG" and frame.size==(1920,1080),"Expected 1920×1080 PNG")
            overlay = frame.convert("RGBA")
        layer = tmp/f"{i}.png"
        box = (72,158,1848,942)
        if scene["clip"]:
            color = task["brand"]["background"]
            overlay.paste((0,0,0,0),box)
            inputs = ["-i",file,"-i",layer,"-filter_complex",
                "[0:v]setpts=PTS-STARTPTS,scale=1776:784:force_original_aspect_ratio=decrease,"
                "pad=1920:1080:(ow-iw)/2:158+(784-ih)/2:color="+color+",setsar=1[app];"
                "[app][1:v]overlay=0:0,fps=30[v]","-map","[v]"]
        else:
            inputs = ["-loop","1","-framerate","30","-i",layer]
        overlay.save(layer)
        ff(*inputs,"-an","-sn","-map_metadata","-1","-t",str(scene["seconds"]),"-c:v","libx264",
           "-threads","3","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",tmp/f"{i}.mp4")
        parts.append(f"file '{i}.mp4'")
    listing = tmp/"parts.txt"
    listing.write_text("\n".join(parts)+"\n")
    video = dest/"demo.mp4"
    ff("-f","concat","-safe","1","-i",listing,"-c","copy","-movflags","+faststart",video)
    streams = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
                                                 "-of","json",video],timeout=30))["streams"]
    duration = sum(s["seconds"] for s in task["scenes"])
    v = streams[0]
    check(len(streams)==1 and (v["codec_name"],v["width"],v["height"],v["avg_frame_rate"])==
          ("h264",1920,1080,"30/1") and abs(float(v["duration"])-duration)<.08,"Verify clip lengths and video format")
    return dest


def main(argv=None):
    parser = argparse.ArgumentParser(prog="piper showcase")
    sub = parser.add_subparsers(required=True,dest="action")
    for action in ("brand","brief","build"):
        p = sub.add_parser(action)
        p.add_argument("--home",type=Path,default=Path.home()/".pied-piper")
        p.add_argument("--user",default=os.getenv("USER","Developer"))
        if action!="brand":
            p.add_argument("story",type=Path)
            p.add_argument("out",type=Path)
        if action=="build":
            p.add_argument("--work",type=Path,required=True)
            p.add_argument("--reviewed",action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action=="brand":
            print(json.dumps(branding(args),indent=2))
            return
        task,files = brief(args)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as folder:
            tmp = Path(folder)
            if args.action=="brief":
                dest = tmp/"brief"
                dest.mkdir(mode=0o700)
                design["write"](dest/"brief.json",task)
                author(task,files,dest)
                print("Review executive-summary.pptx and the annotated scene previews before build.")
            else:
                check(args.reviewed,"Review the generated slide and scene previews before --reviewed")
                work = args.work.resolve(strict=True)
                check(json.loads(design["read"](local(work,"brief.json")))==task,
                      "Brand, story or captures changed. Regenerate the showcase previews.")
                dest = render(task,files,work,tmp)
            check(not os.path.lexists(args.out),"Choose a new output directory")
            dest.rename(args.out)
    except (OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError,zipfile.BadZipFile,
            ET.ParseError,subprocess.SubprocessError,ImportError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
