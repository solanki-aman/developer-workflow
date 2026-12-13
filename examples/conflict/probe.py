"""Demonstrate a possible client behavior. No real SDK is involved."""

from canvas import DRAFT, initial, patch, request

row = initial()
edit = request(7)
status, body = patch(row, edit)
assert status == 412 and row == initial()
print("Stale save rejected. Saved title remains", row)

status, body = patch(row, edit)
assert status == 412 and row == initial()
print("An identical retry was also rejected. Saved title remains", row)

# Simulate a client substituting the current version without asking the user.
edit["headers"]["If-Match"] = f'"{body["current_version"]}"'
status, body = patch(row, edit)
assert status == 200 and row == {"version": 9, "title": DRAFT}
print("A retry with the newer version replaced the teammate's title.", row)
print("Check real clients for this behavior before drawing a conclusion.")
