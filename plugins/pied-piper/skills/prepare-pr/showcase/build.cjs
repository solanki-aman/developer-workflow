// Build both artifacts from a single reviewed, local storyboard.
const fs = require("node:fs");
const path = require("node:path");
const {execFileSync} = require("node:child_process");
const {createCanvas, loadImage, GlobalFonts} = require("@napi-rs/canvas");
const PptxGenJS = require("pptxgenjs");
const navy = "#0B2342", blue = "#075DAD", muted = "#405C75", gold = "#F7A337";
const width = 1920, height = 1080;
GlobalFonts.registerFromPath(path.resolve(__dirname,"../../team-desk/lab/press/sans.woff2"),"PiperSans");

function check(ok, message) {
  if (!ok) throw new Error(message);
}

function line(value, max) {
  check(typeof value === "string" && value.trim() && value.length <= max &&
    !/[\x00-\x1f]/.test(value), "Expected a single line of 1–" + max + " characters");
  return value.trim();
}

function local(root, name, extensions) {
  check(typeof name === "string" && !path.isAbsolute(name), "Use a relative capture path");
  const file = fs.realpathSync(path.resolve(root, name));
  const stat = fs.statSync(file);
  check(!path.relative(root, file).startsWith("..") && stat.isFile() &&
    stat.size <= 256 * 1024 * 1024 && extensions.test(file), "Invalid capture or outside storyboard");
  return file;
}

function fit(w, h, x, y, maxW, maxH) {
  const scale = Math.min(maxW / w, maxH / h);
  return {x:x+(maxW-w*scale)/2, y:y+(maxH-h*scale)/2, w:w*scale, h:h*scale};
}

function ffmpeg(args) {
  execFileSync("ffmpeg", ["-nostdin","-loglevel","error","-protocol_whitelist","file,pipe",...args],
    {timeout:180000, stdio:["ignore","ignore","inherit"]});
}

function cropImage(image, rect) {
  if (!rect) return image;
  check(Array.isArray(rect) && rect.length===4 && rect.every(Number.isFinite),"Invalid crop");
  const [x,y,w,h] = rect;
  check(x>=0 && y>=0 && w>0 && h>0 && x+w<=1 && y+h<=1,"Crop exceeds capture");
  const cw=Math.round(image.width*w), ch=Math.round(image.height*h);
  check(cw>=40 && ch>=40,"Crop is too small");
  const crop=createCanvas(cw,ch);
  crop.getContext("2d").drawImage(image,x*image.width,y*image.height,cw,ch,0,0,cw,ch);
  return crop;
}

function annotate(file, plan, scene, index, capture) {
  const canvas = createCanvas(width,height);
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = navy;
  ctx.fillRect(0,0,width,height);
  function text(value, x, y, size, color, weight=500) {
    ctx.fillStyle = color;
    ctx.font = weight + " " + size + "px PiperSans, Arial, sans-serif";
    check(ctx.measureText(value).width < width-2*x, "Shorten the title or caption");
    ctx.fillText(value,x,y);
  }
  const count = plan.scenes.length;
  text(plan.feature + "   /   " + (index+1) + " of " + count,72,57,26,"#B7DAF8");
  text(scene.title,72,123,52,"white",700);
  ctx.fillStyle = "#132E51";
  ctx.fillRect(72,158,1776,784);
  if (scene.clip) ctx.clearRect(72,158,1776,784);
  else {
    const box = fit(capture.width,capture.height,72,158,1776,784);
    ctx.drawImage(capture,box.x,box.y,box.w,box.h);
    if (scene.focus) {
      const [x,y,w,h] = scene.focus;
      check(scene.focus.length===4 && scene.focus.every(Number.isFinite) &&
        x>=0 && y>=0 && w>0 && h>0 && x+w<=1 && y+h<=1, "Invalid focus region");
      ctx.strokeStyle=gold;
      ctx.lineWidth=5;
      ctx.strokeRect(box.x+x*box.w,box.y+y*box.h,w*box.w,h*box.h);
    }
  }
  text(scene.caption,72,1024,36,"white");
  ctx.fillStyle=gold;
  ctx.fillRect(0,1072,width*(index+1)/count,8);
  fs.writeFileSync(file,canvas.toBuffer("image/png"));
}

