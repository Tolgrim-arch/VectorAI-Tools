"""Allow running VectorAI-Tools via `python -m vectorai`."""

import sys

from vectorai.cli.main import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
