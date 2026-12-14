import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "os")
sys.path.insert(0, "../sdcard/modules")
sys.path.insert(0, "../sdcard/drivers")
sys.path.insert(0, "../tools")

from core.context import Context
from core.executor import Executor
from core.parser import Parser

import modules.math as math_module
import modules.string as string_module
import modules.display as display_module
import modules.logger as logger_module
import modules.system as system_module
import modules.controls as controls_module
import modules.config as config_module
import modules.data as data_module
import modules.comm as comm_module
import modules.input as input_module
import modules.list as list_module
import modules.output as output_module
import wifi as wifi_module
import comm_bluetooth as bluetooth_module
import website as website_module
import fetch as fetch_module
import keyboard as keyboard_module
import mouse as mouse_module
import hid as hid_driver
import clock as clock_module
import modules.ui_core as ui_core_module
import modules.ui.options as options_module
import modules.ui.description as description_module
from core.storage.yaml import load_yaml, save_yaml
from _csv_storage import append_csv, read_csv
from core.utils.layout import resolve_position, text_start_x
from core.loaders.module_loader import (
    load_builtin_modules,
    load_custom_drivers,
    load_custom_modules,
    read_custom_namespace,
    count_module_files,
    select_module_entries
)
from build_mpy import (
    ARTIFACT_NAME,
    copy_source_tree,
    is_skipped,
    python_sources,
    strip_python_comments_and_docstrings,
    strip_python_file,
)

CSV_MODULE = read_custom_namespace("../sdcard/modules/csv.py").get("get_module")()

import http.client
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


def fake_wifi_scan(ctx, duration=None, seconds=None):
    return [
        {"ssid": "Cool-Wifi", "type": "OPEN", "rssi": -30, "bssid": "B8:27:EB:12:34:56"},
        {"ssid": "Other-Wifi", "type": "WPA2-PSK", "rssi": -55, "bssid": "40:4E:36:AB:CD:EF"}
    ]


def fake_wifi_get(ctx, *positional, network=None):
    if not positional or not isinstance(network, dict):
        return None

    return network.get(positional[0])


def fake_input_get(ctx, name=None, config=None, positional=None, option=None, **kwargs):
    if name == "front_distance" and option == "meter":
        return 1.23
    return 512


def fake_output_set(ctx, name=None, config=None, positional=None, **kwargs):
    state = ctx.vars.get("_fake_output_state", {})
    if not isinstance(state, dict):
        state = {}

    value = {}
    for key in kwargs:
        value[key] = kwargs[key]

    if positional:
        if "on" in positional:
            value["state"] = "on"
        elif "off" in positional:
            value["state"] = "off"

    state[name] = value
    ctx.vars["_fake_output_state"] = state
    return value


def fake_output_get(ctx, name=None, config=None, positional=None, **kwargs):
    state = ctx.vars.get("_fake_output_state", {})
    if not isinstance(state, dict):
        state = {}

    current = state.get(name, {})
    if not isinstance(current, dict):
        return current

    field = kwargs.get("field")
    if isinstance(field, str):
        return current.get(field)
    return current


class FakeHID:
    def __init__(self):
        self.history = []

    def keyboard_hold(self, keys):
        self.history.append(("keyboard_hold", list(keys)))

    def keyboard_release(self, keys):
        self.history.append(("keyboard_release", list(keys)))

    def keyboard_release_all(self):
        self.history.append(("keyboard_release_all",))

    def keyboard_type(self, text):
        self.history.append(("keyboard_type", text))

    def keyboard_press(self, keys, delay):
        self.history.append(("keyboard_press", list(keys), delay))

    def mouse_move(self, x, y):
        self.history.append(("mouse_move", x, y))

    def mouse_click(self, button):
        self.history.append(("mouse_click", button))

    def mouse_hold(self, button):
        self.history.append(("mouse_hold", button))

    def mouse_release(self, button):
        self.history.append(("mouse_release", button))

    def mouse_release_all(self):
        self.history.append(("mouse_release_all",))

    def mouse_scroll(self, amount):
        self.history.append(("mouse_scroll", amount))


