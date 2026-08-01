from core.utils.args import pick_arg


def get_provider(ctx):
    providers = ctx.vars.get("_providers", {})
    if isinstance(providers, dict):
        provider = providers.get("controls")
        if isinstance(provider, dict):
            return provider
    return None


def call(ctx, operation, *args):
    provider = get_provider(ctx)
    if not isinstance(provider, dict):
        if operation in ("clicked",):
            return ""
        if operation in ("pressed", "released", "available"):
            return False
        if operation in ("value", "axis"):
            return None
        return {"available": False, "error": "no controls provider", "operations": []}

    action = provider.get(operation)
    if not callable(action):
        if operation == "clicked":
            return ""
        if operation in ("pressed", "released", "available"):
            return False
        if operation in ("value", "axis"):
            return None
        return {
            "available": True,
            "error": "unsupported operation: %s" % operation,
            "operations": []
        }

    try:
        return action(ctx, *args)
    except Exception as e:
        ctx.log("Controls %s failed: %s" % (operation, e), "ERROR")
        if operation == "clicked":
            return ""
        if operation in ("pressed", "released", "available"):
            return False
        if operation in ("value", "axis"):
            return None
        return {"available": False, "error": str(e), "operations": []}


def clicked(ctx):
    return call(ctx, "clicked")


def pressed(ctx, *positional, state=None):
    return call(ctx, "pressed", pick_arg(positional, 0, state))


def released(ctx, *positional, state=None):
    return call(ctx, "released", pick_arg(positional, 0, state))


def value(ctx, *positional, name=None):
    return call(ctx, "value", pick_arg(positional, 0, name))


def axis(ctx, *positional, name=None):
    return call(ctx, "axis", pick_arg(positional, 0, name))


def available(ctx):
    return call(ctx, "available")


def debug(ctx):
    return call(ctx, "debug")


def reset(ctx):
    return call(ctx, "reset")


def get_module():
    return {
        "clicked": clicked,
        "pressed": pressed,
        "released": released,
        "value": value,
        "axis": axis,
        "available": available,
        "debug": debug,
        "reset": reset
    }
