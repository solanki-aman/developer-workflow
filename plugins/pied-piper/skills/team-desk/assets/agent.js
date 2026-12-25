(()=>{
  const get=id=>document.getElementById(id);
  const panel=get("agentDesk"), trigger=get("privateAgent"), pair=get("agentPair"), form=get("agentForm");
  const key=get("agentKey"), agent=get("agentChoice"), mode=get("agentMode"), model=get("agentModel");
  const status=get("agentStatus"), answer=get("agentAnswer"), stop=get("agentStop"), copy=get("agentCopy");
  const resume=get("agentResume"), input=get("agentInput");
  let password="", catalog={}, job=null, busy=false, last="";
  const scope=()=>JSON.stringify([agent.value,mode.value,model.value]);
  function message(s){status.textContent=s}
  async function call(action,data={}){
    const r=await fetch("/agent/"+action,{method:"POST",headers:{"Content-Type":"application/json","X-Piper-Local":password,...(trigger?{"X-Space":location.hash.slice(1)}:{})},
      body:JSON.stringify(data),signal:AbortSignal.timeout(25000)});
    if(!r.ok)throw Error("Request rejected. Check the local code, policy and agent availability.");
    return r.json();
  }
  function controls(){
    const info=catalog[agent.value];
    for(const el of [agent,mode,model,input,get("agentClear")])el.disabled=busy;
    get("agentRun").disabled=busy||!info?.installed||info.ask===false||!mode.value;
    stop.disabled=!busy||!job;
    resume.disabled=busy||scope()!==last;
    if(!busy&&scope()!==last)resume.checked=false;
  }
  function options(){
    const info=catalog[agent.value];
    mode.replaceChildren(...info.modes.map(m=>new Option(m,m)));
    model.replaceChildren(new Option("CLI default",""),...info.models.map(m=>new Option(m,m)));
    get("agentInfo").textContent=info.installed?info.transport+" · "+info.auth+
      (info.ask===false?" · Requires Cursor Ask mode":""):"CLI not found";
    controls();
  }
  agent.onchange=options;
  mode.onchange=model.onchange=controls;
  if(trigger){
    trigger.hidden=location.hostname!=="127.0.0.1";
    trigger.onclick=()=>panel.showModal();
    get("closeAgent").onclick=()=>panel.close();
  }else{
    get("closeAgent").hidden=true;
    panel.show();
  }
  panel.addEventListener("keydown",e=>e.stopPropagation());
  pair.onsubmit=async e=>{
    e.preventDefault();
    password=key.value.trim();key.value="";
    pair.querySelector("button").disabled=true;
    message("Checking approved CLIs…");
    try{
      catalog=await call("list");
      const names=Object.keys(catalog).sort((a,b)=>Number(catalog[b].installed)-Number(catalog[a].installed));
      if(!names.length){message("No standalone agents enabled by policy.");return}
      agent.replaceChildren(...names.map(name=>new Option(name+(catalog[name].installed?"":" · missing"),name)));
      form.hidden=false;pair.hidden=true;options();
      message("Task choices guide the answer. They do not grant workspace permissions.");
    }catch(err){message(err.message)}
    finally{pair.querySelector("button").disabled=false}
  };
  form.onsubmit=async e=>{
    e.preventDefault();
    if(busy||!input.value.trim())return;
    const data={agent:agent.value,mode:mode.value,model:model.value,prompt:input.value,resume:resume.checked};
    last="";busy=true;answer.textContent="";copy.hidden=true;controls();message("Starting…");
    try{
      job=(await call("start",data)).id;controls();
      let cursor=0;
      for(;;){
        const frame=await call("events",{id:job,cursor});
        for(const event of frame.events){
          cursor++;
          if(event.type==="delta")answer.textContent+=event.text;
          else if(event.type==="answer")answer.textContent=event.text;
          else if(event.type==="completed"){last=scope();copy.hidden=false;message("Complete · Review before sharing.")}
          else message(event.type==="started"?"Working…":event.text||event.type);
        }
        if(frame.done)break;
        await new Promise(resolve=>setTimeout(resolve,240));
      }
    }catch(err){
      if(job)await call("cancel",{id:job}).catch(()=>{});
      message(err.message);
    }finally{job=null;busy=false;resume.checked=false;controls()}
  };
  stop.onclick=async()=>{try{await call("cancel",{id:job});message("Stopping…")}catch(err){message(err.message)}};
  get("agentClear").onclick=async()=>{
    try{await call("clear");last="";input.value=answer.textContent="";copy.hidden=true;controls();message("Local context cleared.")}
    catch(err){message(err.message)}
  };
  copy.onclick=async()=>{
    try{await navigator.clipboard.writeText(answer.textContent);message("Copied. Review before pasting.")}
    catch{message("Select the answer to copy it.")}
  };
})();
