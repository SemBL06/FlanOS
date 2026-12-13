"""MicroPython USB HID support for the optional keyboard and mouse modules."""

KEY_ALIASES = {
    "SUPER": "WINDOWS",
    "GUI": "WINDOWS",
    "WIN": "WINDOWS",
    "CTRL": "CONTROL",
    "RETURN": "ENTER",
    "ESC": "ESCAPE",
    "DEL": "DELETE",
    "UP": "UP_ARROW",
    "DOWN": "DOWN_ARROW",
    "LEFT": "LEFT_ARROW",
    "RIGHT": "RIGHT_ARROW",
    "SPACE": "SPACEBAR"
}

NUMBER_KEYS = {
    "0": "ZERO", "1": "ONE", "2": "TWO", "3": "THREE", "4": "FOUR",
    "5": "FIVE", "6": "SIX", "7": "SEVEN", "8": "EIGHT", "9": "NINE"
}

BUTTON_ALIASES = {"left": 1, "middle": 2, "right": 4}
AUTO_BACKEND = None
AUTO_BACKEND_ERROR = None
HID_STARTUP_TIMEOUT_MS = 5000
HID_REPORT_TIMEOUT_MS = 100
HID_DOCS_URL = "https://flanos.forageek.com"


def sleep_ms(ms):
    import time
    try:
        time.sleep_ms(ms)
    except AttributeError:
        time.sleep(ms / 1000)


def normalize_key_name(value):
    text = str(value).upper()
    text = KEY_ALIASES.get(text, text)
    return NUMBER_KEYS.get(text, text)


def normalize_keys(value):
    if isinstance(value, list):
        result = []
        for item in value:
            result.extend(normalize_keys(item))
        return result
    if value is None:
        return []
    return [normalize_key_name(value)]


def normalize_button(value):
    return "left" if value is None else str(value).lower()


def resolve_keycodes(keys, key_code):
    """Map FlanOS names to micropython-lib keyboard key codes."""
    names = {
        "WINDOWS": "LEFT_UI", "CONTROL": "LEFT_CTRL", "ALT": "LEFT_ALT",
        "SHIFT": "LEFT_SHIFT", "SPACEBAR": "SPACE", "UP_ARROW": "UP",
        "DOWN_ARROW": "DOWN", "LEFT_ARROW": "LEFT", "RIGHT_ARROW": "RIGHT",
        "ZERO": "N0", "ONE": "N1", "TWO": "N2", "THREE": "N3",
        "FOUR": "N4", "FIVE": "N5", "SIX": "N6", "SEVEN": "N7",
        "EIGHT": "N8", "NINE": "N9", "PAGE_UP": "PAGEUP",
        "PAGE_DOWN": "PAGEDOWN", "PRINT_SCREEN": "PRINTSCREEN",
        "NUM_LOCK": "KP_NUM_LOCK", "SCROLL_LOCK": "SCROLL_LOCK"
    }
    result = []
    for key in keys:
        name = names.get(normalize_key_name(key), normalize_key_name(key))
        code = getattr(key_code, name, None)
        if code is None:
            raise ValueError("Unknown HID key: %s" % key)
        result.append(code)
    if len(result) > 6:
        raise ValueError("USB keyboards support at most six simultaneous keys")
    return result


def normalize_keyboard_layout(layout):
    """Return a supported host keyboard layout name."""
    name = str(layout or "us").strip().lower().replace("_", "-")
    aliases = {"qwerty": "us", "belgian": "be", "belgian-azerty": "be", "azerty": "be"}
    name = aliases.get(name, name)
    if name not in ("us", "be"):
        raise ValueError("Unsupported keyboard layout %r (choose 'us' or 'be')" % layout)
    return name


