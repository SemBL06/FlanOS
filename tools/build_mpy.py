"""Build one compiled FlanOS image with the installed mpy_cross package.

Run this helper with the Python interpreter where mpy_cross is installed. The
source tree is never modified; output is staged under build/ and copied to
dist/flanos-mpy-default/.
"""

import json
import ast
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tokenize


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_TREES = ("upload", "sdcard")
SKIP_PYTHON = Path("upload") / "main.py"
ARTIFACT_NAME = "flanos-mpy-default"
IGNORED_NAMES = {
    "__pycache__",
    "main.yml",
    "data.csv",
    "data.yml",
    "networks.csv",
}


def get_mpy_cross():
    """Import the compiler lazily so desktop tests do not need it installed."""
    try:
        import mpy_cross
        return mpy_cross
    except ImportError:
        raise ValueError(
            "mpy_cross is not installed for this Python interpreter; "
            "run this helper with the Python environment that provides it"
        )


def is_skipped(relative_path):
    if any(part in IGNORED_NAMES for part in relative_path.parts):
        return True
    return relative_path.suffix in (".pyc", ".pyo")


def copy_source_tree(source_root, target_root):
    """Copy a source tree while excluding secrets and generated runtime data."""
    for source_path in source_root.rglob("*"):
        relative_path = source_path.relative_to(source_root)
        if is_skipped(relative_path):
            continue

        target_path = target_root / relative_path
        if source_path.is_dir():
            target_path.mkdir(parents=True, exist_ok=True)
        elif source_path.is_file():
            target_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, target_path)


def strip_python_comments_and_docstrings(source):
    """Remove comments and docstring literals while preserving line layout."""
    tree = ast.parse(source)
    spans = []

    def collect_docstrings(body):
        if body and isinstance(body[0], ast.Expr):
            value = body[0].value
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                spans.append((value.lineno, value.col_offset, value.end_lineno, value.end_col_offset))
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                collect_docstrings(node.body)

    collect_docstrings(tree.body)
    lines = source.splitlines(keepends=True)
    offsets = []
    total = 0
    for line in lines:
        offsets.append(total)
        total += len(line)

    def char_offset(line_number, byte_column):
        line = lines[line_number - 1]
        return offsets[line_number - 1] + len(line.encode("utf-8")[:byte_column].decode("utf-8"))

    for start_line, start_col, end_line, end_col in sorted(spans, reverse=True):
        start = char_offset(start_line, start_col)
        end = char_offset(end_line, end_col)
        removed = source[start:end]
        source = source[:start] + "".join("\n" if char == "\n" else " " for char in removed) + source[end:]

    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    return tokenize.untokenize(token for token in tokens if token.type != tokenize.COMMENT)


def strip_python_file(path):
    source = path.read_text(encoding="utf-8")
    path.write_text(strip_python_comments_and_docstrings(source), encoding="utf-8")


def python_sources(tree_root, tree_name):
    for source_path in sorted(tree_root.rglob("*.py")):
        relative_path = source_path.relative_to(tree_root)
        if is_skipped(relative_path):
            continue
        if Path(tree_name) / relative_path == SKIP_PYTHON:
            continue
        yield source_path, relative_path


def run_mpy_cross(mpy_cross, *args):
    process = mpy_cross.run(
        *args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    stdout, stderr = process.communicate()
    if process.returncode:
        raise subprocess.CalledProcessError(
            process.returncode,
            args,
            output=stdout,
            stderr=stderr,
        )
    return stdout + stderr


def compiler_report(mpy_cross):
    return run_mpy_cross(mpy_cross, "--version").strip()


def run_compiler(mpy_cross, source_path, output_path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    run_mpy_cross(mpy_cross, "-o", str(output_path), str(source_path))


def build_default(mpy_cross, report):
    build_root = PROJECT_ROOT / "build" / ARTIFACT_NAME
    dist_root = PROJECT_ROOT / "dist" / ARTIFACT_NAME

    if build_root.exists():
        shutil.rmtree(build_root)
    if dist_root.exists():
        shutil.rmtree(dist_root)

    build_root.mkdir(parents=True, exist_ok=True)
    compiled_files = []

    for tree_name in SOURCE_TREES:
        source_root = PROJECT_ROOT / tree_name
        target_root = build_root / tree_name
        copy_source_tree(source_root, target_root)

        for staged_source in target_root.rglob("*.py"):
            if not is_skipped(staged_source.relative_to(target_root)):
                strip_python_file(staged_source)

        for source_path, relative_path in python_sources(target_root, tree_name):
            output_path = source_path.with_suffix(".mpy")
            run_compiler(mpy_cross, source_path, output_path)
            source_path.unlink()
            compiled_files.append(str(Path(tree_name) / relative_path.with_suffix(".mpy")))

    manifest = {
        "artifact": ARTIFACT_NAME,
        "compiler": str(getattr(mpy_cross, "mpy_cross", "mpy_cross")),
        "compiler_version": report,
        "source_trees": list(SOURCE_TREES),
        "compiled_files": compiled_files,
    }
    with (build_root / "BUILD_INFO.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")

    shutil.copytree(build_root, dist_root)
    return dist_root


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv:
        print("build_mpy.py: this helper does not accept arguments", file=sys.stderr)
        return 2

    try:
        mpy_cross = get_mpy_cross()
        report = compiler_report(mpy_cross)
        output = build_default(mpy_cross, report)
        print(f"Built {output}")
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"build_mpy.py: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