def test_hid_driver_helpers():
    import types

    module_names = (
        "usb", "usb.device", "usb.device.core", "usb.device.hid", "usb.device.keyboard"
    )
    missing = object()
    saved_modules = {name: sys.modules.get(name, missing) for name in module_names}
    for name in module_names:
        sys.modules.pop(name, None)
    machine_stub = types.ModuleType("machine")
    micropython_stub = types.ModuleType("micropython")
    micropython_stub.const = lambda value: value
    old_machine = sys.modules.get("machine", missing)
    old_micropython = sys.modules.get("micropython", missing)
    sys.modules["machine"] = machine_stub
    sys.modules["micropython"] = micropython_stub
    try:
        import usb.device
        from usb.device.hid import HIDInterface
        from usb.device.keyboard import KeyboardInterface
        assert callable(usb.device.get)
        assert issubclass(KeyboardInterface, HIDInterface)
    finally:
        for name in module_names:
            sys.modules.pop(name, None)
            if saved_modules[name] is not missing:
                sys.modules[name] = saved_modules[name]
        for name, old_module in (("machine", old_machine), ("micropython", old_micropython)):
            if old_module is missing:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old_module

    code_values = {
        "LEFT_UI": -8, "LEFT_CTRL": -1, "LEFT_SHIFT": -2, "R": 21,
        "A": 4, "B": 5, "C": 6, "D": 7, "E": 8, "F": 9,
        "G": 10, "H": 11, "I": 12, "J": 13, "K": 14, "L": 15,
        "M": 16, "N": 17, "O": 18, "P": 19, "Q": 20, "S": 22,
        "T": 23, "U": 24, "V": 25, "W": 26, "X": 27, "Y": 28,
        "Z": 29, "N1": 30, "N2": 31, "N3": 32, "N4": 33,
        "N5": 34, "N6": 35, "N7": 36, "N8": 37, "N9": 38,
        "N0": 39, "ENTER": 40, "SPACE": 44, "MINUS": 45,
        "EQUAL": 46, "OPEN_BRACKET": 47, "CLOSE_BRACKET": 48,
        "BACKSLASH": 49, "SEMICOLON": 51, "QUOTE": 52, "GRAVE": 53,
        "COMMA": 54, "DOT": 55, "SLASH": 56, "TAB": 43
    }
    fake_key_codes = type("FakeKeyCodes", (), code_values)
    assert hid_driver.resolve_keycodes(["SUPER", "R"], fake_key_codes) == [-8, 21]
    sequence = list(hid_driver.ascii_key_sequence("https://x", fake_key_codes))
    assert sequence[0] == [11]
    assert [fake_key_codes.LEFT_SHIFT, fake_key_codes.SEMICOLON] in sequence
    assert [fake_key_codes.SLASH] in sequence
    class FakeKeyboardInterface:
        def __init__(self):
            self.reports = []

        def send_keys(self, keys, timeout_ms=100):
            self.reports.append((list(keys), timeout_ms))
            return True

    fake_backend = hid_driver.MicroPythonHIDBackend.__new__(hid_driver.MicroPythonHIDBackend)
    fake_backend.keyboard = FakeKeyboardInterface()
    fake_backend.key_code = fake_key_codes
    fake_backend.held_keys = []
    fake_backend.keyboard_hold(["SUPER", "R"])
    fake_backend.keyboard_type("A/")
    assert fake_backend.keyboard.reports[:5] == [
        ([-8, 21], hid_driver.HID_REPORT_TIMEOUT_MS),
        ([-2, 4], hid_driver.HID_REPORT_TIMEOUT_MS),
        ([], hid_driver.HID_REPORT_TIMEOUT_MS),
        ([56], hid_driver.HID_REPORT_TIMEOUT_MS),
        ([], hid_driver.HID_REPORT_TIMEOUT_MS)
    ]
    try:
        list(hid_driver.ascii_key_sequence("é", fake_key_codes))
        raise AssertionError("Non-ASCII keyboard text should be rejected")
    except ValueError:
        pass

    class FakeHIDInterface:
        def __init__(self, report, protocol=None, interface_str=None):
            self.reports = []

        def is_open(self):
            return True

        def send_report(self, report, timeout_ms=100):
            self.reports.append((bytes(report), timeout_ms))
            return True

    mouse_type = hid_driver.make_mouse_interface(FakeHIDInterface)
    fake_mouse = mouse_type()
    fake_mouse.move_by(200, -130)
    fake_mouse.scroll_by(-130)
    fake_mouse.set_button("right", True)
    assert [entry[0] for entry in fake_mouse.reports] == [
        bytes((0, 127, 129, 0)),
        bytes((0, 73, 253, 0)),
        bytes((0, 0, 0, 129)),
        bytes((0, 0, 0, 253)),
        bytes((4, 0, 0, 0))
    ]
    assert all(entry[1] == hid_driver.HID_REPORT_TIMEOUT_MS for entry in fake_mouse.reports)

    old_backend = hid_driver.AUTO_BACKEND
    old_error = hid_driver.AUTO_BACKEND_ERROR
    old_factory = hid_driver._create_backend
    try:
        hid_driver.AUTO_BACKEND = None
        hid_driver.AUTO_BACKEND_ERROR = None
        hid_driver._create_backend = lambda: (_ for _ in ()).throw(RuntimeError("missing usb.device"))
        ctx = Context()
        assert keyboard_module.print_text(ctx, "hello") is None
        assert any("HID unavailable" in entry for entry in ctx.logs)
        assert "_keyboard_last" not in ctx.vars
    finally:
        hid_driver.AUTO_BACKEND = old_backend
        hid_driver.AUTO_BACKEND_ERROR = old_error
        hid_driver._create_backend = old_factory


class FakeButtons:
    def __init__(self):
        self.clicked = ["left", "down", "left", "down", "down", "right", "down", "left", "right"]
        self.states = {
            "up": False,
            "down": False,
            "left": False,
            "right": False
        }

    def get_clicked(self):
        if not self.clicked:
            return ""
        return self.clicked.pop(0)

    def get_state(self, name):
        return bool(self.states.get(name, False))

    def get_released(self, name):
        return False

    def get_value(self, name):
        return int(self.get_state(name))

    def get_debug_snapshot(self):
        return {name: {"pressed": self.get_state(name)} for name in self.states}

    def get_config_snapshot(self):
        return {}


def fake_controls_provider(ctx):
    backend = ctx.buttons
    return {
        "clicked": lambda context: backend.get_clicked(),
        "pressed": lambda context, name=None: backend.get_state(name),
        "released": lambda context, name=None: backend.get_released(name),
        "value": lambda context, name=None: backend.get_value(name),
        "axis": lambda context, name=None: None,
        "available": lambda context: True,
        "debug": lambda context: {"available": True, "operations": ["clicked", "pressed", "released", "value"]},
        "reset": lambda context: True
    }


class FakeScriptRunner:
    def __init__(self):
        self.called = []

    def __call__(self, path):
        self.called.append(path)


class JsonHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/json":
            body = json.dumps({"weather": {"temp": 12}, "source": "local"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/updates":
            body = json.dumps({
                "modules": {
                    "wifi": {"version": "1.2.0", "url": "https://example.com/wifi.py"},
                    "fetch": {"version": "1.0.0", "url": "https://example.com/fetch.py"}
                }
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path != "/json":
            self.send_response(404)
            self.end_headers()
            return

    def do_POST(self):
        if self.path != "/json":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        data = json.loads(raw.decode())
        body = json.dumps({"received": data, "ok": True}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def run():
    test_hid_driver_helpers()
    assert select_module_entries(["demo.mpy", "demo.py", "_private.py", "notes.txt"]) == [
        ("demo.py", "demo")
    ]
    assert select_module_entries(["demo.mpy"]) == [("demo.mpy", "demo")]

    with tempfile.TemporaryDirectory() as temp_dir:
        module_dir = Path(temp_dir)
        (module_dir / "one.py").write_text("", encoding="utf-8")
        (module_dir / "two.mpy").write_bytes(b"M\x06")
        (module_dir / "_private.py").write_text("", encoding="utf-8")
        assert count_module_files(str(module_dir)) == 2

        assert ARTIFACT_NAME == "flanos-mpy-default"
        assert is_skipped(Path("__pycache__") / "module.py")
        assert is_skipped(Path("config") / "main.yml")
        assert not is_skipped(Path("scripts") / "main.fl")
        source_with_docs = '"""Keep this out."""\n# remove me\nvalue = "# keep me"\n'
        stripped = strip_python_comments_and_docstrings(source_with_docs)
        assert "Keep this out" not in stripped
        assert "remove me" not in stripped
        assert 'value = "# keep me"' in stripped
        compile(stripped, "staged.py", "exec")

        source_root = module_dir / "source"
        target_root = module_dir / "staged"
        source_root.mkdir()
        original_python = '"""Documentation."""\n# source comment\nvalue = 1\n'
        (source_root / "sample.py").write_text(original_python, encoding="utf-8")
        (source_root / "readme.txt").write_text("# preserve", encoding="utf-8")
        copy_source_tree(source_root, target_root)
        strip_python_file(target_root / "sample.py")
        assert (source_root / "sample.py").read_text(encoding="utf-8") == original_python
        assert "Documentation" not in (target_root / "sample.py").read_text(encoding="utf-8")
        assert (target_root / "readme.txt").read_text(encoding="utf-8") == "# preserve"

        upload_tree = module_dir / "upload"
        (upload_tree / "os").mkdir(parents=True)
        (upload_tree / "main.py").write_text("", encoding="utf-8")
        (upload_tree / "os" / "boot.py").write_text("", encoding="utf-8")
        sources = list(python_sources(upload_tree, "upload"))
        assert [(path.relative_to(upload_tree).as_posix(), relative.as_posix()) for path, relative in sources] == [
            ("os/boot.py", "os/boot.py")
        ]

    original_main_config = load_yaml("config/main.yml")
    expected_ssid = ""
    if isinstance(original_main_config, dict):
        expected_ssid = original_main_config.get("wifi", {}).get("SSID", "")
        working_main_config = dict(original_main_config)
    else:
        working_main_config = {}

    working_main_config["input"] = {
        "front_distance": {
            "driver": "fake_sensor",
            "pin": 1
        }
    }
    working_main_config["output"] = {
        "led": {
            "driver": "fake_output",
            "pin": 2
        }
    }
    working_main_config["fetch"] = {
        "updates_url": "http://127.0.0.1:8092/updates"
    }
    save_yaml("config/main.yml", working_main_config)
    data_file_exists = os.path.exists("../sdcard/scripts/data.yml")
    original_data = load_yaml("../sdcard/scripts/data.yml")
    custom_override_path = "programs/modules/string.py"
    custom_broken_path = "programs/modules/broken.py"
    dependent_module_path = "programs/modules/aaa_dependent.py"
    dependency_module_path = "programs/modules/zzz_dependency.py"
    storage_yaml_path = "../sdcard/scripts/storage_regression.yml"
    storage_csv_path = "../sdcard/scripts/storage_regression.csv"
    path_restore_script = "../sdcard/scripts/path_restore.fl"
    json_server = None
    try:
        json_server = HTTPServer(("127.0.0.1", 8092), JsonHandler)
        json_thread = threading.Thread(target=json_server.serve_forever)
        json_thread.daemon = True
        json_thread.start()

        try:
            with open("../sdcard/scripts/networks.csv", "w") as f:
                f.write("")
        except:
            pass

        try:
            with open("../sdcard/scripts/website/data.csv", "w") as f:
                f.write("")
        except:
            pass

        ctx = Context(app_path="../sdcard/scripts", data_path="../sdcard/scripts")
        executor = Executor(ctx)
        ctx.executor = executor
        ctx.programs_path = "programs"
        ctx.sd_path = "../sdcard"
        ctx.hid = FakeHID()
        ctx.buttons = FakeButtons()
        fake_runner = FakeScriptRunner()
        executor.execute_script = fake_runner

        executor.register_module("math", math_module.get_module())
        executor.register_module("string", string_module.get_module())
        executor.register_module("display", display_module.get_module())
        executor.register_module("log", logger_module.get_module())
        executor.register_module("system", system_module.get_module())
        executor.register_module("controls", controls_module.get_module())
        executor.register_module("ui", ui_core_module.get_module())
        executor.register_module("config", config_module.get_module())
        executor.register_module("csv", CSV_MODULE)
        executor.register_module("data", data_module.get_module())
        executor.register_module("comm", comm_module.get_module())
        executor.register_module("input", input_module.get_module())
        executor.register_module("output", output_module.get_module())
        executor.register_module("list", list_module.get_module())
        executor.register_module("fetch", fetch_module.get_module())
        executor.register_module("keyboard", keyboard_module.get_module())
        executor.register_module("mouse", mouse_module.get_module())
        executor.register_module("clock", clock_module.get_module())
        executor.register_module("options", options_module.get_module())
        executor.register_module("description", description_module.get_module())
        executor.register_module("wifi", {
            "scan": fake_wifi_scan,
            "get": wifi_module.get
        })
        executor.register_module("bluetooth", {
            "get": bluetooth_module.get
        })
        ctx.vars["_capability_providers"] = {
            "comm": {
                "wifi": {
                    "scan": fake_wifi_scan,
                    "get": wifi_module.get
                },
                "bluetooth": {
                    "get": bluetooth_module.get
                }
            },
            "input": {
                "fake_sensor": {
                    "get": fake_input_get
                }
            },
            "output": {
                "fake_output": {
                    "set": fake_output_set,
                    "get": fake_output_get
                }
            }
        }
        ctx.vars["_providers"] = {"controls": fake_controls_provider(ctx)}
        controls_provider = ctx.vars["_providers"]["controls"]
        ctx.vars["_providers"] = {}
        assert controls_module.available(ctx) is False
        assert controls_module.clicked(ctx) == ""
        assert controls_module.value(ctx, name="left") is None
        assert controls_module.axis(ctx, name="x") is None
        ctx.vars["_providers"] = {"controls": controls_provider}
        ctx.vars["_module_manifests"] = {
            "wifi": {"version": "0.9.0"},
            "fetch": {"version": "1.0.0"}
        }

        parser = Parser()
        assert parser.parse_line("event system start") == {
            "type": "event",
            "module": "system",
            "action": "start"
        }
        assert parser.parse_line("settings get")["type"] == "command"
        source = [
            'set total to (math add a=1 b=1)',
            'set loose_total to (math add 3 4)',
            'log info (string concat a="Result: " b=total)',
            'set total_msg to (string concat a="Nested: " b=(math add a=2 b=3))',
            'set loop_count to 0',
            'while on',
            '    set loop_count to (math add loop_count 1)',
            '    if loop_count == 2',
            '        skip',
            '    end',
            '    if loop_count == 4',
            '        stop',
            '    end',
            '    set loop_seen to (list add items=loop_seen value=loop_count)',
            'end',
            'if 1 == 2',
            '    set branch to "if"',
            'else',
            '    set branch to "else"',
            'end',
            'set scan to (comm wifi scan seconds=2)',
            'foreach i in 1-3',
            '    set counted_last to i',
            'end',
            'foreach wifi in scan',
            '    set name to (comm wifi get value=ssid network=wifi)',
            'end',
            'set selected to (ui options list=scan field=ssid selected=0)',
            'set ui_description_value to (ui description text=selected title="Network Info")',
            'set selected_ssid to selected.ssid',
            'set selected_security to selected.type',
            'set first_scan_ssid to scan.0.ssid',
            'set greeting to "Hello {selected.ssid}"',
            'set joined_loose to (string concat "SSID: " selected.ssid)',
            'set wifi_vendor to (comm wifi get value=vendor network=selected)',
            'set ble_vendor to (comm bluetooth get value=vendor device=btdevice)',
            'set current_ssid to (data get file="main" path="wifi.SSID")',
            'data save file="main" path="wifi.SSID" value="LabWifi"',
            'set updated_ssid_positional to (data get "main" "wifi.SSID")',
            'set updated_ssid to (data get file="main" path="wifi.SSID")',
            'set puddings to (list add value="vanilla")',
            'set puddings to (list add items=puddings value="chocolate")',
            'set puddings to (list add puddings "banana")',
            'set has_chocolate to (list contains items=puddings value="chocolate")',
            'set second_pudding to (list get items=puddings index=1)',
            'set pudding_count to (list length items=puddings)',
            'set puddings_without_chocolate to (list remove items=puddings value="chocolate")',
            'set saved_name to (data save file="data" path="session.network.name" value=selected.ssid)',
            'set nested_name to (data get file="data" path="session.network.name")',
            'set saved_bssid to (data save file="data" path="session.network.bssid" value=selected.bssid)',
            'set names_list to (data append file="data" path="session.network.names" value=selected.ssid)',
            'csv append "networks.csv" scan',
            'set first_network to (csv get "networks.csv" 1)',
            'set named_network to (csv get "networks.csv" "ssid" "Cool-Wifi")',
            'set first_network_loose to (csv get row=1 file="networks.csv")',
            'set named_network_loose to (csv get name="Cool-Wifi" header="ssid" file="networks.csv")',
            'set weather to (fetch get url="http://127.0.0.1:8092/json" max_bytes=2048)',
            'set weather_temp to (fetch get url="http://127.0.0.1:8092/json" path="weather.temp" max_bytes=2048)',
            'set payload to selected',
            'set posted to (fetch post url="http://127.0.0.1:8092/json" value=payload max_bytes=2048)',
            'set posted_ok to posted.ok',
            'set posted_ssid to (fetch post url="http://127.0.0.1:8092/json" value=payload path="received.ssid" max_bytes=2048)',
            'set fetch_status to (fetch status)',
            'set fetch_ok to (fetch status ok)',
            'set fetch_header_type to (fetch header name="Content-Type")',
            'set updates to (fetch get updates url="http://127.0.0.1:8092/updates")',
            'set fetch_listener to (fetch listen port=8093 path="/trigger-led")',
            'set display_result to (display print text=selected.ssid)',
            'set log_result to (log info text=selected.ssid)',
            'set print_result to (display print "SSID: {selected_ssid}")',
            'set printed_log to (log info "Hello {selected.ssid}")',
            'set warned_log to (log warn "Careful {selected.ssid}")',
            'set debugged_log to (log debug "Debug {selected.ssid}")',
            'set cleared to (display clear)',
            'set inverted to (display invert)',
            'set shape_result to (display shapes BOX text="Hello" x=center y=top)',
            'set image_result to (display image image="../sdcard/scripts/website/Resources/Website1/index.png" position=top_right)',
            'set list_display to (display print scan)',
            'set left_value to (controls value name=left)',
            'set left_pressed to (controls pressed state=left)',
            'set left_released to (controls released state=left)',
            'set control_axis to (controls axis name=x)',
            'set control_debug to (controls debug)',
            'if (controls clicked) == left',
            '    set cursor_pick to (system cursor position)',
            'end',
            'if (controls clicked) == down',
            '    options move direction=down',
            'end',
            'set cursor_after_move to (system cursor position)',
            'set cursor_index to (system cursor index)',
            'set script_menu to (system scripts)',
            'set ui_menu_state to (ui options list=script_menu field=name selected=0)',
            'set ui_menu_back to (ui description text=ui_menu_state title="Menu Item")',
            'options show items=script_menu field=name selected=0',
            'system run selected',
            'system run script="/sd/scripts/test2/main.fl"',
            'set menu_state to (options interact items=script_menu field=name selected=0)',
            'set menu_state to (options interact run=true)',
            'set menu_back to (options interact)',
            'set sensor_reading to (input get front_distance option=meter)',
            'output set led on',
            'set led_pwm to (output set led pwm=128)',
            'set led_pwm_value to (output get led field="pwm")',
            'set clock_day_text to (clock get day text)',
            'set clock_month_text to (clock get month text)',
            'keyboard hold key=SUPER key=r',
            'keyboard print text="https://google.com/"',
            'keyboard press key=ENTER',
            'keyboard release key=SUPER key=r',
            'mouse move x=1000 y=200',
            'mouse move position="top right"',
            'mouse click type=right',
            'mouse scroll amount=-2'
        ]

        ctx.vars["btdevice"] = {
            "name": "Pi Sensor",
            "addr": "B8:27:EB:AA:BB:CC"
        }

        instructions = []
        for line in source:
            parsed = parser.parse_line(line)
            if parsed:
                instructions.append(parsed)

        executor.execute(instructions)

        listen_conn = http.client.HTTPConnection("127.0.0.1", 8093, timeout=5)
        listen_payload = json.dumps({"player": "SemBL"}).encode()
        listen_conn.request(
            "POST",
            "/trigger-led",
            listen_payload,
            {"Content-Type": "application/json", "Content-Length": str(len(listen_payload))}
        )
        listen_response = listen_conn.getresponse()
        listen_body = listen_response.read().decode()
        listen_conn.close()

        ctx.vars["listen_status_code"] = listen_response.status
        ctx.vars["listen_body_text"] = listen_body
        ctx.vars["listen_last_payload"] = fetch_module.listen(ctx, "get")
        ctx.vars["listen_last_player"] = fetch_module.listen(ctx, "get", field="player")
        ctx.vars["listen_status"] = fetch_module.listen(ctx, "status")
        fetch_module.listen(ctx, "stop")

        assert ctx.vars["total"] == 2
        assert ctx.vars["loose_total"] == 7
        assert ctx.vars["total_msg"] == "Nested: 5"
        assert ctx.vars["loop_count"] == 4
        assert ctx.vars["loop_seen"] == [1, 3]
        assert ctx.vars["branch"] == "else"
        assert isinstance(ctx.vars["scan"], list)
        assert ctx.vars["counted_last"] == 3
        assert ctx.vars["scan"][0]["ssid"] == "Cool-Wifi"
        assert ctx.vars["name"] == "Other-Wifi"
        assert ctx.vars["selected"]["ssid"] == "Cool-Wifi"
        assert ctx.vars["ui_description_value"]["ssid"] == "Cool-Wifi"
        assert ctx.vars["selected_ssid"] == "Cool-Wifi"
        assert ctx.vars["selected_security"] == "OPEN"
        assert ctx.vars["first_scan_ssid"] == "Cool-Wifi"
        assert ctx.vars["greeting"] == "Hello Cool-Wifi"
        assert ctx.vars["joined_loose"] == "SSID: Cool-Wifi"
        assert ctx.vars["wifi_vendor"] == "Raspberry Pi"
        assert ctx.vars["ble_vendor"] == "Raspberry Pi"
        assert ctx.vars["current_ssid"] == expected_ssid
        assert ctx.vars["updated_ssid_positional"] == "LabWifi"
        assert ctx.vars["updated_ssid"] == "LabWifi"
        assert ctx.vars["puddings"] == ["vanilla", "chocolate", "banana"]
        assert ctx.vars["has_chocolate"] is True
        assert ctx.vars["second_pudding"] == "chocolate"
        assert ctx.vars["pudding_count"] == 3
        assert ctx.vars["puddings_without_chocolate"] == ["vanilla", "banana"]
        assert ctx.vars["saved_name"] == "Cool-Wifi"
        assert ctx.vars["nested_name"] == "Cool-Wifi"
        assert ctx.vars["saved_bssid"] == "B8:27:EB:12:34:56"
        assert ctx.vars["names_list"] == ["Cool-Wifi"]
        assert ctx.vars["first_network"]["ssid"] == "Cool-Wifi"
        assert ctx.vars["named_network"]["ssid"] == "Cool-Wifi"
        assert ctx.vars["first_network_loose"]["ssid"] == "Cool-Wifi"
        assert ctx.vars["named_network_loose"]["ssid"] == "Cool-Wifi"
        assert ctx.vars["weather"]["weather"]["temp"] == 12
        assert ctx.vars["weather_temp"] == 12
        assert ctx.vars["posted_ok"] is True
        assert ctx.vars["posted_ssid"] == "Cool-Wifi"
        assert ctx.vars["fetch_status"] == 200
        assert ctx.vars["fetch_ok"] is True
        assert "application/json" in ctx.vars["fetch_header_type"]
        assert len(ctx.vars["updates"]) == 1
        assert ctx.vars["updates"][0]["name"] == "wifi"
        assert ctx.vars["updates"][0]["version"] == "1.2.0"
        assert ctx.vars["fetch_listener"] == "online"
        assert ctx.vars["listen_status_code"] == 200
        assert "success" in ctx.vars["listen_body_text"]
        assert ctx.vars["listen_last_payload"]["player"] == "SemBL"
        assert ctx.vars["listen_last_player"] == "SemBL"
        assert ctx.vars["listen_status"] == "online"
        assert ctx.vars["display_result"] == "Cool-Wifi"
        assert ctx.vars["log_result"] == "Cool-Wifi"
        assert ctx.vars["print_result"] == "SSID: Cool-Wifi"
        assert ctx.vars["printed_log"] == "Hello Cool-Wifi"
        assert ctx.vars["warned_log"] == "Careful Cool-Wifi"
        assert ctx.vars["debugged_log"] == "Debug Cool-Wifi"
        assert ctx.vars["cleared"] is True
        assert ctx.vars["inverted"] is True
        assert ctx.vars["shape_result"]["shape"] == "BOX"
        assert ctx.vars["shape_result"]["x"] == 5
        assert ctx.vars["shape_result"]["y"] == 0
        assert ctx.vars["image_result"]["x"] == 15
        assert ctx.vars["image_result"]["y"] == 0
        assert ctx.vars["list_display"] == ctx.vars["scan"]
        assert ctx.vars["left_value"] == 0
        assert ctx.vars["left_pressed"] is False
        assert ctx.vars["left_released"] is False
        assert ctx.vars["control_axis"] is None
        assert ctx.vars["control_debug"]["available"] is True
        assert ctx.vars["_description_last"]["title"] is None
        assert ctx.vars["_description_last"]["lines"] == []
        assert ctx.vars["_options_last"] == []
        assert ctx.vars["cursor_pick"]["ssid"] == "Cool-Wifi"
        assert ctx.vars["cursor_after_move"]["ssid"] == "Other-Wifi"
        assert ctx.vars["cursor_index"] == 1
        assert ctx.vars["ui_menu_state"]["name"] == ctx.vars["script_menu"][1]["name"]
        assert ctx.vars["ui_menu_back"] == "back"
        assert len(fake_runner.called) == 3
        assert fake_runner.called[0] == ctx.vars["script_menu"][0]["path"]
        assert fake_runner.called[1] == "/sd/scripts/test2/main.fl"
        assert fake_runner.called[2] == ctx.vars["menu_state"]["path"]
        assert ctx.vars["menu_state"]["name"] == ctx.vars["script_menu"][1]["name"]
        assert ctx.vars["menu_back"] == "back"
        assert ctx.vars["sensor_reading"] == 1.23
        assert ctx.vars["led_pwm"]["pwm"] == 128
        assert ctx.vars["led_pwm_value"] == 128
        assert isinstance(ctx.vars["clock_day_text"], str) and ctx.vars["clock_day_text"] != ""
        assert isinstance(ctx.vars["clock_month_text"], str) and ctx.vars["clock_month_text"] != ""
        assert ctx.hid.history[0] == ("keyboard_hold", ["WINDOWS", "R"])
        assert ctx.hid.history[1] == ("keyboard_type", "https://google.com/")
        assert ctx.hid.history[2] == ("keyboard_press", ["ENTER"], 40)
        assert ctx.hid.history[3] == ("keyboard_release", ["WINDOWS", "R"])
        assert ctx.hid.history[4] == ("mouse_move", 1000, 200)
        assert ctx.hid.history[5] == ("mouse_move", 4000, -4000)
        assert ctx.hid.history[6] == ("mouse_click", "right")
        assert ctx.hid.history[7] == ("mouse_scroll", -2)
        assert any("Result: 2" in log for log in ctx.logs)
        assert any("[WARN] Careful Cool-Wifi" in log for log in ctx.logs)
        assert any("[DEBUG] Debug Cool-Wifi" in log for log in ctx.logs)
        assert text_start_x("Hello") == 5
        assert resolve_position(position="top_right", text="Hello") == {"x": 11, "y": 0}
        assert resolve_position(x="center", y="bottom", text="Hello") == {"x": 5, "y": 7}

        storage_value = {
            "empty_list": [],
            "empty_dict": {},
            "message": "first line\nsecond line"
        }
        save_yaml(storage_yaml_path, storage_value)
        assert load_yaml(storage_yaml_path) == storage_value

        append_csv(storage_csv_path, {
            "literal_pipe": "A|B",
            "multiline": "first line\nsecond line",
            "items": ["A", "B|C"]
        })
        storage_rows = read_csv(storage_csv_path)
        assert storage_rows[0]["literal_pipe"] == "A|B"
        assert storage_rows[0]["multiline"] == "first line\nsecond line"
        assert storage_rows[0]["items"] == ["A", "B|C"]

        with open(path_restore_script, "w") as f:
            f.write("# path restoration regression\n")
        path_ctx = Context(app_path="parent/app", data_path="parent/data")
        path_executor = Executor(path_ctx)
        path_ctx.executor = path_executor
        path_executor.execute_script(path_restore_script)
        assert path_ctx.app_path == "parent/app"
        assert path_ctx.data_path == "parent/data"

        website_ctx = Context(
            app_path="../sdcard/scripts/website",
            data_path="../sdcard/scripts/website"
        )
        website_executor = Executor(website_ctx)
        website_ctx.executor = website_executor
        website_executor.register_module("website", website_module.get_module())
        website_executor.register_module("csv", CSV_MODULE)

        result = website_module.start(website_ctx, port=8091, website="Website1")
        assert result == "online"
        assert website_module.status(website_ctx) == "online"
        assert website_executor.resolve("website.status") == "online"
        assert website_executor.resolve("website.get")["website"] == "Website1"

        sleep = getattr(__import__("time"), "sleep")
        sleep(0.2)

        conn = http.client.HTTPConnection("127.0.0.1", 8091, timeout=5)
        conn.request(
            "POST",
            "/submit",
            "pudding=Ofcourse+I+do%21&name=Sem&texture=smooth&kindofpudding=vanilla&likeness=100&toppings=sprinkles&toppings=cherries&favoriteflavors=vanilla&favoriteflavors=banana",
            {"Content-Type": "application/x-www-form-urlencoded"}
        )
        response = conn.getresponse()
        assert response.status == 303
        conn.close()

        sleep(0.2)

        saved = read_csv("../sdcard/scripts/website/data.csv")
        assert saved[0]["pudding"] == "Ofcourse I do!"
        assert saved[0]["name"] == "Sem"
        assert saved[0]["texture"] == "smooth"
        assert saved[0]["kindofpudding"] == "vanilla"
        assert saved[0]["likeness"] == 100
        assert saved[0]["toppings"] == ["sprinkles", "cherries"]
        assert saved[0]["favoriteflavors"] == ["vanilla", "banana"]
        assert website_module.get(website_ctx, "clients") >= 1
        assert website_executor.resolve("website.clients") >= 1
        assert website_executor.resolve("website.port") == 8091
        assert website_module.stop(website_ctx) == "offline"
        with open(custom_override_path, "w") as f:
            f.write(
                'def get_module():\n'
                '    return {"concat": lambda ctx, a=None, b=None: "OVERRIDE"}\n'
                '\n'
                'def get_manifest():\n'
                '    return {"name": "string", "version": "9.9.9", "author": "Override", "board": "any", "dependencies": [], "capabilities": ["override"]}\n'
            )

        with open(custom_broken_path, "w") as f:
            f.write(
                'def get_module():\n'
                '    return {"ping": lambda ctx: "broken"}\n'
                '\n'
                'def get_manifest():\n'
                '    return {"name": "broken", "dependencies": "not-a-list"}\n'
            )

        with open(dependent_module_path, "w") as f:
            f.write(
                'def get_module():\n'
                '    return {"ping": lambda ctx: "dependent"}\n'
                '\n'
                'def get_manifest():\n'
                '    return {"name": "aaa_dependent", "dependencies": ["zzz_dependency"]}\n'
            )

        with open(dependency_module_path, "w") as f:
            f.write(
                'def get_module():\n'
                '    return {"ping": lambda ctx: "dependency"}\n'
                '\n'
                'def get_manifest():\n'
                '    return {"name": "zzz_dependency", "dependencies": []}\n'
            )

        loader_ctx = Context(app_path="programs", data_path="programs", max_logs=128)
        loader_executor = Executor(loader_ctx)
        loader_ctx.executor = loader_executor
        load_builtin_modules(loader_executor, loader_ctx)
        assert "fetch" not in loader_executor.modules
        assert "wifi" not in loader_executor.modules
        assert "bluetooth" not in loader_executor.modules
        assert "keyboard" not in loader_executor.modules
        assert "mouse" not in loader_executor.modules
        assert "website" not in loader_executor.modules
        assert "clock" not in loader_executor.modules
        assert "comm" not in loader_executor.modules
        assert "ui" in loader_executor.modules
        assert "controls" in loader_executor.modules
        assert "comm" in loader_ctx.vars["_lazy_modules"]
        assert "data" in loader_ctx.vars["_lazy_modules"]
        assert "math" in loader_ctx.vars["_lazy_modules"]
        internal_config = dict(original_main_config)
        internal_config["drivers"] = dict(original_main_config.get("drivers", {}))
        internal_config["drivers"]["path"] = "programs/drivers"
        internal_config["modules"] = dict(original_main_config.get("modules", {}))
        internal_config["modules"]["path"] = "programs/modules"

        sd_config = dict(original_main_config)
        sd_driver_config = dict(original_main_config)
        sd_driver_config["drivers"] = dict(original_main_config.get("drivers", {}))
        sd_driver_config["drivers"]["path"] = "../sdcard/drivers"
        sd_config["modules"] = dict(original_main_config.get("modules", {}))
        sd_config["modules"]["path"] = "../sdcard/modules"

        loaded_drivers = load_custom_drivers(loader_executor, loader_ctx, internal_config)
        loaded_sd_drivers = load_custom_drivers(loader_executor, loader_ctx, sd_driver_config)
        loaded_internal = load_custom_modules(loader_executor, loader_ctx, internal_config)
        loaded_sd = load_custom_modules(loader_executor, loader_ctx, sd_config)
        loaded_custom = loaded_internal + loaded_sd

        assert "sd_spi" in loaded_drivers
        assert "buttons" in loaded_drivers
        assert "hid" in loaded_sd_drivers
        assert "ultrasonic" in loaded_sd_drivers
        assert "dht11" in loaded_sd_drivers
        assert "pn532" in loaded_sd_drivers
        assert any(name in loaded_sd_drivers for name in ("lcd_i2c", "oled"))
        assert "demo" in loaded_custom
        assert "aaa_dependent" in loaded_custom
        assert "zzz_dependency" in loaded_custom
        assert "fetch" in loaded_custom
        assert "csv" in loaded_custom
        assert "wifi" in loaded_custom
        assert "bluetooth" in loaded_custom
        assert "keyboard" in loaded_custom
        assert "mouse" in loaded_custom
        assert "website" in loaded_custom
        assert "clock" in loaded_custom
        assert "demo" in loader_executor.modules
        assert "lcd_i2c" not in loader_executor.modules
        assert "oled" not in loader_executor.modules
        assert "dht11" not in loader_executor.modules
        assert "pn532" not in loader_executor.modules
        assert "ultrasonic" not in loader_executor.modules
        assert "sd_spi" in loader_executor.modules
        assert "wifi" not in loader_executor.modules
        assert "bluetooth" not in loader_executor.modules
        assert "csv" not in loader_executor.modules
        assert "wifi" not in loader_ctx.vars["_capability_providers"].get("comm", {})
        assert "bluetooth" not in loader_ctx.vars["_capability_providers"].get("comm", {})
        assert loader_executor.ensure_module_loaded("csv") is True
        assert "csv" in loader_executor.modules
        assert loader_executor.evaluate_expression("demo ping") == "pong"
        assert loader_executor.evaluate_expression("aaa_dependent ping") == "dependent"
        assert loader_executor.resolve("demo.status") == "ready"
        assert loader_ctx.vars["_display_provider_name"] in ("lcd_i2c", "oled")
        assert loader_ctx.vars["_controls_provider_name"] == "buttons"
        assert "controls" in loader_ctx.vars["_providers"]
        assert "ultrasonic" in loader_ctx.vars["_capability_providers"]["input"]
        assert "dht11" in loader_ctx.vars["_capability_providers"]["input"]
        assert "pn532" in loader_ctx.vars["_capability_providers"]["input"]
        assert loader_executor.evaluate_expression("comm wifi scan") == []
        assert "wifi" in loader_executor.modules
        assert "wifi" in loader_ctx.vars["_capability_providers"]["comm"]
        assert "bluetooth" not in loader_executor.modules
        assert loader_executor.evaluate_expression("comm bluetooth scan") == []
        assert "bluetooth" in loader_executor.modules
        assert "bluetooth" in loader_ctx.vars["_capability_providers"]["comm"]
        assert loader_executor.evaluate_expression("comm missing scan") == []
        assert any("Unknown comm provider missing" in log for log in loader_ctx.logs)
        assert loader_executor.evaluate_expression("clock get day") is not None
        assert loader_executor.evaluate_expression("fetch status") is None
        assert loader_executor.evaluate_expression("display clear") is True
        assert loader_executor.evaluate_expression('display print text="Hello LCD" x=center y=0') == "Hello LCD"
        assert isinstance(loader_ctx.vars["_display_last"], list)
        assert loader_ctx.vars["_display_last"][0]["y"] == 0
        assert loader_ctx.vars["_module_manifests"]["demo"]["version"] == "1.0.0"
        assert loader_ctx.vars["_module_manifests"]["demo"]["author"] == "FlanLang"
        assert loader_ctx.vars["_module_manifests"]["demo"]["capabilities"] == ["example", "custom-module"]
        if "lcd_i2c" in loader_ctx.vars["_module_manifests"]:
            assert loader_ctx.vars["_module_manifests"]["lcd_i2c"]["capabilities"] == ["display-provider", "i2c", "lcd"]
        assert loader_ctx.vars["_module_manifests"]["fetch"]["capabilities"] == ["network", "http", "extension-module"]
        assert loader_ctx.vars["_module_sources"]["string"] == "builtin:modules.string"
        assert loader_executor.evaluate_expression('string concat a="A" b="B"') == "AB"
        assert "broken" not in loader_executor.modules
        assert any("Skipping module override for string" in log for log in loader_ctx.logs)
        assert any("Invalid manifest field dependencies for module broken" in log for log in loader_ctx.logs)

        print("Self-test passed")
    finally:
        try:
            json_server.shutdown()
        except:
            pass
        try:
            json_server.server_close()
        except:
            pass
        save_yaml("config/main.yml", original_main_config)
        if data_file_exists:
            save_yaml("../sdcard/scripts/data.yml", original_data)
        else:
            try:
                os.remove("../sdcard/scripts/data.yml")
            except:
                pass
        try:
            os.remove("../sdcard/scripts/networks.csv")
        except:
            pass
        try:
            os.remove("../sdcard/scripts/website/data.csv")
        except:
            pass
        try:
            os.remove(custom_override_path)
        except:
            pass
        try:
            os.remove(custom_broken_path)
        except:
            pass
        for module_path in (dependent_module_path, dependency_module_path):
            try:
                os.remove(module_path)
            except:
                pass
        for temporary_path in (storage_yaml_path, storage_csv_path, path_restore_script):
            try:
                os.remove(temporary_path)
            except:
                pass


if __name__ == "__main__":
    run()