def ascii_key_sequence(text, key_code, layout="us"):
    """Yield USB key reports for printable ASCII in the selected host layout."""
    layout = normalize_keyboard_layout(layout)
    if layout == "be":
        # Belgian AZERTY positions. HID reports physical key positions; Windows
        # turns these into characters according to its active Belgian layout.
        letter_positions = "QWERTYUIOPASDFGHJKLZXCVBN"
        letter_values = "AZERTYUIOPQSDFGHJKLWXCVBN"
        letters = dict((value, position) for value, position in zip(letter_values, letter_positions))
        be_symbols = {
            "&": ("N1", False), "1": ("N1", True), "2": ("N2", True),
            "3": ("N3", True), "4": ("N4", True), "5": ("N5", True),
            "6": ("N6", True), "7": ("N7", True), "8": ("N8", True),
            "9": ("N9", True), "0": ("N0", True),
            "-": ("EQUAL", False), "_": ("EQUAL", True),
            "=": ("SLASH", False), ":": ("DOT", False),
            "/": ("DOT", True), ".": ("COMMA", True),
            "?": ("M", True), "m": ("SEMICOLON", False),
            "M": ("SEMICOLON", True), ";": ("COMMA", False),
        }
        for char in text:
            upper = char.upper()
            if upper in letters and len(char) == 1:
                code = getattr(key_code, letters[upper])
                yield [code] if char.islower() else [key_code.LEFT_SHIFT, code]
            elif char in be_symbols:
                name, shifted = be_symbols[char]
                code = getattr(key_code, name)
                yield [key_code.LEFT_SHIFT, code] if shifted else [code]
            elif char in " \t\r\n":
                yield [key_code.TAB if char == "\t" else key_code.ENTER if char in "\r\n" else key_code.SPACE]
            else:
                raise ValueError("Text character is not supported by the Belgian keyboard layout: %r" % char)
        return

    digits = "1234567890"
    for char in text:
        if "a" <= char <= "z":
            yield [getattr(key_code, char.upper())]
        elif "A" <= char <= "Z":
            yield [key_code.LEFT_SHIFT, getattr(key_code, char)]
        elif char in digits:
            digit_names = "1234567890"
            digit_codes = ("N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9", "N0")
            yield [getattr(key_code, digit_codes[digit_names.index(char)])]
        elif char in "!@#$%^&*()":
            digit_names = "1234567890"
            digit_codes = ("N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9", "N0")
            yield [key_code.LEFT_SHIFT, getattr(key_code, digit_codes["!@#$%^&*()".index(char)])]
        elif char in " \t\r\n":
            yield [key_code.TAB if char == "\t" else key_code.ENTER if char in "\r\n" else key_code.SPACE]
        else:
            unshifted = "-=[]\\;'`,./"
            shifted = "_+{}|:\"~<>?"
            base_names = ("MINUS", "EQUAL", "OPEN_BRACKET", "CLOSE_BRACKET", "BACKSLASH",
                          "SEMICOLON", "QUOTE", "GRAVE", "COMMA", "DOT", "SLASH")
            if char in unshifted:
                yield [getattr(key_code, base_names[unshifted.index(char)])]
            elif char in shifted:
                yield [key_code.LEFT_SHIFT, getattr(key_code, base_names[shifted.index(char)])]
            else:
                raise ValueError("Text character is not supported by the US keyboard layout: %r" % char)


def make_mouse_interface(hid_interface):
    """Build a three-button mouse interface with a signed wheel report."""
    class WheelMouseInterface(hid_interface):
        _REPORT = (
            b"\x05\x01\x09\x02\xa1\x01\x09\x01\xa1\x00"
            b"\x05\x09\x19\x01\x29\x03\x15\x00\x25\x01\x95\x03\x75\x01\x81\x02"
            b"\x95\x01\x75\x05\x81\x01\x05\x01\x09\x30\x09\x31\x09\x38"
            b"\x15\x81\x25\x7f\x75\x08\x95\x03\x81\x06\xc0\xc0"
        )

        def __init__(self):
            super().__init__(self._REPORT, protocol=2, interface_str="FlanOS Mouse")
            self.buttons = 0

        def send_state(self, dx=0, dy=0, wheel=0):
            if not self.is_open():
                raise RuntimeError("USB mouse interface is not open")
            if not self.send_report(bytes((self.buttons, dx & 255, dy & 255, wheel & 255)),
                                    HID_REPORT_TIMEOUT_MS):
                raise RuntimeError("USB mouse report timed out")

        def move_by(self, dx, dy):
            while dx or dy:
                sx = max(-127, min(127, dx))
                sy = max(-127, min(127, dy))
                self.send_state(sx, sy)
                dx -= sx
                dy -= sy

        def scroll_by(self, amount):
            while amount:
                step = max(-127, min(127, amount))
                self.send_state(wheel=step)
                amount -= step

        def set_button(self, button, down):
            if button not in BUTTON_ALIASES:
                raise ValueError("Unknown mouse button: %s" % button)
            mask = BUTTON_ALIASES[button]
            self.buttons = self.buttons | mask if down else self.buttons & ~mask
            self.send_state()

    return WheelMouseInterface


