"""Exercise the optional encrypted Space with real keys and throwaway devices."""

import importlib.util
from pathlib import Path
import runpy
import secrets
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

scripts = (
    Path(__file__).resolve().parent / "plugins/pied-piper/skills/team-desk/scripts"
)
space = runpy.run_path(str(scripts / "space.py"))


def ctl(device, action, **kwargs):
    return device.control(dict(action=action, **kwargs))


def card(key, text):
    return dict(
        id=key,
        parent=None,
        kind="Decision",
        text=text,
        ai=False,
        source="Author",
        x=0,
        y=0,
    )


@unittest.skipUnless(
    importlib.util.find_spec("nacl") and importlib.util.find_spec("OpenSSL"),
    "Optional Space dependencies",
)
class SecureSpace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = runpy.run_path(str(scripts / "vault.py"))

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.key = secrets.token_bytes(32)
        self.a, self.b, self.c = [self.device(n) for n in ("Aman", "Maya", "Leo")]
        self.board = space["Space"](dict(title="DEV", cards=[]), None)

    def device(self, name, key=None, feature="DEV"):
        return self.v["Vault"](
            self.root / name, key or self.key, feature, name, space["validate"]
        )

    def pair(self):
        invite = ctl(self.a, "invite")["token"]
        join = ctl(self.b, "join", code=invite)
        reply = ctl(self.a, "reply", code=join["token"])
        self.assertEqual(reply["match"], join["match"])
        self.pair_id = ctl(self.a, "confirm", code=reply["match"])["id"]
        self.assertEqual(ctl(self.b, "confirm", code=join["match"])["id"], self.pair_id)
        return invite

    def edit(self, user, key, text):
        before = next((c for c in user.cards() if c["id"] == key), None)
        state = user.sync(
            self.board,
            dict(
                sid="local",
                changes=[
                    dict(id=key, before=before, after=card(key, text) if text else None)
                ],
            ),
        )
        self.assertFalse(state["conflict"])

    def export(self, user, *keys):
        return ctl(
            user,
            "export",
            peer=self.pair_id,
            keys=list(keys),
            revision=user.data["revision"],
        )["file"]

    def receive(self, user, wire):
        preview = ctl(user, "inspect", file=wire)
        return ctl(user, "apply", id=preview["id"])

    def test_pairing_is_bound_to_feature_and_device(self):
        invite = ctl(self.a, "invite")["token"]
        other = self.device("New", feature="DIFFERENT")
        reply = ctl(other, "join", code=invite)
        match = ctl(self.a, "reply", code=reply["token"])["match"]
        self.assertNotEqual(match, reply["match"])
        with self.assertRaises(ValueError):
            ctl(other, "confirm", code=match)
        self.assertEqual(ctl(other, "status")["peers"], [])

    def test_expiration_signature_and_reuse(self):
        code = ctl(self.a, "invite")["token"]
        with self.assertRaises(self.v["CryptoError"]):
            ctl(self.b, "join", code=("a" if code[0] != "a" else "b") + code[1:])
        with patch("time.time", return_value=time.time() + 901), self.assertRaises(
            ValueError
        ):
            ctl(self.b, "join", code=code)
        invite = self.pair()
        with self.assertRaises(ValueError):
            ctl(self.b, "join", code=invite)

    def test_signed_handoff_rejects_tamper_wrong_peer_and_replay(self):
        self.pair()
        self.edit(self.a, "one", "Private test data")
        self.edit(self.a, "two", "Unselected")
        self.a.sync(self.board, dict(sid="local", message="Private note"))
        wire = self.export(self.a, "one")
        self.assertNotIn(b"Private", self.v["decode"](wire))
        for device, payload in [
            (self.c, wire),
            (self.b, wire[:90] + ("A" if wire[90] != "A" else "B") + wire[91:]),
        ]:
            with self.assertRaises(self.v["CryptoError"]):
                ctl(device, "inspect", file=payload)
        self.assertEqual(list(ctl(self.b, "inspect", file=wire)["rows"]), ["one"])
        self.assertEqual(self.b.cards(), [])
        self.receive(self.b, wire)
        self.assertEqual([c["id"] for c in self.b.cards()], ["one"])
        self.assertFalse(self.b.data["messages"])
        with self.assertRaises(ValueError):
            self.receive(self.device("Maya"), wire)

    def test_revoke_cancels_preview(self):
        self.pair()
        self.edit(self.a, "one", "Decision")
        wire = self.export(self.a, "one")
        preview = ctl(self.b, "inspect", file=wire)
        ctl(self.b, "revoke", peer=self.pair_id)
        with self.assertRaises(ValueError):
            ctl(self.b, "apply", id=preview["id"])
        with self.assertRaises(ValueError):
            ctl(self.b, "inspect", file=wire)

    def test_concurrent_changes_and_deletion(self):
        self.pair()
        self.edit(self.a, "one", "original")
        old = self.export(self.a, "one")
        self.receive(self.b, self.export(self.a, "one"))
        self.edit(self.a, "one", "left")
        self.edit(self.b, "one", "right")
        self.edit(self.b, "new", "different")
        state = self.receive(self.a, self.export(self.b, "one", "new"))
        self.assertEqual(
            [c["text"] for c in state["conflicts"]["one"]], ["left", "right"]
        )
        self.assertEqual(len({c["y"] for c in self.a.cards()}), 2)
        with self.assertRaises(ValueError):
            self.export(self.a, "one")
        ctl(self.a, "resolve", key="one", index=1, revision=state["revision"])
        self.receive(self.b, self.export(self.a, "one"))
        self.assertEqual(self.a.cards(), self.b.cards())
        self.edit(self.a, "one", None)
        self.receive(self.b, self.export(self.a, "one"))
        self.receive(self.b, old)
        self.assertEqual([c["id"] for c in self.b.cards()], ["new"])

    def test_vault_storage_wrong_key_and_stale_writer(self):
        stale = self.device("Aman")
        self.edit(self.a, "one", "Sensitive test content")
        with self.assertRaises(ValueError):
            self.edit(stale, "two", "wrong writer")
        with self.assertRaises(ValueError):
            self.device("Aman", secrets.token_bytes(32))
        self.assertNotIn(b"Sensitive test content", self.a.path.read_bytes())
        self.assertEqual(self.device("Aman").cards(), self.a.cards())

    def test_no_route_no_model_no_stale_messages(self):
        self.pair()
        self.assertIsNone(self.a.route)
        with self.assertRaises(ValueError):
            ctl(self.a, "start", peer=self.pair_id, revision=0)
        for ip in ("0.0.0.0", "1.1.1.1", "example.org", "127.0.0.1", "::1"):
            with self.assertRaises(ValueError):
                self.a.configure(["listen", "10.1.2.3", ip, "9547"])
        for kw in (
            dict(origin="https://host"),
            dict(model="llama"),
            dict(shared=("file", "DEV")),
        ):
            with self.assertRaises(ValueError):
                space["server"]("", {}, vault=self.a, **kw)
        with self.assertRaises(ValueError):
            self.a.sync(self.board, dict(sid="a", message="Unsent", session="stale"))
        self.assertFalse(self.a.data["messages"])

    def test_no_peer_stops_offline(self):
        self.pair()
        self.a.configure(["connect", "127.0.0.1", "127.0.0.1", "9456"])
        ctl(self.a, "start", peer=self.pair_id, revision=0)
        self.a.live["since"] -= 61
        stop = threading.Event()
        worker = threading.Thread(target=self.a.worker, args=(stop,), daemon=True)
        worker.start()
        try:
            for _ in range(60):
                if not self.a.live:
                    break
                time.sleep(0.05)
            self.assertIsNone(self.a.live)
            self.assertTrue(self.a.mode.startswith("Offline"))
            self.a.sync(self.board, dict(sid="local", message="still private"))
            self.assertEqual(self.a.data["messages"][-1]["audience"], "Only you")
        finally:
            stop.set()
            worker.join(2)

    def test_handoff_requires_approval_and_fresh_preview(self):
        sent = []
        self.a.publish_local = lambda feature, entries: sent.append((feature, entries))
        self.edit(self.a, "one", "Approved")
        self.edit(self.a, "two", "Do not share")

        def preview():
            return ctl(
                self.a, "previewDesk", keys=["one"], revision=self.a.data["revision"]
            )["token"]

        token = preview()
        with self.assertRaises(ValueError):
            ctl(self.a, "copyDesk", token=token, consent=False)
        token = preview()
        self.edit(self.a, "one", "New version")
        with self.assertRaises(ValueError):
            ctl(self.a, "copyDesk", token=token, consent=True)
        self.assertFalse(sent)
        token = preview()
        ctl(self.a, "copyDesk", token=token, consent=True)
        self.assertEqual(sent, [("DEV", [{"kind": "Decision", "text": "New version"}])])
        with self.assertRaises(ValueError):
            ctl(self.a, "copyDesk", token=token, consent=True)

    def test_pinned_tls(self):
        self.direct(False)

    def test_incorrect_tls_key(self):
        self.direct(True)

    def direct(self, wrong):
        self.pair()
        self.edit(self.a, "one", "shared")
        self.a.sync(self.board, dict(sid="local", message="private"))
        if wrong:
            self.b.data["peers"][self.pair_id]["tls"] = self.c.me["tls"]
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = str(sock.getsockname()[1])
        stop = threading.Event()
        threads = []
        try:
            for user, role in [(self.b, "connect"), (self.a, "listen")]:
                user.configure([role, "127.0.0.1", "127.0.0.1", port])
                ctl(user, "start", peer=self.pair_id, revision=user.data["revision"])
                th = threading.Thread(target=user.worker, args=(stop,), daemon=True)
                threads.append(th)
                th.start()
                if role == "connect":
                    time.sleep(0.55)
            end = time.monotonic() + 6
            while time.monotonic() < end and self.b.mode == "Connecting":
                time.sleep(0.05)
            if wrong:
                self.assertIn("failed", self.b.mode)
                self.assertEqual(self.b.cards(), [])
            else:
                self.assertEqual(self.b.mode, "Live · Aman")
                self.assertEqual(self.b.cards(), self.a.cards())
                self.assertEqual(self.b.data["messages"], [])
                with self.assertRaises(ValueError):
                    self.a.sync(self.board, dict(sid="local", message="offline draft"))
                ctl(self.a, "revoke", peer=self.pair_id)
                self.assertIsNone(self.a.live)
        finally:
            stop.set()
            for th in threads:
                th.join(2)
