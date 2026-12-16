"""An isolated Space. Only authenticated ciphertext goes into the database and handoff files."""

import base64
import copy
import getpass
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager, ExitStack

try:
    from nacl import pwhash
    from nacl.exceptions import CryptoError
    from nacl.public import PrivateKey, PublicKey, SealedBox
    from nacl.secret import SecretBox
    from nacl.signing import SigningKey, VerifyKey
except ImportError:
    raise ValueError(
        "Install secure-requirements.txt in the Python environment running lab.py"
    ) from None

LIMIT = 2_000_000
LIFE = 900
FORMAT = "piper-space-1"


def require(ok, message="Invalid or untrusted update"):
    if not ok:
        raise ValueError(message)


def pack(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False,
        separators=(",", ":"),
    ).encode()


def encode(raw):
    return base64.urlsafe_b64encode(raw).decode()


def decode(text):
    require(isinstance(text, str) and 0 < len(text) <= LIMIT)
    raw = base64.b64decode(text, altchars=b"-_", validate=True)
    require(encode(raw) == text)
    return raw


def uid():
    return secrets.token_hex(16)


def valid_id(item):
    return isinstance(item, str) and bool(re.fullmatch("[a-f0-9]{32}", item))


def name_ok(name):
    return (
        isinstance(name, str)
        and 0 < len(name) <= 32
        and name.isprintable()
        and name.strip() == name
        and name.casefold() not in ("", "piper", "space")
    )


def unlock(folder, feature, method):
    """Choose the key source explicitly. No plaintext or alternate keyring fallback."""
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = folder / (hashlib.sha256(feature.encode()).hexdigest() + ".sqlite")
    exists = path.exists()
    if method == "keychain":
        try:
            import keyring

            backend = keyring.get_keyring()
        except Exception:
            raise ValueError(
                "Native keychain unavailable. Check secure-requirements.txt and your OS keychain."
            ) from None
        require(
            type(backend).__module__
            in (
                "keyring.backends.macOS",
                "keyring.backends.Windows",
                "keyring.backends.SecretService",
            ),
            "Native keychain unavailable. Configure the OS keychain or start a new passphrase vault.",
        )
        account = hashlib.sha256(str(path.resolve()).encode()).hexdigest()
        try:
            saved = backend.get_password("Pied Piper Spaces", account)
        except Exception:
            raise ValueError(
                "Could not read the OS keychain. Unlock it and try again."
            ) from None
        if not saved:
            require(
                not exists,
                "Missing keychain key. Restore it before opening this Space.",
            )
            saved = encode(secrets.token_bytes(32))
            try:
                backend.set_password("Pied Piper Spaces", account, saved)
            except Exception:
                raise ValueError(
                    "Could not store the key in the OS keychain."
                ) from None
        key = decode(saved)
    else:
        import sys

        require(
            sys.stdin.isatty(),
            "Unlock from an interactive terminal. Never paste the passphrase into an agent.",
        )
        phrase = getpass.getpass("Local vault passphrase: ")
        require(
            len(phrase) >= 16,
            "Use at least 16 characters, ideally a long random passphrase.",
        )
        if not exists:
            require(
                phrase == getpass.getpass("Confirm passphrase: "),
                "The passphrases differ",
            )
        salt = secrets.token_bytes(16)
        if exists:
            with sqlite3.connect(path) as db:
                salt = db.execute("SELECT salt FROM vault").fetchone()[0]
            require(salt is not None, "Use the original keychain")
        kdf = pwhash.argon2id
        key = kdf.kdf(
            32,
            phrase.encode(),
            salt,
            opslimit=kdf.OPSLIMIT_MODERATE,
            memlimit=kdf.MEMLIMIT_MODERATE,
        )
    return path, key, salt if method != "keychain" else None


