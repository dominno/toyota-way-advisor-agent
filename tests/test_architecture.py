"""The toyota_advisor package keeps its hexagonal layers: imports point inward (cli -> adapters -> port -> core),
CORE performs no I/O, there are no import cycles, modules and functions stay small, and the entry point is thin."""

import ast
import unittest

from support import PACKAGE, SCRIPT, SCRIPTS

ROOT = SCRIPTS / PACKAGE
LAYERS = ("core", "port", "adapters", "cli")
# Layer -> the layers it may import (the package root holds only VERSION).
ALLOWED = {
    "core": {"core"},
    "port": {"port", "core"},
    "adapters": {"adapters", "port", "core"},
    "cli": {"cli", "adapters", "port", "core"},
}
# CORE stays pure: no filesystem, process, network, clock or randomness.
CORE_FORBIDDEN_MODULES = {
    "os", "io", "pathlib", "shutil", "tempfile", "subprocess", "socket", "urllib", "http", "sys", "time",
    "uuid", "random", "multiprocessing", "asyncio", "threading",
}
CORE_FORBIDDEN_CALLS = {"open", "print", "input", "exec", "eval"}
MAX_MODULE_LINES = 300
MAX_FUNCTION_LINES = 40


def modules():
    """{dotted module name: path} for every .py file of the package."""
    found = {}
    for path in sorted(ROOT.rglob("*.py")):
        parts = path.relative_to(SCRIPTS).with_suffix("").parts
        if parts[-1] == "__init__":
            parts = parts[:-1]
        found[".".join(parts)] = path
    return found


def parse(path):
    return ast.parse(path.read_text(encoding="utf-8"))


def imports(name, path, known):
    """(line, imported module) for every import in a module; relative imports resolved, and a name imported
    from a package resolves to its submodule when one exists."""
    package = name if path.name == "__init__.py" else name.rsplit(".", 1)[0]
    for node in ast.walk(parse(path)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[:len(base) - node.level + 1]
                target = ".".join(base + ([node.module] if node.module else []))
            else:
                target = node.module
            for alias in node.names:
                submodule = target + "." + alias.name
                yield node.lineno, submodule if submodule in known else target


def layer(module):
    parts = module.split(".")
    if parts[0] != PACKAGE:
        return None
    return parts[1] if len(parts) > 1 and parts[1] in LAYERS else "root"


def internal_graph():
    known = modules()
    return known, {name: {(line, target) for line, target in imports(name, path, known) if target in known}
                   for name, path in known.items()}


class ArchitectureTests(unittest.TestCase):
    def test_every_module_belongs_to_a_layer(self):
        for name in modules():
            self.assertTrue(layer(name) in LAYERS or name == PACKAGE, name + " is outside core/port/adapters/cli")

    def test_imports_point_inward(self):
        known, graph = internal_graph()
        violations = []
        for name, edges in graph.items():
            source = layer(name)
            for line, target in sorted(edges):
                target_layer = layer(target)
                if source == "root" or target_layer == "root":
                    continue
                if target_layer not in ALLOWED[source]:
                    violations.append(f"{known[name].relative_to(SCRIPTS)}:{line} ({source}) imports {target}")
        self.assertEqual(violations, [])

    def test_root_package_holds_only_the_version(self):
        tree = parse(ROOT / "__init__.py")
        self.assertFalse([node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))])
        assigned = [target.id for node in tree.body if isinstance(node, ast.Assign) for target in node.targets]
        self.assertEqual(assigned, ["VERSION"])

    def test_core_performs_no_io(self):
        violations = []
        for name, path in modules().items():
            if layer(name) != "core":
                continue
            for node in ast.walk(parse(path)):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                    violations += [f"{path.name}:{node.lineno} imports {module}" for module in names
                                   if module.split(".")[0] in CORE_FORBIDDEN_MODULES]
                elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                      and node.func.id in CORE_FORBIDDEN_CALLS):
                    violations.append(f"{path.name}:{node.lineno} calls {node.func.id}()")
        self.assertEqual(violations, [])

    def test_no_import_cycles(self):
        _, graph = internal_graph()
        edges = {name: sorted({target for _, target in targets}) for name, targets in graph.items()}
        done, cycles = set(), []

        def visit(name, stack):
            if name in stack:
                cycles.append(" -> ".join(stack[stack.index(name):] + [name]))
                return
            if name in done:
                return
            for target in edges.get(name, ()):
                visit(target, stack + [name])
            done.add(name)

        for name in sorted(edges):
            visit(name, [])
        self.assertEqual(cycles, [])

    def test_modules_and_functions_stay_small(self):
        too_long = []
        for path in [SCRIPT] + sorted(ROOT.rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            if len(text.splitlines()) > MAX_MODULE_LINES:
                too_long.append(f"{path.relative_to(SCRIPTS)}: more than {MAX_MODULE_LINES} lines")
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    length = node.end_lineno - node.lineno + 1
                    if length > MAX_FUNCTION_LINES:
                        too_long.append(f"{path.relative_to(SCRIPTS)}:{node.lineno} {node.name}(): {length} lines")
        self.assertEqual(too_long, [])

    def test_entry_point_is_thin(self):
        tree = parse(SCRIPT)
        self.assertFalse([node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))])
        self.assertEqual({node.module for node in tree.body if isinstance(node, ast.ImportFrom)},
                         {PACKAGE + ".cli.main"})

    def test_package_parses_as_python_3_10(self):
        for path in [SCRIPT] + sorted(ROOT.rglob("*.py")):
            ast.parse(path.read_text(encoding="utf-8"), feature_version=(3, 10))


if __name__ == "__main__":
    unittest.main()