class MicroPythonHIDBackend:
    def __init__(self, usb_device, keyboard_interface, key_code, mouse_interface, layout="us"):
        self.keyboard = keyboard_interface()
        self.mouse = mouse_interface()
        self.key_code = key_code
        self.layout = normalize_keyboard_layout(layout)
        usb_device.init(self.keyboard, self.mouse, builtin_driver=True)
        self._wait_for_interfaces()
        self.held_keys = []

    def _wait_for_interfaces(self):
        import time
        start = time.ticks_ms()
        while not (self.keyboard.is_open() and self.mouse.is_open()):
            if time.ticks_diff(time.ticks_ms(), start) >= HID_STARTUP_TIMEOUT_MS:
                raise RuntimeError("USB HID interfaces did not enumerate within 5 seconds")
            sleep_ms(20)

    def _send_keys(self, codes):
        if not self.keyboard.send_keys(codes, HID_REPORT_TIMEOUT_MS):
            raise RuntimeError("USB keyboard report timed out")

    def keyboard_hold(self, keys):
        for key in normalize_keys(keys):
            if key not in self.held_keys:
                self.held_keys.append(key)
        self._send_keys(resolve_keycodes(self.held_keys, self.key_code))

    def keyboard_release(self, keys):
        release = normalize_keys(keys)
        self.held_keys = [key for key in self.held_keys if key not in release]
        self._send_keys(resolve_keycodes(self.held_keys, self.key_code))

    def keyboard_release_all(self):
        self.held_keys = []
        self._send_keys(())

    def keyboard_type(self, text):
        for codes in ascii_key_sequence(str(text), self.key_code, self.layout):
            self._send_keys(codes)
            self._send_keys(())

    def keyboard_press(self, keys, delay_ms):
        previous = list(self.held_keys)
        self._send_keys(resolve_keycodes(previous + normalize_keys(keys), self.key_code))
        try:
            sleep_ms(delay_ms)
        finally:
            self._send_keys(resolve_keycodes(previous, self.key_code))

    def mouse_move(self, x, y):
        self.mouse.move_by(int(x), int(y))

    def mouse_click(self, button):
        self.mouse_hold(button)
        self.mouse_release(button)

    def mouse_hold(self, button):
        self.mouse.set_button(normalize_button(button), True)

    def mouse_release(self, button):
        self.mouse.set_button(normalize_button(button), False)

    def mouse_release_all(self):
        for button in ("left", "middle", "right"):
            self.mouse.set_button(button, False)

    def mouse_scroll(self, amount):
        self.mouse.scroll_by(int(amount))


def _create_backend(layout="us"):
    try:
        import machine
    except Exception:
        raise RuntimeError(
            "USB HID requires MicroPython rp2 firmware with machine.USBDevice; see %s" % HID_DOCS_URL
        )
    if not hasattr(machine, "USBDevice"):
        raise RuntimeError(
            "firmware lacks machine.USBDevice; use rp2 MicroPython v1.24 or newer; see %s" % HID_DOCS_URL
        )
    try:
        import usb.device
        from usb.device.keyboard import KeyboardInterface, KeyCode
        from usb.device.hid import HIDInterface
    except Exception as error:
        raise RuntimeError(
            "bundled MicroPython HID library is missing or incomplete (%s); copy the latest "
            "sdcard/drivers/ folder or see %s" % (error, HID_DOCS_URL)
        )
    MouseInterface = make_mouse_interface(HIDInterface)
    return MicroPythonHIDBackend(usb.device.get(), KeyboardInterface, KeyCode, MouseInterface, layout)


def _configured_layout(ctx):
    executor = getattr(ctx, "executor", None)
    modules = getattr(executor, "modules", {}) if executor is not None else {}
    config = modules.get("config") if isinstance(modules, dict) else None
    getter = config.get("get") if isinstance(config, dict) else None
    if callable(getter):
        try:
            return getter(ctx, "keyboard.layout") or "us"
        except Exception:
            pass
    return "us"


def get_backend(ctx):
    global AUTO_BACKEND, AUTO_BACKEND_ERROR
    backend = getattr(ctx, "hid", None)
    if backend is not None:
        return backend
    if AUTO_BACKEND is None:
        try:
            layout = normalize_keyboard_layout(_configured_layout(ctx))
            AUTO_BACKEND = _create_backend(layout)
            AUTO_BACKEND_ERROR = None
        except Exception as error:
            AUTO_BACKEND_ERROR = str(error)
    if AUTO_BACKEND is None:
        ctx.log("HID unavailable: %s" % AUTO_BACKEND_ERROR, "ERROR")
        return None
    return AUTO_BACKEND


def perform(ctx, backend, action, *args):
    """Run one HID action and report disconnects or send failures explicitly."""
    try:
        getattr(backend, action)(*args)
    except Exception as error:
        ctx.log("HID unavailable: %s" % error, "ERROR")
        return False
    return True


def get_module():
    # HID is a support driver imported by optional keyboard and mouse modules.
    return {}
