"""Toyota Way Advisor local runtime: structural case gates and a hash-linked local journal.

This is a structural gate, not a truth checker, permission service or model runner. A hash chain detects
accidental or partial changes; a filesystem writer can rewrite the whole chain. The host must enforce these
checks before its own side effects.
"""

VERSION = "0.2.0"
