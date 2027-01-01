"""Scripted local CLI peers. No model request or credentials needed."""
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]/"plugins/pied-piper/skills/team-desk"
api = runpy.run_path(str(ROOT/"scripts/agents.py"))
server = runpy.run_path(str(ROOT/"scripts/space.py"))["server"]
FAKE = r'''
import json,sys,time
from pathlib import Path
name=Path(sys.argv[0]).name
def emit(**event):
    print(json.dumps(event),flush=True)
def answer(prompt):
    if "WAITFOREVER" in prompt:
        time.sleep(30)
    return "continued" if '"previous": [{' in prompt else "first"
if sys.argv[1:] in (["auth","status"],["login","status"],["status"]):
    print("Logged in as user@example.invalid")
elif "models" in sys.argv:
    print('{"models":[{"slug":"sample-model"}]}')
elif "--help" in sys.argv:
    print("--mode ask")
elif name in ("claude","cursor"):
    assert "--force" not in sys.argv and "--trust" not in sys.argv
    if name=="claude": assert "--bare" in sys.argv and "--tools" in sys.argv
    else: assert sys.argv[sys.argv.index("--mode")+1]=="ask"
    msg=answer(sys.stdin.read())
    emit(type="stream_event",event=dict(delta=dict(type="thinking_delta",text="excluded")))
    emit(type="assistant",message=dict(content=[dict(type="text",text=msg)]))
    emit(type="result",result=msg)
else:
    for line in sys.stdin:
        req=json.loads(line)
        method=req.get("method")
        params=req.get("params")
        if method=="initialize":
            emit(id=req["id"],result={})
        elif method=="thread/start":
            assert params["sandbox"]=="read-only" and params["ephemeral"]
            emit(id=req["id"],result={"thread":{"id":"t1"}})
        elif method=="turn/start":
            emit(id=req["id"],result={"turn":{"id":"r"}})
            msg=answer(params["input"][0]["text"])
            emit(method="item/agentMessage/delta",params=dict(itemId="a",delta=msg))
            emit(method="item/completed",params=dict(item=dict(type="agentMessage",text=msg,id="a")))
            emit(method="turn/completed",params={"turn":{"id":"r","status":"completed"}})
        elif method=="session/new":
            assert params["mcpServers"]==[]
            emit(id=req["id"],result={"sessionId":"s"})
        elif method=="session/prompt":
            original=req["id"]
            msg=answer(params["prompt"][0]["text"])
            emit(id=77,method="session/request_permission",params={})
        elif req.get("id")==77:
            assert req["result"]["outcome"]["outcome"]=="cancelled"
            emit(method="session/update",params=dict(update=dict(sessionUpdate="agent_message_chunk",
                 content=dict(type="text",text=msg))))
            emit(id=original,result=dict(stopReason="end_turn"))
'''


