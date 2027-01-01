#!/usr/bin/env bash
# Every check a change must pass. Pull requests and releases both run this.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m unittest -q
python3 -m unittest discover -s checks -q
python3 -m unittest discover -s examples/conflict -q
python3 -m unittest discover -s tests -q
node --test tests/*.mjs
python3 tests/planted_bugs.py
