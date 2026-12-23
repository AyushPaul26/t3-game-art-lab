"""CLI stdout must survive an ANSI code page (Windows cp1252 pipes).

A CLI must handle non-ASCII paths and text in a captured stdout pipe.
"""
from __future__ import annotations

import ast
from pathlib import Path
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent

def ascii_constant(node):
    return isinstance(node, ast.Constant) and (not isinstance(node.value, str) or node.value.isascii())


def safe(node):
    """Only forms that cannot produce a character outside ASCII."""
    if ascii_constant(node):
        return True
    if not isinstance(node, ast.Call):
        return False
    if isinstance(node.func, ast.Name) and node.func.id == "ascii":
        return True
    if isinstance(node.func, ast.Attribute) and node.func.attr == "decode":
        return [ast.unparse(a) for a in node.args] == ["'ascii'"] and not node.keywords
    if isinstance(node.func, ast.Attribute) and node.func.attr == "dumps":
        return all(k.arg is not None and (k.arg != "ensure_ascii" or (isinstance(k.value, ast.Constant) and k.value.value is True))
                   for k in node.keywords)
    return False


def mentions_stdout(node):
    return any(isinstance(n, ast.Attribute) and n.attr in ("stdout", "__stdout__") for n in ast.walk(node))


def unsafe_prints(path):
    """Lines that may write non-ASCII text to stdout."""
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name) and node.func.id == "print":
            target = next((k.value for k in node.keywords if k.arg == "file"), None)
            if target is not None and not mentions_stdout(target):
                continue
            values = list(node.args) + [k.value for k in node.keywords if k.arg in ("sep", "end")]
            if any(k.arg is None for k in node.keywords) or not all(map(safe, values)):
                found.add(node.lineno)
        elif isinstance(node.func, ast.Attribute) and node.func.attr in ("write", "writelines") and mentions_stdout(node.func.value):
            if not all(map(safe, node.args)):
                found.add(node.lineno)
        elif isinstance(node.func, ast.Attribute) and node.func.attr == "dump" and any(map(mentions_stdout, node.args)):
            if any(k.arg is None or k.arg == "ensure_ascii" for k in node.keywords):
                found.add(node.lineno)
    return sorted(found)


LOSSLESS_ENCODINGS = {"utf-8", "utf8", "utf_8"}
TOLERANT_ERRORS = {"replace", "backslashreplace", "namereplace", "xmlcharrefreplace", "ignore"}


def configures_stdout(path):
    """True when the __main__ guard switches stdout to UTF-8 or a tolerant error handler.

    Several CLIs do this instead of printing ASCII only; either way an ANSI pipe can no
    longer raise after the tool has done its work. Only the guard counts, so a call in
    some helper that may never run is not taken as proof.
    """
    for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
        if not (isinstance(node, ast.If) and "__name__" in ast.unparse(node.test) and "__main__" in ast.unparse(node.test)):
            continue
        for call in ast.walk(node):
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                    and call.func.attr == "reconfigure" and mentions_stdout(call.func.value)):
                options = {k.arg: k.value.value for k in call.keywords
                           if isinstance(k.value, ast.Constant) and isinstance(k.value.value, str)}
                if (options.get("encoding", "").lower() in LOSSLESS_ENCODINGS
                        or options.get("errors") in TOLERANT_ERRORS):
                    return True
    return False


def cli_files():
    """Shipped Python CLIs. Files without a __main__ entry are libraries."""
    for base in ("tools", "workflows"):
        for path in sorted((ROOT / base).rglob("*.py")):
            if not path.name.startswith("test_") and not {"vendor", "tests", "node_modules"} & set(path.parts):
                yield path.relative_to(ROOT).as_posix(), path


