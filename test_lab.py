import json
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

scripts = Path(__file__).parent / "plugins/pied-piper/skills/team-desk/scripts"
assistant = runpy.run_path(str(scripts / "assistant.py"))


class CanvasSuggestions(unittest.TestCase):
    def test_reject_untrusted_labels_and_invalid_suggestions(self):
        for row in [
            dict(kind="Text", text="Test", ai=False),
            dict(kind="Author", text="Test"),
            dict(kind="Comment", text="a\nb"),
            dict(kind="Idea", text="a" * 241),
        ]:
            with self.assertRaises(ValueError):
                assistant["suggestions"]([row], [])

    @patch("http.client.HTTPConnection")
    def test_model_output_uses_only_known_components(self, connection):
        conn = connection.return_value
        good = dict(kind="Component", text="ResultCard")
        items = [dict(kind="Component", text="Invented"), good]
        reply = conn.getresponse.return_value
        reply.status = 200
        reply.read.return_value = json.dumps(
            {"message": {"content": json.dumps({"items": items})}}
        ).encode()
        context = dict(kind="Component", draft="Res", selected="", cards=[])
        self.assertEqual(assistant["generate"](context, "demo", ["ResultCard"]), [good])
        connection.assert_called_once_with("127.0.0.1", 11434, timeout=18)
        self.assertEqual(conn.request.call_args.args[:2], ("POST", "/api/chat"))
        body = json.loads(conn.request.call_args.args[2])
        self.assertEqual(json.loads(body["messages"][1]["content"])["board"], context)

    def test_starters_are_valid(self):
        rows = json.loads((scripts.parent / "lab/starters.json").read_text())
        self.assertTrue(assistant["suggestions"](rows, []))
