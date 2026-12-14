"""FlanLang output module actions."""

from core.storage.config import ensure_main_config


def get_capability_provider(ctx, kind, name):
    store = ctx.vars.get("_capability_providers", {})
    if not isinstance(store, dict):
        return None

    bucket = store.get(kind, {})
    if not isinstance(bucket, dict):
        return None

    return bucket.get(name)


def get_device_config(ctx, kind, name):
    config = ensure_main_config(ctx)
    bucket = config.get(kind, {})
    if not isinstance(bucket, dict):
        return None
    value = bucket.get(name)
    if isinstance(value, dict):
        return value
    return None


def set_value(ctx, *positional, name=None, **kwargs):
    """Runs the set action and returns its result."""
    if name is None and positional:
        name = positional[0]

    if not isinstance(name, str) or not name:
        ctx.log("Missing output name", "ERROR")
        return None

    device = get_device_config(ctx, "output", name)
    if not isinstance(device, dict):
        ctx.log("Unknown output %s" % name, "ERROR")
        return None

    driver = str(device.get("driver", "")).lower()
    provider = get_capability_provider(ctx, "output", driver)
    if not isinstance(provider, dict):
        ctx.log("No output driver %s installed" % driver, "ERROR")
        return None

    setter = provider.get("set")
    if not callable(setter):
        ctx.log("Output driver %s cannot set values" % driver, "ERROR")
        return None

    extra = []
    if len(positional) > 1:
        extra = list(positional[1:])

    return setter(ctx, name=name, config=device, positional=extra, **kwargs)


def get_value(ctx, *positional, name=None, **kwargs):
    """Runs the get action and returns its result."""
    if name is None and positional:
        name = positional[0]

    if not isinstance(name, str) or not name:
        ctx.log("Missing output name", "ERROR")
        return None

    device = get_device_config(ctx, "output", name)
    if not isinstance(device, dict):
        ctx.log("Unknown output %s" % name, "ERROR")
        return None

    driver = str(device.get("driver", "")).lower()
    provider = get_capability_provider(ctx, "output", driver)
    if not isinstance(provider, dict):
        ctx.log("No output driver %s installed" % driver, "ERROR")
        return None

    getter = provider.get("get")
    if not callable(getter):
        ctx.log("Output driver %s cannot get values" % driver, "ERROR")
        return None

    extra = []
    if len(positional) > 1:
        extra = list(positional[1:])

    return getter(ctx, name=name, config=device, positional=extra, **kwargs)


def get_module():
    return {
        "set": set_value,
        "get": get_value
    }
