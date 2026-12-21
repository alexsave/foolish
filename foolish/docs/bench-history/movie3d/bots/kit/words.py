"""G7, the words: the film never says robot, cab or taxi (with plurals, any case, whole words only: "cabinet" is fine).
This file has no bpy, so check.sh runs it with python3 and kit/gates.py imports it:
    python3 kit/words.py FILE ...     prints "G7 words: FILE:LINE: 'word' in ..." for each string literal that has one, and exits 1
Docstrings and re.compile() patterns are not scanned: they are notes to the reader, not words of the film. story.py keeps its own copy of BANNED for its rows
until WP0c moves it here."""
import ast
import re
import sys

BANNED = re.compile(r"\b(?:robots?|cabs?|taxis?)\b", re.I)


def bad(s):
    """The banned words in the string s, in order."""
    return [m.group(0) for m in BANNED.finditer(s)]


def _docstrings(tree):
    """The ids of the Constant nodes that are docstrings."""
    ids = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            b = n.body[0]
            if isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and isinstance(b.value.value, str): ids.add(id(b.value))
    return ids


def _patterns(tree):
    """The ids of the string Constants that are the pattern of a re.compile() call: the banned list itself is not a word of the film."""
    ids = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "compile" and n.args and isinstance(n.args[0], ast.Constant):
            ids.add(id(n.args[0]))
    return ids


def scan(path):
    """(line, word, literal) for each banned word in the string literals of the Python file path, without its docstrings."""
    tree = ast.parse(open(path, encoding="utf-8").read(), path); docs = _docstrings(tree) | _patterns(tree); out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            for w in bad(n.value): out.append((n.lineno, w, n.value))
    return sorted(out)


def main(paths):
    n = 0
    for p in paths:
        for line, w, s in scan(p):
            n += 1; print(f"G7 words: {p}:{line}: {w!r} in {s[:60]!r}")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
