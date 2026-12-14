"""FlanLang system module actions."""

import time
try:
    import gc
except:
    gc = None
try:
    import uos as fs
except:
    import os as fs

from core.utils.args import pick_arg


def join_path(base, name):
    return base + name if base.endswith("/") else base + "/" + name


def is_dir(path):
    try:
        fs.listdir(path)
        return True
    except:
        return False


def sleep_ms(ms):
    try:
        time.sleep_ms(ms)
    except:
        time.sleep(ms / 1000)


def system_sleep(ctx, *positional, ms=None):
    """Runs the sleep action and returns its result."""
    ms = pick_arg(positional, 0, ms, 0)
    try:
        ms = int(ms)
    except:
        ms = 0
    ms = max(0, ms)
    sleep_ms(ms)
    return ms


def system_gc(ctx):
    """Runs the gc action and returns its result."""
    if gc is None or not hasattr(gc, "collect"):
        return {"available": False}
    try:
        gc.collect()
    except:
        pass
    data = {"available": True}
    if hasattr(gc, "mem_free"):
        try:
            data["free"] = gc.mem_free()
        except:
            pass
    if hasattr(gc, "mem_alloc"):
        try:
            data["used"] = gc.mem_alloc()
        except:
            pass
    return data


def system_memory(ctx):
    """Runs the memory action and returns its result."""
    if gc is None:
        return {"available": False}
    data = {"available": hasattr(gc, "collect")}
    if hasattr(gc, "mem_free"):
        try:
            data["free"] = gc.mem_free()
        except:
            pass
    if hasattr(gc, "mem_alloc"):
        try:
            data["used"] = gc.mem_alloc()
        except:
            pass
    return data


def capitalize_words(value):
    text = str(value).replace("_", " ").replace("-", " ").replace("/", " ")
    result = []
    for part in text.split(" "):
        if part:
            result.append(part[0].upper() + part[1:])
    return " ".join(result)


def format_script_name(rel_path):
    if rel_path.endswith("/main.fl"):
        rel_path = rel_path[:-8]
    elif rel_path == "main.fl":
        rel_path = "main"
    elif rel_path.endswith(".fl"):
        rel_path = rel_path[:-3]
    return capitalize_words(rel_path)


def collect_scripts(path, results, prefix=""):
    try:
        entries = fs.listdir(path)
    except:
        return
    for name in entries:
        full_path = join_path(path, name)
        rel_path = join_path(prefix, name) if prefix else name
        if is_dir(full_path):
            collect_scripts(full_path, results, rel_path)
        elif name.endswith(".fl"):
            results.append({"name": format_script_name(rel_path), "path": full_path, "type": "script"})


def scripts(ctx, *positional, path=None):
    """Runs the scripts action and returns its result."""
    path = pick_arg(positional, 0, path)
    roots = []
    if path is not None:
        roots.append(path)
    else:
        roots.append(join_path(getattr(ctx, "programs_path", "/programs"), "scripts"))
        sd_root = getattr(ctx, "sd_path", None)
        if isinstance(sd_root, str) and sd_root:
            roots.append(join_path(sd_root, "scripts"))

    results = []
    for current in roots:
        before = len(results)
        collect_scripts(current, results)
        if len(results) == before and isinstance(current, str) and current.startswith("/"):
            collect_scripts(current[1:], results)

    for item in results:
        current_path = item.get("path") if isinstance(item, dict) else None
        if isinstance(current_path, str) and current_path.startswith("sd/"):
            item["path"] = "/" + current_path
    return results


def cursor(ctx, *positional):
    """Runs the cursor action and returns its result."""
    state = ctx.vars.get("_cursor", {})
    field = str(positional[0]).lower() if positional else "position"
    if field == "position":
        return state.get("item")
    if field == "index":
        return state.get("index", 0)
    if field == "marker":
        return state.get("marker", "*")
    return None


def resolve_script_target(ctx, target):
    if isinstance(target, dict):
        return target.get("path") if target.get("type") == "script" else None
    if isinstance(target, str):
        if target == "selected":
            return resolve_script_target(ctx, ctx.vars.get("_cursor", {}).get("item"))
        return target
    return None


def run(ctx, *positional, script=None):
    """Runs the run action and returns its result."""
    target = script if script is not None else (positional[0] if positional else None)
    if target != "selected":
        target = ctx.executor.resolve(target)
    path = resolve_script_target(ctx, target)
    if not path and script is None and positional:
        path = resolve_script_target(ctx, ctx.vars.get("_cursor", {}).get("item"))
    if not path:
        ctx.log("No script selected to run", "ERROR")
        return None
    ctx.log("Running script: %s" % path)
    if gc is not None:
        try:
            gc.collect()
        except:
            pass
    try:
        ctx.executor.execute_script(path)
    finally:
        if gc is not None:
            try:
                gc.collect()
            except:
                pass
    return path


def get_module():
    return {
        "sleep": system_sleep,
        "gc": system_gc,
        "memory": system_memory,
        "scripts": scripts,
        "cursor": cursor,
        "run": run
    }
