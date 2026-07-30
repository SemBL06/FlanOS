# FlanOS contributor guidance

FlanOS is a small FlanLang runtime for MicroPython boards, with the Raspberry Pi
Pico W as the primary development target. Correctness on constrained hardware is
more important than desktop-only convenience.

## Project layout

- `upload/main.py`: device entry point.
- `upload/os/boot.py`: OS bootstrap imported by the device entry point.
- `upload/os/`: portable essential runtime, parser, executor, storage, and built-in modules.
- `upload/config/`: boot script, public config example, and ignored device config.
- `upload/programs/`: internal scripts, optional modules, and required drivers.
- `sdcard/`: optional SD-card scripts, modules, and drivers.
- `docs/`: user and extension documentation.
- `selftest.py`: desktop compatibility and integration test.

## Constraints

- Keep runtime dependencies inside MicroPython's standard APIs where possible.
- Avoid importing optional modules at boot when they can be loaded on first use.
- Avoid reading whole files or retaining duplicate collections on constrained
  devices unless the format requires it.
- Bound all hardware polling loops with timeouts.
- Minimize writes to flash and SD storage. Do not save unchanged configuration.
- Prefer simple loops over clever abstractions when they use less RAM.
- Keep internal `/programs/...` and optional `/sd/...` sources distinct.
- Preserve relative desktop equivalents of device paths in tests.
- Do not put secrets or device-specific settings in tracked files.

## Configuration

`upload/config/main.yml` is local device configuration and is intentionally
ignored by Git. Update `upload/config/main.example.yml` when adding public
configuration fields.

SD pins come from `main.yml` after configuration is available. The early boot
fallback for the Pico W is SPI0 with SCK GP18, MOSI GP19, MISO GP16, and CS GP17.

Internal extensions load before SD-card extensions. Keep optional features such
as CSV outside the essential OS, and prefer lazy loading when practical.

## Verification

From `upload/`, run:

```text
python ../selftest.py
```

Also compile or import changed Python modules on CPython when practical, while
remembering that successful CPython execution does not prove MicroPython
compatibility.

Add focused regression assertions to `selftest.py` for parser, executor, loader,
or storage bugs. Hardware drivers should keep their pure normalization and state
logic testable without a physical board.

## Change discipline

- Keep commits small and describe the behavior changed.
- Do not commit generated `__pycache__`, `.pyc`, local configuration, logs, or
  temporary storage files.
- Do not silently swallow storage or hardware errors that can cause data loss.
- Keep documentation consistent with the syntax the parser actually accepts.
