"""FlanLang logger module actions."""

from core.utils.args import pick_arg


def log(ctx, level, positional, text):
    text = pick_arg(positional, 0, text, "")
    ctx.log(text, level=level)
    return text


def info(ctx, *positional, text=None):
    """Runs the info action and returns its result."""
    return log(ctx, "INFO", positional, text)


def warn(ctx, *positional, text=None):
    """Runs the warn action and returns its result."""
    return log(ctx, "WARN", positional, text)


def debug(ctx, *positional, text=None):
    """Runs the debug action and returns its result."""
    return log(ctx, "DEBUG", positional, text)


def error(ctx, *positional, text=None):
    """Runs the error action and returns its result."""
    return log(ctx, "ERROR", positional, text)


def get_module():
    return {
        "info": info,
        "warn": warn,
        "debug": debug,
        "error": error
    }
