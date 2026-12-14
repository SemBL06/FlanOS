"""FlanLang display module actions."""

import time
from core.utils.args import pick_arg
from core.utils.layout import resolve_position


def sleep_ms(ms):
    try:
        time.sleep_ms(ms)
    except:
        time.sleep(ms / 1000)


def emit_display(ctx, kind, payload):
    ctx.vars["_display_last"] = payload
    if ctx.vars.get("_display_debug"):
        ctx.log("[DISPLAY:%s] %s" % (kind, payload))


def get_display_provider(ctx):
    providers = ctx.vars.get("_providers", {})
    if isinstance(providers, dict):
        provider = providers.get("display")
        if isinstance(provider, dict):
            return provider
    return None


def display_available(ctx):
    """Runs the available action and returns its result."""
    provider = get_display_provider(ctx)
    if not isinstance(provider, dict):
        return False

    checker = provider.get("available")
    if callable(checker):
        try:
            return bool(checker(ctx))
        except:
            return False
    return True


def get_display_size(ctx):
    provider = get_display_provider(ctx)
    if isinstance(provider, dict):
        size = provider.get("size")
        if callable(size):
            try:
                current = size(ctx)
                if isinstance(current, dict):
                    return {
                        "width": int(current.get("width", 16)),
                        "height": int(current.get("height", 8))
                    }
            except:
                pass
        try:
            return {
                "width": int(provider.get("width", 16)),
                "height": int(provider.get("height", 8))
            }
        except:
            pass
    return {"width": 16, "height": 8}


def call_display_provider(ctx, action, payload):
    provider = get_display_provider(ctx)
    if not isinstance(provider, dict):
        if not ctx.vars.get("_display_provider_missing_logged"):
            ctx.vars["_display_provider_missing_logged"] = True
            ctx.log("No display detected; skipping display commands", "WARN")
        return None

    ctx.vars["_display_provider_missing_logged"] = False
    func = provider.get(action)
    if not callable(func):
        return None
    return func(ctx, payload)


def display_effect(ctx, *positional, type=None, duration=None, seconds=None):
    """Choose a text effect: type, blink, show, scroll, or none. `duration` is milliseconds; `seconds` is an alternative duration. Returns the selected effect and duration."""
    effect_type = pick_arg(positional, 0, type, "none")
    duration = pick_arg(positional, 1, duration)
    seconds = pick_arg(positional, 2, seconds)
    if seconds is not None:
        try:
            duration = max(10, int(float(seconds) * 1000))
        except:
            pass
    if duration is None:
        duration = 120
    try:
        duration = max(10, int(duration))
    except:
        duration = 120
    result = {"type": str(effect_type).lower(), "duration": duration}
    ctx.vars["_display_effect"] = result
    return result


def build_rendered_line(text, x, y, position, width, height):
    coords = resolve_position(x=x, y=y, position=position, text=text, width=width, height=height)
    return [{"text": text, "x": coords["x"], "y": coords["y"]}]


def render_provider_lines(ctx, rendered):
    if isinstance(rendered, list):
        call_display_provider(ctx, "line", rendered)


