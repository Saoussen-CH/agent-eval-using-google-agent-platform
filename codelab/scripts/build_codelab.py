#!/usr/bin/env python3
"""Builds codelab/index.lab.md from codelab_template.md, so its code and outputs are the real ones.

Placeholders in the template:
    {{todo:N}}             The code of `# TODO N` in solution/
    {{def:file:a,b}}       Top-level definitions from a solution/ file
    {{log:name}}           The terminal output in codelab/outputs/name.log
    {{log:name|regex}}     Only the lines of that output that match the regex
    {{file:name}}          A whole solution/ file, such as a YAML file
"""
import ast
import re
from pathlib import Path

CODELAB = Path(__file__).resolve().parents[1]
SOLUTION = CODELAB.parent / "solution"


def fence(language, text):
    return f"```{language}\n{text.strip(chr(10))}\n```"


def todo(n):
    block = re.compile(rf"^([ \t]*)# TODO {n} - [^\n]*\n(.*?)^[ \t]*# END TODO {n}\n", re.M | re.S)
    for path in SOLUTION.rglob("*.py"):
        match = block.search(path.read_text())
        if match:
            indent = len(match[1])
            return fence("python", "\n".join(line[indent:] for line in match[2].splitlines()))
    raise SystemExit(f"TODO {n} not found")


def definitions(file, names):
    source = (SOLUTION / file).read_text()
    lines = source.splitlines()
    nodes = {}
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            nodes[node.name] = node
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            nodes[node.targets[0].id] = node
    parts, previous_is_constant = [], False
    for name in names.split(","):
        node = nodes[name]
        text = "\n".join(lines[node.lineno - 1 : node.end_lineno])
        is_constant = isinstance(node, ast.Assign)
        separator = "\n" if is_constant and previous_is_constant else "\n\n\n"
        parts.append(separator + text if parts else text)
        previous_is_constant = is_constant
    return fence("python", "".join(parts))


def whole_file(name):
    return fence({".yaml": "yaml", ".py": "python"}.get(Path(name).suffix, "text"), (SOLUTION / name).read_text())


def log(spec):
    name, _, keep = spec.partition("|")
    text = (CODELAB / "outputs" / f"{name}.log").read_text()
    lines = text.splitlines()
    if keep:
        lines = [line for line in lines if re.search(keep, line)]
    return fence("text", "\n".join(lines))


def main():
    text = (CODELAB / "codelab_template.md").read_text()
    text = re.sub(r"\{\{todo:(\d+)\}\}", lambda m: todo(m[1]), text)
    text = re.sub(r"\{\{def:([^:}]+):([^}]+)\}\}", lambda m: definitions(m[1], m[2]), text)
    text = re.sub(r"\{\{log:([^}]+)\}\}", lambda m: log(m[1]), text)
    text = re.sub(r"\{\{file:([^}]+)\}\}", lambda m: whole_file(m[1]), text)
    assert "{{" not in text.replace("{{{", ""), re.findall(r"\{\{[^}]*\}\}", text)
    (CODELAB / "index.lab.md").write_text(text)
    print(f"Wrote index.lab.md ({len(text.splitlines())} lines)")


if __name__ == "__main__":
    main()
