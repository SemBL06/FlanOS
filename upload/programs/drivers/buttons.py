try:
    import machine
except:
    machine = None

import time

from core.storage.config import ensure_main_config

BUTTON_NAMES = ("up", "down", "left", "right")
AUTO_BACKEND = None
AUTO_BACKEND_ERROR = ""


def get_controls_config(ctx):
    config = ensure_main_config(ctx)
    controls = config.get("controls", {})
    if isinstance(controls, dict):
        return controls
    return {}


class MachineButtonBackend:
    def __init__(self, config):
        self.config = config
        self.buttons = {}
        self.previous = {}
        self.released = set()

        buttons_active_low = config.get("buttons_active_low", True)
        try:
            self.debounce_ms = max(0, int(config.get("debounce_ms", 25)))
        except:
            self.debounce_ms = 25

        i = 0
        while i < len(BUTTON_NAMES):
            name = BUTTON_NAMES[i]
            i += 1
            pin = config.get(name)
            if pin is None:
                continue

            pull = machine.Pin.PULL_UP if buttons_active_low else machine.Pin.PULL_DOWN
            self.buttons[name] = machine.Pin(pin, machine.Pin.IN, pull)
            self.previous[name] = self.get_state(name)

    def get_state(self, name):
        button = self.buttons.get(name)
        if button is None:
            return False

        value = button.value()
        active_low = self.config.get("buttons_active_low", True)
        return not bool(value) if active_low else bool(value)

    def get_raw(self, name):
        button = self.buttons.get(name)
        if button is None:
            return None
        try:
            return int(button.value())
        except:
            return None

    def get_value(self, name):
        return self.get_raw(name)

    def poll(self):
        clicked = ""
        self.released = set()
        i = 0
        while i < len(BUTTON_NAMES):
            name = BUTTON_NAMES[i]
            i += 1
            current = self.get_state(name)
            previous = self.previous.get(name, False)

            if current != previous and self.debounce_ms:
                try:
                    time.sleep_ms(self.debounce_ms)
                except:
                    time.sleep(self.debounce_ms / 1000)
                current = self.get_state(name)

            self.previous[name] = current
            if current and not previous and not clicked:
                clicked = name
            if previous and not current:
                self.released.add(name)

        return clicked

    def get_clicked(self):
        return self.poll()

    def get_released(self, name):
        self.poll()
        return name in self.released

    def get_debug_snapshot(self):
        snapshot = {}
        i = 0
        while i < len(BUTTON_NAMES):
            name = BUTTON_NAMES[i]
            i += 1
            snapshot[name] = {
                "raw": self.get_raw(name),
                "pressed": self.get_state(name),
                "previous": bool(self.previous.get(name, False))
            }
        return snapshot

    def get_config_snapshot(self):
        snapshot = {
            "buttons_active_low": bool(self.config.get("buttons_active_low", True))
        }
        for name in BUTTON_NAMES:
            snapshot[name] = self.config.get(name)
        return snapshot


def reset_backend():
    global AUTO_BACKEND, AUTO_BACKEND_ERROR
    AUTO_BACKEND = None
    AUTO_BACKEND_ERROR = ""


def get_backend(ctx):
    global AUTO_BACKEND, AUTO_BACKEND_ERROR

    backend = getattr(ctx, "buttons", None)
    if backend is not None:
        return backend
    if AUTO_BACKEND is not None:
        return AUTO_BACKEND
    if machine is None:
        AUTO_BACKEND_ERROR = "machine unavailable"
        return None

    try:
        AUTO_BACKEND = MachineButtonBackend(get_controls_config(ctx))
        AUTO_BACKEND_ERROR = ""
        return AUTO_BACKEND
    except Exception as e:
        AUTO_BACKEND_ERROR = str(e)
        return None


def get_backend_status(ctx):
    backend = get_backend(ctx)
    if backend is None:
        return {
            "available": False,
            "error": AUTO_BACKEND_ERROR,
            "operations": ["clicked", "pressed", "released", "value"],
            "state": {}
        }

    return {
        "available": True,
        "error": "",
        "operations": ["clicked", "pressed", "released", "value"],
        "config": backend.get_config_snapshot(),
        "state": backend.get_debug_snapshot()
    }


def get_controls_provider(ctx):
    def clicked(context):
        backend = get_backend(context)
        return backend.get_clicked() if backend is not None else ""

    def pressed(context, name=None):
        backend = get_backend(context)
        return bool(backend.get_state(str(name).lower())) if backend is not None and name is not None else False

    def released(context, name=None):
        backend = get_backend(context)
        return bool(backend.get_released(str(name).lower())) if backend is not None and name is not None else False

    def value(context, name=None):
        backend = get_backend(context)
        return backend.get_value(str(name).lower()) if backend is not None and name is not None else None

    def axis(context, name=None):
        return None

    def available(context):
        return get_backend(context) is not None

    return {
        "clicked": clicked,
        "pressed": pressed,
        "released": released,
        "value": value,
        "axis": axis,
        "available": available,
        "debug": get_backend_status,
        "reset": lambda context: (reset_backend() or True)
    }


def get_manifest():
    return {
        "name": "buttons",
        "version": "1.0.0",
        "author": "FlanLang",
        "board": "any",
        "dependencies": [],
        "capabilities": ["controls-provider", "buttons"]
    }