def apply_display_effect(ctx, rendered, x, y, position, width, height):
    effect = ctx.vars.get("_display_effect")
    if not isinstance(effect, dict) or not isinstance(rendered, list) or len(rendered) != 1:
        return False

    effect_type = effect.get("type")
    delay = effect.get("duration", 120)
    item = rendered[0]
    text = str(item.get("text", ""))
    line_y = item.get("y", 0)

    if effect_type == "type":
        i = 1
        while i <= len(text):
            render_provider_lines(ctx, build_rendered_line(text[:i], x, line_y, position, width, height))
            sleep_ms(delay)
            i += 1
        ctx.vars["_display_effect"] = None
        return True

    if effect_type == "blink":
        blank = " " * min(width, max(1, len(text)))
        render_provider_lines(ctx, build_rendered_line(text, x, line_y, position, width, height))
        sleep_ms(delay)
        render_provider_lines(ctx, build_rendered_line(blank, x, line_y, position, width, height))
        sleep_ms(delay)
        render_provider_lines(ctx, build_rendered_line(text, x, line_y, position, width, height))
        ctx.vars["_display_effect"] = None
        return True

    if effect_type in ("show", "scroll"):
        if effect_type == "show":
            if len(text) <= width:
                ctx.vars["_display_effect"] = None
                return False
            value = text
        else:
            value = " " * width + text + " " * width
        i = 0
        while i <= len(value) - width:
            render_provider_lines(ctx, [{"text": value[i:i + width], "x": 0, "y": line_y}])
            sleep_ms(delay)
            i += 1
        ctx.vars["_display_effect"] = None
        return True

    ctx.vars["_display_effect"] = None
    return False


def normalize_display_lines(value):
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value if value is not None else "")]


def display_print(ctx, *positional, text=None, x=None, y=None, position=None):
    """Runs the print action and returns its result."""
    text = pick_arg(positional, 0, text, "")
    x = pick_arg(positional, 1, x, 0)
    y = pick_arg(positional, 2, y, 0)
    lines = normalize_display_lines(text)
    size = get_display_size(ctx)
    rendered = []
    i = 0
    while i < len(lines):
        line_y = y if i == 0 else y + i
        rendered.extend(build_rendered_line(lines[i], x, line_y, position, size["width"], size["height"]))
        i += 1
    emit_display(ctx, "line", rendered)
    if not apply_display_effect(ctx, rendered, x, y, position, size["width"], size["height"]):
        call_display_provider(ctx, "line", rendered)
    return text


def display_clear(ctx):
    """Runs the clear action and returns its result."""
    emit_display(ctx, "clear", {"cleared": True})
    provided = call_display_provider(ctx, "clear", {"cleared": True})
    return provided if provided is not None else True


def display_invert(ctx):
    """Runs the invert action and returns its result."""
    state = not bool(ctx.vars.get("_display_inverted", False))
    ctx.vars["_display_inverted"] = state
    emit_display(ctx, "invert", {"inverted": state})
    provided = call_display_provider(ctx, "invert", {"inverted": state})
    return provided if provided is not None else state


def display_shapes(ctx, *positional, shape=None, text=None, x=None, y=None, position=None):
    """Draw a BOX shape with optional text and coordinates. `position` accepts corner and center names such as top_left or center. Returns the shape payload sent to the active display."""
    shape = pick_arg(positional, 0, shape, "BOX")
    text = pick_arg(positional, 1, text, "")
    size = get_display_size(ctx)
    coords = resolve_position(x=x, y=y, position=position, text=text, width=size["width"], height=size["height"])
    payload = {"shape": str(shape).upper(), "text": text, "x": coords["x"], "y": coords["y"]}
    emit_display(ctx, "shapes", payload)
    call_display_provider(ctx, "shapes", payload)
    return payload


def display_image(ctx, *positional, image=None, x=None, y=None, position=None):
    """Runs the image action and returns its result."""
    image = pick_arg(positional, 0, image)
    size = get_display_size(ctx)
    coords = resolve_position(x=x, y=y, position=position, width=size["width"], height=size["height"])
    cached = None
    if isinstance(image, str) and image.endswith(".png"):
        candidate = image[:-4] + ".bin"
        try:
            with open(candidate, "rb"):
                pass
            cached = candidate
        except:
            pass
    payload = {"image": image, "cached": cached, "x": coords["x"], "y": coords["y"]}
    emit_display(ctx, "image", payload)
    call_display_provider(ctx, "image", payload)
    return payload


def get_module():
    return {
        "print": display_print,
        "clear": display_clear,
        "invert": display_invert,
        "available": display_available,
        "effect": display_effect,
        "shapes": display_shapes,
        "image": display_image
    }
