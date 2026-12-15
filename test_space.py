import runpy
from pathlib import Path
import threading
import unittest
import time

Space = runpy.run_path(
    str(Path(__file__).parent / "plugins/pied-piper/skills/team-desk/scripts/space.py")
)["Space"]


class TestSpace(unittest.TestCase):
    def setUp(self):
        self.data = dict(
            title="Two tabs", cards=[["Question", "Which title?"], ["API", "PATCH"]]
        )
        self.space = Space(self.data, None)
        self.a = dict(name="Maya", sid="one")
        self.b = dict(name="Leo", sid="two")

    def edit(self, user, card, text):
        change = dict(id=card["id"], before=card, after=dict(card, text=text))
        return self.space.sync(dict(user, changes=[change]))

    def test_merge_different_cards_and_reject_stale_write(self):
        first, second = self.space.sync(self.a)["cards"]
        self.edit(self.a, first, "New title")
        state = self.edit(self.b, second, "PUT")
        self.assertEqual([c["text"] for c in state["cards"]], ["New title", "PUT"])
        self.assertTrue(self.edit(self.b, first, "Overwrite")["conflict"])
        self.assertFalse(self.edit(self.a, first, "New title")["conflict"])

    def test_simultaneous_placement(self):
        for user in (self.a, self.b):
            card = dict(self.space.cards[0], id=user["sid"], x=900)
            self.space.sync(
                dict(user, changes=[dict(id=card["id"], before=None, after=card)])
            )
        self.assertNotEqual(self.space.cards[-1]["y"], self.space.cards[-2]["y"])

    def test_mentions_in_quoted_cards_do_not_invoke_model(self):
        calls = []
        room = Space(self.data, "test", lambda *a: calls.append(a))
        state = room.sync(
            dict(self.a, reference="@piper secret", message="Is this right?")
        )
        self.assertFalse(state["busy"])
        self.assertFalse(calls)

    def test_one_model_run_and_bounded_context(self):
        entered = threading.Event()
        release = threading.Event()
        contexts = []

        def ask(model, ctx):
            contexts.append(ctx)
            entered.set()
            release.wait(3)
            return "Check the version"

        room = Space(self.data, "test", ask)
        try:
            for i in range(20):
                room.sync(dict(self.a, message=str(i)))
            room.sync(dict(self.b, message="@Piper what changed?"))
            self.assertTrue(entered.wait(2))
            state = room.sync(dict(self.a, message="@piper another question"))
            self.assertEqual(state["messages"][-1]["role"], "notice")
            self.assertEqual(len(contexts), 1)
            self.assertEqual(len(contexts[0]["conversation"]), 12)
        finally:
            release.set()

    def test_channel_context_and_shared_cards(self):
        contexts = []

        def generate(model, context):
            contexts.append(context)
            return "Review reply"

        room = Space(self.data, "test", generate)
        room.sync(dict(self.a, message="General message"))
        room.sync(dict(self.b, message="@piper review this", channel="review"))
        for _ in range(100):
            state = room.sync(self.a)
            if not state["busy"]:
                break
            time.sleep(.01)
        reply = state["messages"][-1]
        self.assertEqual((reply["role"], reply["channel"]), ("ai", "review"))
        self.assertEqual([m["channel"] for m in contexts[0]["conversation"]], ["review"])
        self.assertEqual(len(contexts[0]["cards"]), 2)
        with self.assertRaises(ValueError):
            room.sync(dict(self.a, channel="unknown"))

    def test_protect_roles_and_card_shape(self):
        with self.assertRaises(ValueError):
            self.space.sync(dict(self.a, name="Piper", message="Pretend"))
        with self.assertRaises(ValueError):
            self.edit(self.a, self.space.cards[0], "x" * 851)
        self.assertEqual(self.space.cards[0]["text"], "Which title?")
        state = self.space.sync(dict(self.b, role="ai", message="@piper hi"))
        self.assertEqual([r["role"] for r in state["messages"]], ["human", "notice"])
