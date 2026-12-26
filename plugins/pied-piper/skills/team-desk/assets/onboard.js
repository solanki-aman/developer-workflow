"use strict";
const $ = q => document.querySelector(q);
const token = location.hash.slice(1);
const content = $("#content"), next = $("#next"), back = $("#back"), error = $("#error");
let state, optIn = false, page = 0;
for (let i=0; i<33; i++) {
  const line = document.createElementNS("http://www.w3.org/2000/svg","path");
  line.setAttribute("d",`M-5 ${140+i*2.7} C105 ${-140+i*10},210 ${370-i*6},355 ${34+i*4.9}`);
  line.setAttribute("opacity",.3 + i*.014);
  $("#wave").append(line);
}
function add(parent, tag, text) {
  const el = document.createElement(tag);
  el.textContent = text || "";
  parent.append(el);
  return el;
}
async function request(path, body) {
  const response = await fetch(path,{method:"POST",headers:{"X-Piper":token,"Content-Type":"application/json"},
                                    body:JSON.stringify(body),signal:AbortSignal.timeout(20000)});
  if (!response.ok) throw Error();
  return response.json();
}
function heading(n, title, intro) {
  page = n;
  content.replaceChildren();
  error.hidden = true;
  $("#step").textContent = "Step " + (n+1) + " of 3";
  $("h1").textContent = title;
  $("h1").focus();
  $("#intro").textContent = intro;
  document.querySelectorAll("ol li").forEach((item,i)=>{
    item.classList.toggle("done",i<n);
    item.querySelector("b").textContent = i<n ? "✓" : i+1;
    if (n===i) item.setAttribute("aria-current","step");
    else item.removeAttribute("aria-current");
  });
  back.hidden = n!==1;
  next.hidden = false;
  next.textContent = ["Review settings →",state.demo?"Finish preview":"Save settings", "Copy starter prompt"][n];
}
function rows(values) {
  const list = add(content,"dl");
  for (const [name,value] of values) {
    if (!value) continue;
    const row = add(list,"div");
    row.className = "row";
    add(row,"dt",name);
    add(row,"dd",value);
  }
}
function workspace() {
  const t = state.plan.team;
  $("#demo").hidden = !state.demo && !t.managed;
  $("#demo").textContent = t.managed ? "Managed by your organization" : "Sample · no changes";
  heading(0,t.team,"Confirm your workspace. You’ll review the rules before saving.");
  const labels = {claude:"Claude Code",cursor:"Cursor",codex:"Codex"};
  rows([["Organization",t.enterprise],["Project",state.project?.split(/[\\/]/).pop() || "Team settings only"],
        ["Allowed tools",t.policy?.assistants.map(a=>labels[a]).join(" · ")],
        ["Private agent tasks",t.policy ? Object.entries(t.policy.agent_access || {}).map(
          ([id,modes])=>(labels[id] || "ACP")+" · "+modes.join(", ")).join(" / ") || "Disabled for this team" : ""],
        ["Repositories",(t.repositories || []).slice(0,3).join(" · ") + (t.repositories?.length>3?" …":"") || ""]]);
  if(t.repositories?.length>3){
    const more=add(content,"details");
    add(more,"summary","View all "+t.repositories.length+" repository entries");
    const list=add(more,"ul");
    for(const item of t.repositories)add(list,"li",item);
  }
  if (state.previous && state.previous!==t.team)
    add(content,"p","This replaces the active team, "+state.previous+". Use a separate Piper home to keep both.").className="warning";
  if (state.coaching) {
    const label = add(content,"label");
    const box = add(label,"input");
    box.type="checkbox";
    box.checked=optIn;
    box.onchange=()=>{optIn=box.checked;};
    const group = add(label,"span");
    add(group,"strong","Personalize coaching with my Git history");
    add(group,"small","Piper checks up to 24 of your commits locally. Your assistant receives a summary. Leave unchecked to keep your current preference.");
  } else add(content,"small","To opt into personal coaching, open setup with a Git project and a configured author email.");
}
function review() {
  const t=state.plan.team;
  heading(1,"Review your settings","These settings stay on this device. Check the sources and team guidance before continuing.");
  const group=(title,items,open=false)=>{
    if (!items?.length) return;
    const d=add(content,"details");
    d.open=open;
    add(d,"summary",title+" ("+items.length+")");
    const list=add(d,"ul");
    for (const value of items) add(list,"li",value);
  };
  group("Configuration sources",[...new Set([state.source,state.policySource,state.project].filter(Boolean))],true);
  group("Required",t.required,true);
  for(const [label,pack] of [["Enterprise",t.policy?.design],["Team",t.design]]) {
    if(pack) group(label+" design files",Object.keys(pack));
  }
  const media=new Map();
  for(const [label,pack] of [["Enterprise",t.policy?.design],["Team",t.design]]){
    const css=(pack?.["tokens.css"]||"").replace(/\/\*[\s\S]*?\*\//g,"");
    for(const [,key,value] of css.matchAll(/--media-([\w-]+)\s*:\s*([^;{}]*)/g)){
      if(!media.has(key))media.set(key,key+" · "+value.trim()+" ("+label+")");
    }
  }
  group("PPT Master · slides and demos",[...media.values(),...(media.size<4?["Brand setup incomplete"]:[])]);
  group("Questions Piper may ask",t.policy?.challenge);
  group("Recommendations",t.guidance);
  group("Project guidance",state.plan.project.guidance);
  group("Repositories and dependencies",t.repositories);
  group("AI teammates",t.incubator?.map(m=>m.name+" — "+m.instructions));
  const exact=add(content,"details");
  add(exact,"summary","Full configuration");
  add(exact,"pre",JSON.stringify(state.plan,null,2));
  add(content,"small",optIn?"Enable personal coaching for this project.":"Personal coaching preferences will stay unchanged.");
}
function finish(result) {
  heading(2,result.demo?"Preview complete":"You’re ready to start",result.demo?"Nothing was saved. Use your team’s trusted configuration to join.":"Open your coding assistant in your project and start with a concrete change.");
  rows([["Team",state.plan.team.team],["Git coaching",result.demo?"Simulated":result.enabled?"Enabled":"Unchanged"]]);
  if (result.warning) add(content,"p",result.warning).className="warning";
  const prompt="Piper, use my team guidance. Trace the callers for my next change and help me test one failure case.";
  add(content,"blockquote",prompt);
  add(content,"small","You can close this tab. Setup has finished.");
  next.onclick=async()=>{
    try { await navigator.clipboard.writeText(prompt); next.textContent="Copied ✓"; }
    catch { next.textContent="Select the prompt above"; }
  };
}
back.onclick=workspace;
next.onclick=async()=>{
  if (!page) return review();
  next.disabled=back.disabled=true;
  try { finish(await request("/apply",{approval:state.plan.approval,coach:optIn})); }
  catch {
    error.hidden=false;
    error.textContent="Couldn’t confirm the save. Check your current team settings, then reopen setup to review the latest configuration.";
    next.hidden=back.hidden=true;
  } finally { next.disabled=back.disabled=false; }
};
request("/preview",{}).then(data=>{state=data;workspace();}).catch(()=>{
  $("h1").textContent="Setup link unavailable";
  $("#intro").textContent="Open a fresh private link from Piper on this device.";
  $("#step").textContent="Session closed";
});
