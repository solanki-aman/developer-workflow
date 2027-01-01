import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const file = name => readFileSync(new URL("../plugins/pied-piper/skills/team-desk/"+name, import.meta.url), "utf8");
function segment(source, start, end) {
  const a = source.indexOf(start), b = source.indexOf(end,a);
  assert.ok(a >= 0 && b > a);
  return source.slice(a,b);
}

test("review filters by rating for this feature while keeping verification visible", () => {
  const state = {
    feature:"A", feedback:{rated:[{key:"a",feature:"A",outcome:"Useful",reason:"Relevant"},
                                 {key:"b",feature:"B"}]},
    report:{files:[],routes:[],similar:[],gaps:[],patterns:[],metrics:[],history:[],
            findings:[{key:"a",topic:"contract",text:"Earlier check",source:"API"},
                      {key:"b",topic:"tests",text:"Current check",source:"UI"}]}
  };
  const context = vm.createContext({state,esc:String,empty:String,render(){},
                                    document:{querySelector:()=>null}});
  vm.runInContext(segment(file("assets/desk.js"),"const button =","const stamp ="),context);
  vm.runInContext(file("assets/review.js"),context);
  assert.match(context.reviewLab(),/1 unrated finding/);
  context.customAction("reviewFilter","open");
  assert.doesNotMatch(context.reviewLab(),/Earlier check/);
  assert.match(context.reviewLab(),/Current check/);
  context.customAction("reviewFilter","rated");
  assert.doesNotMatch(context.reviewLab(),/Current check/);
  assert.match(context.reviewLab(),/Verification/);
});

test("each canvas starter opens the corresponding draft", () => {
  const html = file("lab/canvas.html");
  const buttons = [...html.matchAll(/data-first="(\w+)"/g)].map(m=>({dataset:{first:m[1]}}));
  const calls = [];
  vm.runInNewContext(segment(html,'document.querySelectorAll("[data-first]")','const reduceMotion'),
    {document:{querySelectorAll:()=>buttons},openNote:kind=>calls.push(kind),reveal(){},suggest(){}});
  buttons.forEach(b=>b.onclick());
  assert.deepEqual(calls,["Idea","Question","API"]);
});

test("space shortcuts cycle and respect an active draft", () => {
  const actions = ["Decision","Question","Action"].map(jump=>({dataset:{jump}}));
  const view = {querySelectorAll:()=>actions};
  const editor={hidden:true}, board={cards:[{kind:"Decision",id:1},{kind:"Decision",id:2}]};
  const sandbox = {$:()=>view,board,editor,selected:null,openView(){},fit(){},announce(){},
                   select(id){sandbox.selected=id}};
  vm.runInNewContext(segment(file("lab/space.js"),'const shortcuts = $("cardJump")','$("artifactCount").textContent'),sandbox);
  assert.equal(actions[1].hidden,true);
  for(const expected of [1,2,1]){ actions[0].onclick(); assert.equal(sandbox.selected,expected); }
  editor.hidden=false;
  actions[0].onclick();
  assert.equal(sandbox.selected,1);
});
