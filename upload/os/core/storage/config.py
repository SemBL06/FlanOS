from core.storage.yaml import load_yaml, save_yaml

CONFIG_PATH = "config/main.yml"

def get_config_path():
    return CONFIG_PATH


def load_main_config(ctx=None):
    if ctx is not None:
        cached = getattr(ctx, "config", None)
        if isinstance(cached, dict):
            return cached

    data = load_yaml(CONFIG_PATH)
    if not isinstance(data, dict):
        data = {}
    if ctx is not None:
        ctx.config = data
    return data


def ensure_main_config(ctx=None, refresh=False):
    if refresh and ctx is not None:
        ctx.config = None
    return load_main_config(ctx)


def save_main_config(data, ctx=None):
    save_yaml(CONFIG_PATH, data)
    if ctx is not None:
        ctx.config = data