@unittest.skipUnless(os.name=="posix","Executable test fixtures require POSIX")
class Agents(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        paths={}
        for key in api["DEFS"]:
            p=self.root/key
            p.write_text("#!"+sys.executable+"\n"+FAKE)
            p.chmod(0o700)
            paths[key]=str(p)
        self.runtime=api["Runtime"](self.root,"tester",self.root/"acp")
        self.runtime.paths=paths
        self.addCleanup(self.runtime.close)

    def wait(self,job):
        started=time.monotonic()
        while time.monotonic()-started<5:
            result=self.runtime.request("events",dict(**job,cursor=0))
            if result["done"]:
                return result["events"]
            time.sleep(.02)
        self.fail("Agent timeout")

    def test_adapters(self):
        catalog=self.runtime.inspect()
        self.assertNotIn("user@example",str(catalog))
        self.assertEqual(catalog["codex"]["models"],["sample-model"])
        for name in catalog:
            with self.subTest(name=name):
                request=dict(agent=name,mode="review",prompt="hello")
                events=self.wait(self.runtime.start(request))
                self.assertEqual(events[-1]["type"],"completed",events)
                self.assertEqual([x["text"] for x in events if x["type"]=="delta"],["first"])
                self.assertNotIn("excluded",str(events))
                events=self.wait(self.runtime.start(dict(request,resume=True)))
                self.assertIn("continued",str(events))
                with self.assertRaises(ValueError):
                    self.runtime.start(dict(request,mode="ship",resume=True))
                self.runtime.request("clear",{})
                self.assertEqual(self.runtime.history,[])

    def test_cancel_and_reject_unknown_model(self):
        self.runtime.inspect()
        d=dict(agent="codex",mode="discuss",prompt="WAITFOREVER")
        with self.assertRaises(ValueError):
            self.runtime.start(dict(d,model="unlisted"))
        job=self.runtime.start(d)
        time.sleep(.2)
        with self.assertRaises(ValueError):
            self.runtime.start(d)
        self.runtime.request("cancel",job)
        self.assertEqual(self.wait(job)[-1]["type"],"cancelled")

    def test_enterprise_config(self):
        validate=api["TEAM"]["validate_org"]
        base=dict(organization="Example",assistants=["codex"],challenge=[],recommend=[],required=[])
        self.assertEqual(validate(base).get("agent_access",{}),{})
        validate(dict(base,agent_access={"codex":["review"],"acp":["discuss"]}))
        for invalid in [{"cursor":["review"]},{"codex":["execute"]},{"codex":[]},{"unknown":["ship"]}]:
            with self.assertRaises(ValueError):
                validate(dict(base,agent_access=invalid))

    def test_policy_rechecked(self):
        ctx=dict(enterprise="Example",agent_access={"claude":["review"]})
        with patch.dict(api["TEAM"], load=lambda *a:dict(context=ctx,digest="1")):
            self.assertEqual(list(self.runtime.inspect()),["claude"])
            with self.assertRaises(ValueError):
                self.runtime.start(dict(agent="claude",mode="ship",prompt="test"))
            ctx["agent_access"]={}
            with self.assertRaises(ValueError):
                self.runtime.start(dict(agent="claude",mode="review",prompt="test"))
            ctx["management"]="review required"
            with self.assertRaises(ValueError):
                self.runtime.inspect()

    def test_room_invitation_cannot_authorize_a_run(self):
        room=dict(title="Example",cards=[])
        with self.assertRaises(ValueError):
            server("page",room,origin="https://example.invalid",runtime=self.runtime)
        http,url=server("page",room,runtime=self.runtime)
        threading.Thread(target=http.serve_forever,daemon=True).start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        origin,key=url.split("/#")
        def call(route,code,body):
            req=Request(origin+"/"+route,json.dumps(body).encode(),
                        {"Origin":origin,"X-Space":key,"X-Piper-Local":code})
            with urlopen(req,timeout=6) as r:
                return json.load(r)
        for verb in ["list","start","events","cancel","clear"]:
            with self.assertRaises(HTTPError) as err:
                call("agent/"+verb,key,{})
            self.assertEqual(err.exception.code,403)
        token=self.runtime.secret
        self.assertIn("claude",call("agent/list",token,{}))
        job=call("agent/start",token,dict(agent="claude",mode="review",prompt="private text"))
        self.assertEqual(self.wait(job)[-1]["type"],"completed")
        state=call("sync","",dict(sid="guest",name="Guest",message="@piper please run"))
        self.assertNotIn("private text",str(state))
        self.assertNotIn(token,str(state))
        self.assertEqual(len(self.runtime.history),1)

    def test_foreign_page_cannot_reach_the_agent(self):
        host="127.0.0.1:4567"
        def call(**changes):
            body=b"{}"
            headers={"Host":host,"Origin":"http://"+host,"X-Piper-Local":self.runtime.secret,
                     "Content-Length":str(len(body)),**changes}
            headers={k:v for k,v in headers.items() if v is not None}
            sent=[]
            handler=SimpleNamespace(headers=headers,path="/agent/list",rfile=io.BytesIO(body),
                                    connection=SimpleNamespace(settimeout=lambda n:None),
                                    reply=lambda code,*rest:sent.append(code))
            api["private_request"](handler,self.runtime,host)
            return sent
        self.assertEqual(call(),[200])
        self.assertEqual(call(Origin="https://example.invalid"),[403])
        self.assertEqual(call(Origin=None),[403])
        self.assertEqual(call(Host="example.invalid"),[403])

    def test_embedded_panel(self):
        lab=runpy.run_path(str(ROOT/"scripts/lab.py"))
        page=(ROOT/"lab/canvas.html").read_text().replace("<!--space-html-->",(ROOT/"lab/space.html").read_text())
        result=lab["add_agent_panel"](page)
        self.assertEqual(result.count('id="privateAgent"'),1)
        self.assertIn("X-Piper-Local",result)
        self.assertIn("X-Space",result)
        self.assertNotIn(self.runtime.secret,result)
