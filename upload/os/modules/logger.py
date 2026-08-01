from core.utils.args import pick_arg


def log(ctx, level, positional, text):
    text = pick_arg(positional, 0, text, "")
    ctx.log(text, level=level)
    return text


def info(ctx, *positional, text=None):
    return log(ctx, "INFO", positional, text)


def warn(ctx, *positional, text=None):
    return log(ctx, "WARN", positional, text)


def debug(ctx, *positional, text=None):
    return log(ctx, "DEBUG", positional, text)


def error(ctx, *positional, text=None):
    return log(ctx, "ERROR", positional, text)


def get_module():
    return {
        "info": info,
        "warn": warn,
        "debug": debug,
        "error": error
    }
