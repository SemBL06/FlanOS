"""FlanLang mouse module actions."""

from hid import get_backend, normalize_button, perform
from core.utils.layout import resolve_position

EDGE_DISTANCE = 4000


def resolve_move_target(position):
    if not position:
        return None

    target = resolve_position(position=position, width=3, height=3)
    dx = 0
    dy = 0

    if target["x"] == 0:
        dx = -EDGE_DISTANCE
    elif target["x"] == 2:
        dx = EDGE_DISTANCE

    if target["y"] == 0:
        dy = -EDGE_DISTANCE
    elif target["y"] == 2:
        dy = EDGE_DISTANCE

    return dx, dy


def move(ctx, x=0, y=0, position=None):
    """Move by integer x/y deltas, or use a named position such as center, top_left, or bottom_right. Returns the resulting x/y delta dictionary; invalid positions or unavailable HID return no value."""
    """Runs the move action and returns its result. Use x/y deltas or a named `position` such as center or top_left."""
    if position is not None:
        target = resolve_move_target(position)
        if target is None:
            ctx.log("Invalid mouse position", "ERROR")
            return None
        x, y = target

    try:
        x = int(x)
        y = int(y)
    except:
        ctx.log("Mouse move expects numeric x/y", "ERROR")
        return None

    backend = get_backend(ctx)
    if backend is None or not perform(ctx, backend, "mouse_move", x, y):
        return None

    ctx.vars["_mouse_last"] = {"action": "move", "x": x, "y": y, "position": position}
    ctx.log("Mouse move: x=%s y=%s" % (x, y))
    return {"x": x, "y": y}


def click(ctx, type="left"):
    """Click the left, right, or middle mouse button (`type`, default left). Returns the normalized button name, or no value if HID is unavailable."""
    """Runs the click action and returns its result. The `type` option selects left, right, or middle button."""
    button = normalize_button(type)
    backend = get_backend(ctx)
    if backend is None or not perform(ctx, backend, "mouse_click", button):
        return None

    ctx.vars["_mouse_last"] = {"action": "click", "button": button}
    ctx.log("Mouse click: %s" % button)
    return button


def hold(ctx, *positional, type="left"):
    """Hold the left, right, or middle mouse button. The button may be positional or passed as `type`; returns the normalized button name or no value on failure."""
    """Runs the hold action and returns its result. Keys may be passed positionally or with `key`; use `all` to release every key. The `type` option selects left, right, or middle button."""
    if positional:
        type = positional[0]

    button = normalize_button(type)
    backend = get_backend(ctx)
    if backend is None or not perform(ctx, backend, "mouse_hold", button):
        return None

    ctx.vars["_mouse_last"] = {"action": "hold", "button": button}
    ctx.log("Mouse hold: %s" % button)
    return button


def release(ctx, *positional, type="left"):
    """Release the left, right, or middle mouse button. Use `all` to release every held button; returns the normalized button name or no value on failure."""
    """Runs the release action and returns its result. Keys may be passed positionally or with `key`; use `all` to release every key. The `type` option selects left, right, or middle button."""
    if positional and len(positional) == 1 and str(positional[0]).lower() == "all" and type == "left":
        return release_all(ctx)

    if positional:
        type = positional[0]

    button = normalize_button(type)
    backend = get_backend(ctx)
    if backend is None or not perform(ctx, backend, "mouse_release", button):
        return None

    ctx.vars["_mouse_last"] = {"action": "release", "button": button}
    ctx.log("Mouse release: %s" % button)
    return button


def release_all(ctx):
    backend = get_backend(ctx)
    if backend is None or not perform(ctx, backend, "mouse_release_all"):
        return None

    ctx.vars["_mouse_last"] = {"action": "release_all"}
    ctx.log("Mouse release all")
    return True


def scroll(ctx, amount=0):
    """Runs the scroll action and returns its result."""
    try:
        amount = int(amount)
    except:
        amount = 0

    backend = get_backend(ctx)
    if backend is None or not perform(ctx, backend, "mouse_scroll", amount):
        return None

    ctx.vars["_mouse_last"] = {"action": "scroll", "amount": amount}
    ctx.log("Mouse scroll: %s" % amount)
    return amount


def get_module():
    return {
        "move": move,
        "click": click,
        "hold": hold,
        "release": release,
        "scroll": scroll
    }


def get_manifest():
    return {
        "name": "mouse",
        "version": "1.0.0",
        "author": "FlanLang",
        "board": "any",
        "dependencies": [],
        "capabilities": ["hid", "mouse", "extension-module"]
    }