class Vault:
    def __init__(self, path, key, feature, name, validate, salt=None):
        require(name_ok(name), "Choose a display name of up to 32 characters")
        self.path, self.box, self.feature, self.validate = (
            path,
            SecretBox(key),
            feature,
            validate,
        )
        self.lock = threading.RLock()
        self.live = None
        self.preview = None
        self.handoff = None
        self.publish_local = None
        self.pending = None
        self.online = None
        self.mode = "Offline"
        self.route = None
        self.typing = None
        with sqlite3.connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS vault (version INTEGER, salt BLOB, body BLOB)"
            )
            row = db.execute("SELECT version,body FROM vault").fetchone()
            if not row:
                self.version = 1
                self.data = dict(
                    format=FORMAT,
                    feature=feature,
                    name=name,
                    sign=encode(bytes(SigningKey.generate())),
                    tls=encode(bytes(SigningKey.generate())),
                    box=encode(bytes(PrivateKey.generate())),
                    peers={},
                    used={},
                    records={},
                    messages=[],
                    revision=0,
                    issued={},
                )
                db.execute(
                    "INSERT INTO vault VALUES (?,?,?)",
                    (1, salt, self.box.encrypt(pack(self.data))),
                )
            else:
                self.version, raw = row
                try:
                    self.data = json.loads(self.box.decrypt(raw))
                except CryptoError:
                    raise ValueError(
                        "Cannot unlock this Space. Check the key or restore a trusted backup."
                    ) from None
        require(
            self.data["format"] == FORMAT
            and self.data["feature"] == feature
            and self.data["name"] == name,
            "Use the original feature and display name for this vault",
        )
        self.sign = SigningKey(decode(self.data["sign"]))
        self.private = PrivateKey(decode(self.data["box"]))
        self.me = dict(
            name=name,
            tls=encode(bytes(SigningKey(decode(self.data["tls"])).verify_key)),
            sign=encode(bytes(self.sign.verify_key)),
            box=encode(bytes(self.private.public_key)),
        )
        self.id = hashlib.sha256(bytes(self.sign.verify_key)).hexdigest()[:32]

    @contextmanager
    def transaction(self):
        with self.lock:
            old = copy.deepcopy(self.data)
            try:
                yield
                if self.data != old:
                    blob = self.box.encrypt(pack(self.data))
                    with sqlite3.connect(self.path) as db:
                        count = db.execute(
                            "UPDATE vault SET body=?,version=version+1 WHERE version=?",
                            (blob, self.version),
                        ).rowcount
                        require(
                            count == 1,
                            "Space changed in another process. Reopen before editing.",
                        )
                    self.version += 1
            except Exception:
                self.data = old
                raise

    def signed(self, body):
        return bytes(self.sign.sign(pack(body)))

    def pairing(self, action, code=""):
        now = int(time.time())
        if action == "invite":
            nonce = uid()
            body = dict(
                format=FORMAT,
                kind="invite",
                nonce=nonce,
                until=now + LIFE,
                device=self.me,
            )
            self.pending = dict(invite=body, token=encode(self.signed(body)))
            return dict(token=self.pending["token"])
        if action in ("join", "reply"):
            require(len(code) <= 2048, "Invalid invitation")
            wire = decode(code.strip())
            body = json.loads(wire[64:])
            peer = body["device"]
            require(
                name_ok(peer["name"])
                and peer["sign"] != self.me["sign"]
                and peer["box"] != self.me["box"]
            )
            VerifyKey(decode(peer["sign"])).verify(wire)
            require(
                len(decode(peer["box"])) == 32
                and len(decode(peer["tls"])) == 32
                and peer["tls"] != self.me["tls"]
                and set(peer) == set(self.me)
            )
            require(
                body["format"] == FORMAT
                and valid_id(body["nonce"])
                and now < body["until"] <= now + LIFE,
                "Pairing code expired or invalid",
            )
            nonce = body["nonce"]
            require(nonce not in self.data["issued"], "Invitation already used")
            if action == "join":
                require(body["kind"] == "invite")
                invitation = body
                response = dict(
                    format=FORMAT,
                    kind="reply",
                    nonce=nonce,
                    until=body["until"],
                    device=self.me,
                    invitation=hashlib.sha256(wire).hexdigest(),
                )
                token = encode(self.signed(response))
            else:
                require(
                    self.pending and not self.pending.get("peer"),
                    "Create a fresh invitation",
                )
                invitation = self.pending["invite"]
                require(
                    body["kind"] == "reply"
                    and nonce == invitation["nonce"]
                    and body["until"] == invitation["until"]
                    and body["invitation"]
                    == hashlib.sha256(decode(self.pending["token"])).hexdigest()
                )
                response = body
                token = ""
            digest = (
                hashlib.sha256(pack([self.feature, invitation, response]))
                .hexdigest()
                .upper()
            )
            match = " ".join(digest[i : i + 4] for i in range(0, 16, 4))
            self.pending = dict(peer=peer, invite=invitation, match=match)
            return dict(match=match, name=peer["name"], token=token)
        require(
            action == "confirm"
            and self.pending
            and self.pending.get("match") == code
            and code,
            "Compare device codes first",
        )
        invitation = self.pending["invite"]
        nonce = invitation["nonce"]
        peer = self.pending["peer"]
        require(
            now < invitation["until"] and nonce not in self.data["issued"],
            "Invitation expired or used",
        )
        require(
            len(self.data["peers"]) < 16
            and all(
                r["sign"] != peer["sign"] and r["box"] != peer["box"]
                for r in self.data["peers"].values()
            ),
            "Already paired or device limit reached",
        )
        self.data["issued"][nonce] = True
        self.data["peers"][nonce] = peer
        self.pending = None
        return dict(id=nonce)

    def exported(self, peer, keys, live=False):
        require(peer in self.data["peers"], "Pair with this device first")
        records = self.data["records"]
        require(isinstance(keys, list) and len(keys) <= 500)
        rows = {}
        for k in keys:
            require(
                k in records and len(records[k]) == 1,
                "Resolve conflicting edits before sharing",
            )
            rows[k] = records[k][0]
        require(live or rows, "Select at least one card")
        packet = dict(
            format=FORMAT,
            feature=self.feature,
            id=uid(),
            target=peer,
            kind="live" if live else "file",
            rows=rows,
        )
        if live:
            packet["messages"] = self.live["outbox"]
            packet["typing"] = bool(self.typing and self.typing[1] > time.monotonic())
            packet["channel"] = self.typing[0] if self.typing else "general"
        key = PublicKey(decode(self.data["peers"][peer]["box"]))
        data = encode(SealedBox(key).encrypt(self.signed(packet)))
        require(len(data) < LIMIT, "Too large. Send a smaller selection.")
        return data

    def opened(self, wire, live=None):
        raw = SealedBox(self.private).decrypt(decode(wire.strip()))
        packet = json.loads(raw[64:])
        peer = packet["target"]
        require(peer in self.data["peers"], "Unpaired or revoked device")
        key = VerifyKey(decode(self.data["peers"][peer]["sign"]))
        key.verify(raw)
        require(
            packet["format"] == FORMAT
            and packet["feature"] == self.feature
            and packet["kind"] == ("live" if live else "file")
            and (not live or live == peer)
        )
        require(
            valid_id(packet["id"]) and packet["id"] not in self.data["used"],
            "Update already imported",
        )
        rows = packet["rows"]
        require(isinstance(rows, dict) and len(rows) <= 500)
        for k, r in rows.items():
            require(
                isinstance(k, str)
                and 0 < len(k) <= 80
                and k.isprintable()
                and set(r) == {"card", "clock"}
            )
            clock = r["clock"]
            require(
                isinstance(clock, dict)
                and 0 < len(clock) <= 64
                and all(
                    valid_id(a) and type(n) == int and 0 < n < 2**53
                    for a, n in clock.items()
                )
            )
            card = r["card"]
            if card is not None:
                require(card["id"] == k)
                self.validate([{**card, "parent": None}])
                require(
                    card["parent"] is None
                    or isinstance(card["parent"], str)
                    and len(card["parent"]) <= 80
                )
        return packet

    def cards(self):
        # Keep parents before children. A partial export may omit the parent.
        remaining = {
            k: row[0]["card"]
            for k, row in self.data["records"].items()
            if row[0]["card"]
        }
        result = []
        positions = set()
        while remaining:
            ready = sorted(
                k for k, c in remaining.items() if c["parent"] not in remaining
            )
            require(ready, "Circular card relationship")
            for k in ready:
                card = remaining.pop(k)
                if card["parent"] and not any(
                    c["id"] == card["parent"] for c in result
                ):
                    card = {**card, "parent": None}
                # Separate independently added cards without rewriting their original versions.
                while (card["x"], card["y"]) in positions:
                    card = {
                        **card,
                        "y": card["y"] + 200 if card["y"] < 49800 else -49800,
                    }
                positions.add((card["x"], card["y"]))
                result.append(card)
        self.validate(result)
        return result

    def change(self, k, card):
        records = self.data["records"]
        clock = {}
        for r in records.get(k, []):
            for who, n in r["clock"].items():
                clock[who] = max(clock.get(who, 0), n)
        clock[self.id] = clock.get(self.id, 0) + 1
        records[k] = [dict(card=card, clock=clock)]
        require(len(records) <= 500, "Space history full. Create a new Space.")
        self.data["revision"] += 1

    def merge(self, packet):
        records = self.data["records"]
        for k, new in packet["rows"].items():
            prior = records.get(k, [])

            def covers(a, b):
                return all(a["clock"].get(who, 0) >= v for who, v in b["clock"].items())

            # A peer may echo an observed version but cannot advance this device's clock.
            require(
                new["clock"].get(self.id, 0)
                <= max((r["clock"].get(self.id, 0) for r in prior), default=0)
            )
            if any(covers(r, new) for r in prior):
                continue
            kept = [r for r in prior if not covers(new, r)]
            require(len(kept) < 16, "Resolve concurrent versions first")
            records[k] = kept + [new]
            self.data["revision"] += 1
        require(len(records) <= 500)
        self.cards()
        if packet["kind"] == "file":
            self.data["used"][packet["id"]] = True

    def status(self):
        return dict(
            peers=[
                dict(id=k, name=p["name"], fingerprint=p["sign"][:10])
                for k, p in self.data["peers"].items()
            ],
            route=self.route,
            mode=self.mode,
            live=self.live["peer"] if self.live else None,
            revision=self.data["revision"],
            conflicts={
                k: [v["card"] for v in r]
                for k, r in self.data["records"].items()
                if len(r) > 1
            },
            cards={k: r[0]["card"] for k, r in self.data["records"].items()},
        )

    def desk_handoff(self, request):
        require(
            self.publish_local and not self.live, "Stop live sharing before a handoff."
        )
        if request["action"] == "previewDesk":
            self.handoff = None
            require(
                request["revision"] == self.data["revision"],
                "Cards changed. Review again.",
            )
            keys = request["keys"]
            require(
                isinstance(keys, list)
                and 1 <= len(keys) <= 20
                and len(keys) == len(set(keys)),
                "Select 1 to 20 cards.",
            )
            entries = []
            for key in keys:
                record = self.data["records"][key]
                require(len(record) == 1)
                card = record[0]["card"]
                require(card and card["kind"] in ("Decision", "Question", "Action"))
                text = ("AI suggestion · " if card["ai"] else "") + card["text"]
                entries.append(dict(kind=card["kind"], text=text))
            token = uid()
            self.handoff = (token, self.version, time.monotonic() + 120, entries)
            return dict(token=token, feature=self.feature, entries=entries)
        pending = self.handoff
        self.handoff = None
        require(
            pending
            and request.get("token") == pending[0]
            and request.get("consent") is True
            and pending[2] > time.monotonic()
            and self.version == pending[1],
            "Review this handoff again.",
        )
        with sqlite3.connect(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            require(
                db.execute("SELECT version FROM vault").fetchone()[0] == self.version,
                "Cards changed. Review again.",
            )
            return self.publish_local(self.feature, pending[3])

    def control(self, request):
        with self.transaction():
            action = request["action"]
            peer = request.get("peer")
            if action in ("previewDesk", "copyDesk"):
                return self.desk_handoff(request)
            if action == "status":
                return self.status()
            if action in ("invite", "reply", "join", "confirm"):
                return self.pairing(action, request.get("code", ""))
            if action == "revoke":
                require(peer in self.data["peers"])
                del self.data["peers"][peer]
                if self.live and self.live["peer"] == peer:
                    self.stop()
                self.preview = None
            elif action == "export":
                require(
                    request["revision"] == self.data["revision"],
                    "Cards changed. Review again.",
                )
                return dict(file=self.exported(peer, request["keys"]))
            elif action == "inspect":
                packet = self.opened(request["file"])
                self.preview = packet
                return dict(
                    id=packet["id"],
                    fingerprint=self.data["peers"][packet["target"]]["sign"][:10],
                    name=self.data["peers"][packet["target"]]["name"],
                    rows={k: r["card"] for k, r in packet["rows"].items()},
                )
            elif action == "apply":
                require(
                    self.preview
                    and self.preview["id"] == request["id"]
                    and self.preview["target"] in self.data["peers"]
                )
                self.merge(self.preview)
                self.preview = None
            elif action == "resolve":
                k = request["key"]
                require(
                    request["revision"] == self.data["revision"],
                    "Versions changed. Review again.",
                )
                choices = self.data["records"][k]
                require(len(choices) > 1 and 0 <= request["index"] < len(choices))
                self.change(k, choices[request["index"]]["card"])
                self.cards()
            elif action == "stop":
                self.stop()
            elif action == "start":
                require(
                    self.route
                    and peer in self.data["peers"]
                    and not self.live
                    and request["revision"] == self.data["revision"]
                    and not self.status()["conflicts"]
                )
                self.typing = None
                self.handoff = None
                self.live = dict(
                    peer=peer, outbox=[], since=time.monotonic(), session=uid()
                )
                self.mode = "Connecting"
            else:
                raise ValueError("Unknown action")
            return self.status()

    def stop(self):
        self.live = None
        self.online = None
        self.mode = "Offline"

    def sync(self, space, request):
        # The normal canvas editor remains the authority for local edits and chat.
        with self.transaction():
            space.cards = self.cards()
            space.messages = list(self.data["messages"])
            space.revision = self.data["revision"]
            before = {c["id"]: c for c in space.cards}
            request = dict(request, name=self.me["name"])
            session = self.live["session"] if self.live else ""
            if "message" in request:
                require(
                    (not self.live or self.online)
                    and request.get("session", "") == session,
                    "The audience changed. Review your message before sending.",
                )
            state = space.sync(request)
            state["session"] = session
            if "changes" in request and not state["conflict"]:
                after = {c["id"]: c for c in space.cards}
                for k in before.keys() | after.keys():
                    if before.get(k) != after.get(k):
                        require(
                            len(self.data["records"].get(k, [])) < 2,
                            "Resolve concurrent versions in Devices first.",
                        )
                        self.change(k, after.get(k))
            self.typing = (
                request.get("channel", "general"),
                time.monotonic() + 3 if request.get("typing") else 0,
            )
            if "message" in request:
                self.data["messages"] = space.messages
                msg = next(m for m in reversed(space.messages) if m["role"] == "human")
                msg["audience"] = "Only you"
                if self.live:
                    msg["audience"] = "Live with " + self.online["name"]
                    public = {key: msg[key] for key in ("id", "text", "channel")}
                    self.live["outbox"] = (self.live["outbox"] + [public])[-100:]
            state["revision"] = self.data["revision"]
            state["mode"] = self.mode
            state["conflicts"] = sum(len(r) > 1 for r in self.data["records"].values())
            if self.online:
                state["people"].append(self.online)
            return state

    def outgoing(self, session):
        with self.lock:
            require(self.live and self.live["session"] == session)
            keys = [k for k, v in self.data["records"].items() if len(v) == 1]
            return self.exported(self.live["peer"], keys, True).encode()

    def incoming(self, session, blob):
        with self.transaction():
            require(self.live and self.live["session"] == session)
            peer = self.live["peer"]
            packet = self.opened(blob.decode("ascii"), peer)
            self.merge(packet)
            name = self.data["peers"][peer]["name"]
            require(
                isinstance(packet["messages"], list) and len(packet["messages"]) <= 100
            )
            for m in packet["messages"]:
                require(
                    re.fullmatch("[a-f0-9]{20}", m["id"])
                    and m["channel"] in ("general", "implementation", "review")
                    and isinstance(m["text"], str)
                    and 0 < len(m["text"]) <= 1500
                )
                if m["id"] not in self.live.setdefault("seen", set()):
                    self.live["seen"].add(m["id"])
                    self.data["messages"].append(
                        dict(
                            id=m["id"],
                            text=m["text"],
                            role="human",
                            audience="Live",
                            name=name,
                            request=None,
                            channel=m["channel"],
                            time=int(time.time() * 1000),
                        )
                    )
            self.data["messages"] = self.data["messages"][-100:]
            require(packet["channel"] in ("general", "implementation", "review"))
            self.online = dict(
                name=name,
                channel=packet["channel"],
                typing=packet["typing"] is True,
                me=False,
            )
            self.mode = "Live · " + name
            self.live["since"] = time.monotonic()

    def configure(self, route):
        import ipaddress

        mode, local, remote, port = route
        require(
            mode in ("listen", "connect")
            and port.isdigit()
            and 1024 <= int(port) <= 65535,
            "Use listen or connect, a local and peer IP and an approved nonprivileged port",
        )
        ranges = [
            ipaddress.ip_network(n)
            for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")
        ]
        for ip in (local, remote):
            require(
                any(ipaddress.IPv4Address(ip) in subnet for subnet in ranges),
                "Use only approved private IPv4 endpoints",
            )
        require(
            local.startswith("127.") == remote.startswith("127."),
            "Both endpoints must be local or both private",
        )
        self.route = route

    def worker(self, shutdown):
        while not shutdown.wait(0.25):
            with self.lock:
                if not self.live:
                    continue
                session = self.live["session"]
                peer = self.data["peers"][self.live["peer"]]
            try:
                self.exchange(session, peer, shutdown)
            except Exception:
                with self.lock:
                    if self.live and self.live["session"] == session:
                        self.stop()
                        self.mode = "Offline · Direct connection failed"

    def exchange(self, session, peer, shutdown):
        import socket
        from OpenSSL import SSL

        mode, local, remote, port = self.route
        port = int(port)
        listening = mode == "listen"
        ctx = self.tls_context(peer)

        def active():
            return (
                not shutdown.is_set() and self.live and self.live["session"] == session
            )

        def alive():
            require(
                active()
                and time.monotonic() - self.live["since"] < (10 if self.online else 60)
            )

        with ExitStack() as sockets:
            if listening:
                endpoint = sockets.enter_context(
                    socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                )
                endpoint.settimeout(0.5)
                endpoint.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                endpoint.bind((local, port))
                endpoint.listen(1)
                while True:
                    alive()
                    try:
                        wire, addr = endpoint.accept()
                    except socket.timeout:
                        continue
                    if addr[0] == remote:
                        break
                    wire.close()
            else:
                while True:
                    alive()
                    wire = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    try:
                        wire.settimeout(2)
                        wire.bind((local, 0))
                        wire.connect((remote, port))
                        break
                    except (ConnectionRefusedError, socket.timeout):
                        wire.close()
                        shutdown.wait(0.5)
                    except OSError:
                        wire.close()
                        raise
            with wire:
                wire.setblocking(False)
                link = SSL.Connection(ctx, wire)
                if listening:
                    link.set_accept_state()
                else:
                    link.set_connect_state()

                def attempt(fn):
                    import select

                    while True:
                        alive()
                        try:
                            return fn()
                        except SSL.WantReadError:
                            select.select([wire], [], [], 0.2)
                        except SSL.WantWriteError:
                            select.select([], [wire], [], 0.2)

                def read(n):
                    buf = bytearray()
                    while len(buf) < n:
                        chunk = attempt(lambda: link.recv(n - len(buf)))
                        require(chunk)
                        buf.extend(chunk)
                    return bytes(buf)

                def send():
                    blob = self.outgoing(session)
                    out = len(blob).to_bytes(4, "big") + blob
                    while out:
                        out = out[attempt(lambda: link.send(out)) :]

                attempt(link.do_handshake)
                require(link.get_peer_certificate() is not None)
                while active():
                    if not listening:
                        send()
                    n = int.from_bytes(read(4), "big")
                    require(0 < n <= LIMIT)
                    self.incoming(session, read(n))
                    if listening:
                        send()
                    else:
                        shutdown.wait(0.8)

    def tls_context(self, peer):
        from OpenSSL import SSL
        from cryptography import x509
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from datetime import datetime, timedelta, timezone

        key = Ed25519PrivateKey.from_private_bytes(decode(self.data["tls"]))
        name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Piper device")])
        now = datetime.now(timezone.utc)
        cert = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=1))
            .sign(key, None)
        )
        pinned = decode(peer["tls"])

        def verify(conn, leaf, error, depth, ok):
            if depth != 0 or error not in (0, 18):
                return False
            try:
                return hmac.compare_digest(
                    leaf.to_cryptography().public_key().public_bytes_raw(), pinned
                )
            except (ValueError, AttributeError):
                return False

        ctx = SSL.Context(SSL.TLS_METHOD)
        ctx.set_min_proto_version(SSL.TLS1_3_VERSION)
        ctx.use_certificate(cert)
        ctx.use_privatekey(key)
        ctx.set_verify(SSL.VERIFY_PEER | SSL.VERIFY_FAIL_IF_NO_PEER_CERT, verify)
        return ctx
