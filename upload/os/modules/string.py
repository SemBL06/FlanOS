"""FlanLang string module actions."""

from core.utils.args import pick_arg


def concat(ctx, *positional, a=None, b=None):
    """Runs the concat action and returns its result."""
    a = pick_arg(positional, 0, a, "")
    b = pick_arg(positional, 1, b, "")
    return str(a) + str(b)


def length(ctx, *positional, value=None):
    """Runs the length action and returns its result."""
    value = pick_arg(positional, 0, value)
    try:
        return len(value)
    except:
        return 0


def upper(ctx, *positional, value=None):
    """Runs the upper action and returns its result."""
    value = pick_arg(positional, 0, value, "")
    return str(value).upper()


def lower(ctx, *positional, value=None):
    """Runs the lower action and returns its result."""
    value = pick_arg(positional, 0, value, "")
    return str(value).lower()

def get_module():
    return {
        "concat": concat,
        "length": length,
        "upper": upper,
        "lower": lower
    }
