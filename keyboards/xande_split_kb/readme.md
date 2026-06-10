# xande-split-kb

A custom split ergonomic keyboard, based on the "Alan" design by
[thatguycleeb](https://github.com/thatguycleeb). The QMK keyboard identifier is
`xande_split_kb` (folder names can't contain hyphens); "xande-split-kb" is the
human-facing name.

* Keyboard Maintainer: [cleeb](https://github.com/thatguycleeb)
* Hardware Supported: RP2040, split (5x8 per half), PIO serial split transport

Make example for this keyboard (after building/setting up QMK):

    qmk compile -kb xande_split_kb -km via

Flashing example for this keyboard:

    qmk flash -kb xande_split_kb -km via

Enter the bootloader by double-tapping reset, or holding BOOT while plugging in,
until the `RPI-RP2` mass-storage drive appears. Flash each half separately.

See the [build environment setup](https://docs.qmk.fm/#/getting_started_build_tools)
and the [make instructions](https://docs.qmk.fm/#/getting_started_make_guide) for
more information. Brand new to QMK? Start with the [Complete Newbs Guide](https://docs.qmk.fm/#/newbs).
