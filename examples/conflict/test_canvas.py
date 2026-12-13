import unittest
from canvas import run, initial, DRAFT, patch, request


class CanvasTest(unittest.TestCase):
    def test_before_reproduces_lost_update(self):
        r = run(7, False)
        self.assertEqual(
            (r["status"], r["stored"]), (200, {"version": 9, "title": DRAFT})
        )

    def test_current_version_succeeds(self):
        r = run(8, True)
        self.assertEqual(
            (r["status"], r["response"]), (200, {"version": 9, "title": DRAFT})
        )
        self.assertEqual(r["stored"], r["response"])

    def test_stale_version_preserves_stored_title_and_draft(self):
        r = run(7, True)
        self.assertEqual(
            (r["status"], r["response"]),
            (412, {"error": "version_conflict", "current_version": 8}),
        )
        self.assertEqual(
            (r["stored"], r["draft"], r["banner"]),
            (initial(), DRAFT, "Version conflict"),
        )

    def test_replaying_a_write_does_not_increment_twice(self):
        row = initial()
        self.assertEqual(patch(row, request(8))[0], 200)
        self.assertEqual(patch(row, request(8))[0], 412)
        self.assertEqual(row["version"], 9)
