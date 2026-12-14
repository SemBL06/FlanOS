"""FlanLang comm module actions."""

def get_capability_provider(ctx, kind, name):
    store = ctx.vars.get("_capability_providers", {})
    if not isinstance(store, dict):
        return None

    bucket = store.get(kind, {})
    if not isinstance(bucket, dict):
        return None

    return bucket.get(name)


def load_capability_provider(ctx, kind, name):
    executor = getattr(ctx, "executor", None)
    if executor is None or not hasattr(executor, "ensure_module_loaded"):
        return None

    try:
        executor.ensure_module_loaded(name)
    except:
        return None

    return get_capability_provider(ctx, kind, name)

def scan(ctx, *positional, provider=None, type=None, **kwargs):
    """Runs the scan action and returns its result."""
    if provider is None:
        provider = type
    if provider is None and positional:
        provider = positional[0]

    provider = str(provider or "").lower()
    ref = get_capability_provider(ctx, "comm", provider)
    if not isinstance(ref, dict):
        ref = load_capability_provider(ctx, "comm", provider)
    if not isinstance(ref, dict):
        ctx.log("Unknown comm provider %s" % provider, "ERROR")
        return []

    func = ref.get("scan")
    if not callable(func):
        ctx.log("Comm provider %s cannot scan" % provider, "ERROR")
        return []

    return func(ctx, **kwargs)


def get(ctx, *positional, provider=None, value=None, **kwargs):
    """Runs the get action and returns its result."""
    if provider is None and positional:
        provider = positional[0]
    if value is None and len(positional) > 1:
        value = positional[1]

    provider = str(provider or "").lower()
    ref = get_capability_provider(ctx, "comm", provider)
    if not isinstance(ref, dict):
        ref = load_capability_provider(ctx, "comm", provider)
    if not isinstance(ref, dict):
        ctx.log("Unknown comm provider %s" % provider, "ERROR")
        return None

    func = ref.get("get")
    if not callable(func):
        ctx.log("Comm provider %s cannot get values" % provider, "ERROR")
        return None

    if value is None:
        ctx.log("Missing comm value", "ERROR")
        return None

    return func(ctx, value, **kwargs)


def get_module():
    return {
        "scan": scan,
        "get": get,
    }