async function slide(plan, image, target) {
  const deck = new PptxGenJS();
  deck.layout = "LAYOUT_WIDE";
  deck.author = "Pied Piper";
  deck.title = plan.outcome;
  const page = deck.addSlide();
  function text(value,x,y,w,h,size,color,bold=false) {
    page.addText(value,{x,y,w,h,fontFace:"Arial",fontSize:size,bold,
      color:color.slice(1),margin:0,align:"left",valign:"middle",fit:"shrink"});
  }
  text(plan.feature,0.6,0.35,12,0.33,14,blue,true);
  text(plan.outcome,0.58,0.79,12.1,1.33,32,navy,true);
  text("Before",0.6,2.5,4.1,0.33,16,blue,true);
  text(plan.before,0.6,2.91,4.05,1.51,18,navy);
  text("What changes",0.6,4.78,4.1,0.34,16,blue,true);
  text(plan.benefit,0.6,5.18,4.05,1.56,18,navy);
  const box = fit(image.width,image.height,5.05,2.36,7.68,4.38);
  page.addImage({...box,data:"data:image/png;base64,"+image.bytes.toString("base64"),altText:plan.outcome});
  text("Revision " + plan.revision,0.6,7.02,12,0.26,11,muted);
  await deck.writeFile({fileName:target});
}

async function build(source, out) {
  check(source && out && !fs.existsSync(out), "Pass a storyboard and a new output directory");
  const root=path.dirname(fs.realpathSync(source));
  const plan=JSON.parse(fs.readFileSync(source,"utf8"));
  check(plan.approved === true, "Review all captures and copy before marking approved");
  for (const [key,limit] of Object.entries({feature:64,revision:64,outcome:96,before:126,benefit:126}))
    plan[key]=line(plan[key],limit);
  check(Array.isArray(plan.scenes) && plan.scenes.length>=2 && plan.scenes.length<=12,
    "Use 2–12 scenes");
  const tmp=fs.mkdtempSync(path.join(path.dirname(out),".piper-"));
  const dest=path.join(tmp,"showcase");
  fs.mkdirSync(dest,{mode:0o700});
  try {
    const parts=[];
    let poster, duration=0;
    for (const [i,s] of plan.scenes.entries()) {
      check(s.revision===plan.revision, "Capture revision mismatch");
      check(!!s.image !== !!s.clip && (!s.clip || (!s.focus && !s.crop)),"Choose one still or clip. Focus applies to stills");
      check(Number.isInteger(s.seconds) && s.seconds>=2 && s.seconds<=15,"Use 2–15 seconds per scene");
      s.title=line(s.title,58);
      s.caption=line(s.caption,94);
      duration+=s.seconds;
      const overlay=path.join(tmp,i+".png");
      const part=path.join(tmp,i+".mp4");
      let clip, input;
      if (s.clip) {
        clip=local(root,s.clip,/\.(mp4|webm|mov)$/i);
        input=path.join(tmp,"shot"+i+".png");
        ffmpeg(["-i",clip,"-frames:v","1",input]);
      } else input=local(root,s.image,/\.(png|jpe?g|webp)$/i);
      const capture=cropImage(await loadImage(fs.readFileSync(input)),s.crop);
      check(capture.width*capture.height<=32000000,"Capture is too large");
      if (i===(plan.poster ?? plan.scenes.length-1)) {
        const canvas=createCanvas(capture.width,capture.height);
        canvas.getContext("2d").drawImage(capture,0,0);
        poster={width:capture.width,height:capture.height,bytes:canvas.toBuffer("image/png")};
      }
      annotate(overlay,plan,s,i,capture);
      const inputs=clip ? ["-i",clip,"-i",overlay,"-filter_complex",
        "[0:v]setpts=PTS-STARTPTS,scale=1776:784:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:158+(784-ih)/2,setsar=1[app];[app][1:v]overlay=0:0,fps=30[v]","-map","[v]"] :
        ["-loop","1","-framerate","30","-i",overlay,"-vf","format=yuv420p"];
      ffmpeg([...inputs,"-an","-sn","-map_metadata","-1","-t",String(s.seconds),"-c:v","libx264",
        "-threads","3","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",part]);
      parts.push("file '"+i+".mp4'");
    }
    check(poster,"Poster must select a scene by zero-based index");
    const list=path.join(tmp,"parts.txt"), video=path.join(dest,"demo.mp4");
    fs.writeFileSync(list,parts.join("\n")+"\n");
    ffmpeg(["-f","concat","-safe","1","-i",list,"-c","copy","-movflags","+faststart",video]);
    const probe=JSON.parse(execFileSync("ffprobe",["-v","error","-show_streams","-of","json",video]));
    const [v]=probe.streams;
    check(probe.streams.length===1 && v.codec_name==="h264" && v.width===width && v.height===height &&
      v.avg_frame_rate==="30/1" && Math.abs(Number(v.duration)-duration)<0.08,
      "Check video dimensions, duration and available clip lengths");
    await slide(plan,poster,path.join(dest,"executive-summary.pptx"));
    check(!fs.existsSync(out),"Destination already exists");
    fs.renameSync(dest,out);
  } finally {
    fs.rmSync(tmp,{recursive:true,force:true});
  }
}
build(...process.argv.slice(2)).catch(error=>{console.error(error.message);process.exitCode=1;});
