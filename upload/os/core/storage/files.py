"""Help for yaml.py"""

try:
    import uos as fs
except:
    import os as fs


def remove_if_exists(path):
    try:
        fs.remove(path)
    except:
        pass


def resolve_read_path(path):
    try:
        with open(path, "r"):
            return path
    except:
        backup = path + ".bak"
        try:
            with open(backup, "r"):
                return backup
        except:
            return path


def replace_file(temporary, target):
    replacer = getattr(fs, "replace", None)
    if callable(replacer):
        replacer(temporary, target)
        return

    backup = target + ".bak"
    remove_if_exists(backup)
    had_target = False

    try:
        fs.rename(target, backup)
        had_target = True
    except:
        pass

    try:
        fs.rename(temporary, target)
    except:
        if had_target:
            try:
                fs.rename(backup, target)
            except:
                pass
        raise

    if had_target:
        remove_if_exists(backup)


def atomic_write(path, writer, mode="w"):
    temporary = path + ".tmp"
    remove_if_exists(temporary)

    try:
        with open(temporary, mode) as f:
            writer(f)
            flush = getattr(f, "flush", None)
            if callable(flush):
                flush()
        replace_file(temporary, path)
    except:
        remove_if_exists(temporary)
        raise
