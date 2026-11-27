#!/usr/bin/env python3
"""Toyota Way Advisor local runtime (Python 3.10+, standard library only): the command-line entry point.

The code lives in the toyota_advisor package next to this file (core, port, adapters, cli).
"""
import os
import sys

# Installs may link the skill directory, so resolve this file before adding its directory to the path.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
sys.dont_write_bytecode = True  # never leave __pycache__ inside an installed skill directory

from toyota_advisor.cli.main import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
