# FlanOS

A tiny operating system and friendly language for MicroPython gadgets. It is built for the Raspberry Pi Pico W, stays portable where possible, and strongly prefers useful features over eating all your RAM.

FlanOS runs `.fl` programs, discovers hardware drivers, and loads optional modules from internal storage or an SD card. The SD card is optional; fun is not.

> The project is under construction. Please do not use it to steer aircraft or operate a nuclear reactor.

## Start building

- Read the [FlanOS documentation](https://flanos.forageek.com/).
- Device files live in `upload/`.
- Optional SD-card files live in `sdcard/`.
- Run `python ../selftest.py` from `upload/` when changing the runtime.

The documentation website is generated with [Flast](https://github.com/SemBL06/Flast).

## Working on

- Streamlining module language (if statements need (), while not. Lists are stupidily implemented. UI component is a headache)
- Adding Github Actions to satisfy my laziness

## License

Free for personal, educational, research, and non-commercial use. See [LICENSE](LICENSE) for the complete terms.
