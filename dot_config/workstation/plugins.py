"""Enabled repository plugin actions and launcher calculations."""

import ast
import json
import operator
import shutil


def actions(folder):
    for file in sorted(folder.glob("repo-*.json")):
        try:
            item = json.loads(file.read_text())
            name, args = item["name"], item["argv"]
            if not isinstance(name, str) or not name.isprintable() or not name.strip():
                continue
            if (
                not isinstance(args, list)
                or not args
                or not all(isinstance(s, str) and "\0" not in s for s in args)
            ):
                continue
            if shutil.which(args[0]):
                yield ("   " + name, "", args)
        except (OSError, KeyError, ValueError, TypeError):
            continue


def calculate(query):
    if not query.startswith("=") or len(query) > 90:
        return
    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
    }

    def visit(n):
        if isinstance(n, ast.Constant) and type(n.value) in (float, int):
            return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -visit(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](visit(n.left), visit(n.right))
        raise ValueError

    try:
        return str(visit(ast.parse(query[1:].strip(), mode="eval").body))
    except (ValueError, SyntaxError, ArithmeticError):
        return
