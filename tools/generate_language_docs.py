"""Generate the FlanLang module reference from source docstrings."""

import ast
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent.parent
MODULE_ROOTS = (ROOT / "upload" / "os" / "modules", ROOT / "sdcard" / "modules")
DOCS_ROOT = ROOT / "docs" / "language"
BUILTIN_NAMES = {
    "ui_core": "ui",
    "ui/options": "options",
    "ui/description": "description",
}


def literal_dict(node):
    if not isinstance(node, ast.Dict):
        return {}
    result = {}
    for key, value in zip(node.keys, node.values):
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            result[key.value] = value
    return result


def module_info(path, source_root):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    functions = {node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    manifest_name = None
    exports = {}
    provider_exports = {}
    for node in functions.values():
        if node.name == "get_module":
            for child in ast.walk(node):
                if isinstance(child, ast.Return):
                    exports.update(literal_dict(child.value))
        if node.name.startswith("get_") and node.name.endswith("_provider"):
            for child in ast.walk(node):
                if isinstance(child, ast.Return):
                    provider_exports.update(literal_dict(child.value))
        if node.name == "get_manifest":
            for child in ast.walk(node):
                if isinstance(child, ast.Return):
                    manifest = literal_dict(child.value)
                    name_node = manifest.get("name")
                    if isinstance(name_node, ast.Constant) and isinstance(name_node.value, str):
                        manifest_name = name_node.value
    rel = path.relative_to(source_root).with_suffix("")
    relative_name = rel.as_posix()
    default_name = BUILTIN_NAMES.get(relative_name, path.stem)
    name = manifest_name or default_name
    if not exports and not provider_exports:
        return None
    if provider_exports:
        exports = provider_exports
    doc = ast.get_docstring(tree)
    missing = []
    if not doc:
        missing.append("module")
    for public_name, value in exports.items():
        if not isinstance(value, ast.Name) or value.id not in functions or not ast.get_docstring(functions[value.id]):
            missing.append(public_name)
    return name, doc, exports, functions, missing


def discover_modules():
    modules = {}
    for source_root in MODULE_ROOTS:
        for path in sorted(source_root.rglob("*.py")):
            if path.stem.startswith("_"):
                continue
            info = module_info(path, source_root)
            if info is not None:
                name = info[0]
                modules[name] = info
    return modules


def render_module(name, info):
    _, description, exports, functions, _ = info
    lines = [
        '---', 'title: "' + name + ' module"',
        'description: "FlanLang actions in the ' + name + ' module."',
        '---', '', "# `" + name + "`", "", description.strip(), "", "## Actions", ""
    ]
    for public_name in sorted(exports):
        value = exports[public_name]
        function = functions[value.id] if isinstance(value, ast.Name) and value.id in functions else None
        lines.extend(["### `" + public_name + "`", ""])
        if function is not None:
            lines.extend([ast.get_docstring(function).strip(), ""])
            positional = [arg for arg in function.args.args if arg.arg != "ctx"]
            defaults = [None] * (len(positional) - len(function.args.defaults)) + list(function.args.defaults)
            args = [
                arg.arg + ("=" + ast.unparse(default) if default is not None else "")
                for arg, default in zip(positional, defaults)
            ]
            args.extend(arg.arg for arg in function.args.kwonlyargs)
            if function.args.vararg:
                args.append("*" + function.args.vararg.arg)
            if function.args.kwarg:
                args.append("**" + function.args.kwarg.arg)
            if args:
                lines.extend(["**Arguments:** " + ", ".join("`" + arg + "`" for arg in args) + ".", ""])
            lines.extend(["**Returns:** The action result, as described above.", ""])
        else:
            lines.extend(["Provider action.", ""])
    return "\n".join(lines).rstrip() + "\n"


def generate():
    modules = discover_modules()
    errors = []
    for name, info in modules.items():
        if info[4]:
            errors.append("%s: missing docstring for %s" % (name, ", ".join(info[4])))
    if errors:
        raise ValueError("\n".join(errors))

    expected = set()
    index_lines = ["# FlanLang module reference", "", "Generated from docstrings in the shipped module sources.", "", "## Modules", ""]
    for name, info in sorted(modules.items()):
        folder = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.lower())
        output = DOCS_ROOT / folder / "index.md"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render_module(name, info), encoding="utf-8")
        expected.add(output.resolve())
        index_lines.append("- [`%s`](%s/index.html)" % (name, folder))
    reference = DOCS_ROOT / "reference.md"
    reference.write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    expected.add(reference.resolve())
    return expected


def main():
    try:
        generate()
    except (OSError, SyntaxError, ValueError) as error:
        print("generate_language_docs.py: %s" % error, file=sys.stderr)
        return 2
    print("Generated FlanLang module reference")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
