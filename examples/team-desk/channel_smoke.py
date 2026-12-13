"""Optional loopback test using a protocol simulator, never the user's gateway."""

import json
from pathlib import Path
import runpy
import threading
from unittest.mock import patch
import tempfile
import os
from websockets.sync.server import serve
from websockets.sync.client import connect

desk = runpy.run_path(
    str(
        Path(__file__).resolve().parents[2]
        / "plugins/pied-piper/skills/team-desk/scripts/desk.py"
    )
)
received = []


def handler(ws):
    assert ws.request.headers["Authorization"] == "Bearer fixture"
    for raw in ws:
        packet = json.loads(raw)
        assert packet["op"] == "channel" and packet["channel"] == "fixture-channel"
        request = packet["request"]
        received.append(request["op"])

        def send(**kwargs):
            ws.send(json.dumps({"id": packet["id"], **kwargs}))

        if request["op"] == "watch":
            send(
                event=dict(
                    kind="message",
                    entry=9,
                    text="/claim api:save.py",
                    author="Maya",
                    invoked=False,
                )
            )
            send(event=dict(kind="caption", text="Comparing edits"))
            send(event=dict(kind="live"))
        elif request["op"] == "info":
            send(
                ok=True,
                value={
                    "chats": [
                        {
                            "usage": {"totalTokens": 200, "cost": 0.01},
                            "context": {"used": 100, "window": 1000},
                        }
                    ]
                },
            )
        elif request["op"] == "say":
            assert request["text"] == "Reviewed by a human"
            send(ok=True, value={})
        else:
            raise AssertionError("Unexpected operation")


with tempfile.TemporaryDirectory() as folder, serve(handler, "127.0.0.1", 0) as server:
    port = server.socket.getsockname()[1]
    Path(folder, "host.token").write_text("fixture")
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def redirect(url, **kwargs):
        assert url == "ws://127.0.0.1:4140/ws"
        return connect(f"ws://127.0.0.1:{port}/ws", **kwargs)

    with patch.dict(os.environ, PIED_PIPER_GATEWAY_HOME=folder), patch(
        "websockets.sync.client.connect", side_effect=redirect
    ):
        a = desk["ChannelClient"]("fixture-channel")
        with a.socket() as ws:
            a.request(ws, 1, "watch", actions=True, captions=True)
            a.request(ws, 2, "info")
            for i in range(4):
                a.receive(json.loads(ws.recv(timeout=2)))
        state = a.snapshot()
        assert state["status"] == "Live" and state["caption"] == "Comparing edits"
        assert state["stats"][0]["usage"]["totalTokens"] == 200
        assert state["messages"][0]["actor"] == "Maya"
        inline = runpy.run_path(str(Path(desk["__file__"]).with_name("inline.py")))
        replay = inline["read_channel"](desk["ChannelClient"]("fixture-channel"))
        assert replay["status"] == "Live" and replay["messages"] == state["messages"]
        a.say("Reviewed by a human")
        assert received == ["watch", "info", "watch", "say"]
        a.reset()
        assert a.snapshot()["status"] == "Offline"
    server.shutdown()
print("Channel simulator passed. No live service contacted.")
