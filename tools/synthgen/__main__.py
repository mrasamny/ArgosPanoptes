"""Usage: python -m synthgen [SEED] > synthetic.json (run from the tools directory)."""

import sys

from synthgen import generate

print(generate(int(sys.argv[1]) if len(sys.argv) > 1 else 1).to_json())