class StdoutTests(unittest.TestCase):
    def test_cli_configures_unicode_stdout(self):
        offenders = {name: lines for name, path in cli_files()
                     if (lines := unsafe_prints(path)) and not configures_stdout(path)}
        self.assertEqual({}, offenders)

    def test_only_a_main_guard_utf8_or_tolerant_stdout_counts(self):
        accepted = (
            "if __name__ == '__main__':\n    sys.stdout.reconfigure(encoding='utf-8')\n",
            "if __name__ == '__main__':\n    sys.stdout.reconfigure(encoding='UTF-8', errors='strict')\n",
            "if __name__ == '__main__':\n    sys.stdout.reconfigure(errors='backslashreplace')\n",
            "if __name__ == \"__main__\":\n    if hasattr(sys.stdout, 'reconfigure'):\n        sys.stdout.reconfigure(encoding='utf-8')\n",
        )
        refused = (
            "def helper():\n    sys.stdout.reconfigure(encoding='utf-8')\n",
            "sys.stdout.reconfigure(encoding='utf-8')\n",
            "if __name__ == '__main__':\n    sys.stdout.reconfigure(encoding='cp1252')\n",
            "if __name__ == '__main__':\n    sys.stdout.reconfigure(errors='strict')\n",
            "if __name__ == '__main__':\n    sys.stderr.reconfigure(encoding='utf-8')\n",
            "if __name__ == '__main__':\n    sys.stdout.reconfigure(encoding=chosen)\n",
        )
        with tempfile.TemporaryDirectory() as temporary:
            sample = Path(temporary) / "sample.py"
            for text in accepted + refused:
                sample.write_text("import sys\nprint('kiểm')\n" + text, encoding="utf-8")
                self.assertEqual(text in accepted, configures_stdout(sample), text)

    def test_detector_catches_each_unsafe_form(self):
        unsafe = ("print(path)", "print(f'{path}')", "print('a', path)", "print('kiểm')", "print('a', end=path)",
                  "print(json.dumps(x, ensure_ascii=False))", "print(json.dumps(x, ensure_ascii=flag))", "print(json.dumps(x, **options))",
                  "text = json.dumps(x, ensure_ascii=False); print(text)", "print(json.dumps(x).upper())", "print(*rows)",
                  "print(raw.decode('utf-8'), end='')", "print(raw.decode())", "print(raw.decode('ascii', 'replace'))", "print(path, file=sys.stdout)", "print('a', **options)",
                  "sys.stdout.write(path)", "sys.stdout.writelines(rows)", "sys.stdout.buffer.write(raw)", "sys.__stdout__.write(path)",
                  "json.dump(x, sys.stdout, ensure_ascii=False)")
        allowed = ("print('done')", "print()", "print(json.dumps(x))", "print(json.dumps(x, ensure_ascii=True, indent=2))", "print(ascii(x))",
                   "print(x.encode('ascii', 'backslashreplace').decode('ascii'))",
                   "print(path, file=sys.stderr)", "sys.stderr.write(path)", "handle.write(path)", "json.dump(x, sys.stdout)")
        with tempfile.TemporaryDirectory() as temporary:
            sample = Path(temporary) / "sample.py"
            for text in unsafe + allowed:
                sample.write_text("import json, sys\n" + text + "\n", encoding="utf-8")
                self.assertEqual([2] if text in unsafe else [], unsafe_prints(sample), text)

    def test_help_text_is_ascii(self):
        """argparse prints the module docstring and help strings on --help."""
        offenders = {}
        for name, path in cli_files():
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            if "argparse" not in path.read_text(encoding="utf-8-sig"):
                continue
            texts = [ast.get_docstring(tree) or ""]
            texts += [k.value.value for n in ast.walk(tree) if isinstance(n, ast.Call) for k in n.keywords
                      if k.arg in ("help", "description", "epilog", "usage", "metavar")
                      and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str)]
            bad = sorted({c for text in texts for c in text if not c.isascii()})
            if bad:
                offenders[name] = [ascii(c) for c in bad]
        self.assertEqual({}, offenders)

    def test_child_output_decoding_cannot_fail(self):
        """A strict text=True decode leaves stdout None and hides the real error."""
        offenders = {}
        for name, path in cli_files():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and ast.unparse(node.func).startswith("subprocess.")):
                    continue
                options = {k.arg: ast.unparse(k.value) for k in node.keywords}
                text = any(options.get(k) == "True" for k in ("text", "universal_newlines")) or "encoding" in options
                if text and "errors" not in options:
                    offenders.setdefault(name, []).append(node.lineno)
        self.assertEqual({}, offenders)


if __name__ == "__main__":
    unittest.main()
