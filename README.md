# xande-split-kb — split keyboard firmware

QMK firmware and config for **xande-split-kb**, a custom split ergonomic
keyboard based on the "Alan" design by *thatguycleeb*. This repo versions the
keyboard definition, keymaps, and a known-good compiled firmware so the build
can be maintained against current QMK.

The board is maintained out-of-tree: the source of truth lives in this repo
under `keyboards/xande_split_kb/`, and is made visible to a local `qmk_firmware`
checkout via a symlink (`qmk_firmware/keyboards/xande_split_kb` → here). Build
with `qmk compile -kb xande_split_kb -km via`.

> The QMK keyboard **identifier** is `xande_split_kb` — QMK folder names cannot
> contain hyphens (`^[0-9a-z][0-9a-z_/]*$`). The hyphenated **xande-split-kb** is
> used as the human-facing name (USB product string and VIA definition name).

## Hardware facts

| Property        | Value |
|-----------------|-------|
| Designer        | thatguycleeb (maintainer: cleeb) |
| MCU             | RP2040 |
| Bootloader      | `rp2040` (UF2 — drag-and-drop via the `RPI-RP2` mass-storage drive) |
| Layout          | Split, ergonomic (rotated thumb clusters) |
| Matrix          | 5 rows × 8 cols **per half** (rows 0–4 left, 5–9 right), `COL2ROW` |
| Col pins        | GP6, GP7, GP8, GP9, GP10, GP11, GP12, GP13 |
| Row pins        | GP1, GP2, GP3, GP4, GP5 |
| Split transport | PIO serial (`SERIAL_DRIVER = vendor`), `soft_serial_pin = GP0` |
| Handedness      | `MASTER_RIGHT` (right half is master; no EE_HANDS, no handedness flag needed) |
| USB VID/PID     | `0xC41E` / `0x0007` |
| Device version  | `0.0.4` |
| VIA             | Enabled (`VIA_ENABLE = yes`) |

Source originates from the designer's own repo — this keyboard is **not** in
mainline QMK, so it is maintained out-of-tree. QMK's External Userspace only
overlays *keymaps* for existing keyboards, not whole new keyboards, so the board
is exposed to a local `qmk_firmware` checkout via a symlink instead (see above).

## Files

- `keyboard.json` — board definition (modern QMK unified format)
- `config.h` — split-specific config
- `rules.mk` — `SERIAL_DRIVER = vendor`
- `keymaps/default/` — base keymap (`keymap.c_bkp` is an abandoned WIP that
  references an undefined `_RAISE` and does not compile — kept for reference only)
- `keymaps/via/` — VIA keymap (4 layers)
- `via.json` — VIA keyboard definition (load in https://usevia.app via the Design tab)
- `alan_is_a_liker_of_things.layout.json` — exported VIA keymap (key assignments)
- `thatguycleeb_alan_via.uf2` — **known-good compiled firmware**; flash this to
  restore a working board at any time

## Restore / rollback

Put a half into bootloader mode (double-tap reset, or hold BOOT while plugging
in) until the `RPI-RP2` drive mounts, then copy `thatguycleeb_alan_via.uf2`
onto it. Repeat per half.

## Toolchain

- Python + QMK CLI managed via `mise` (`mise use -g python@3.12`, `mise use -g pipx:qmk`)
- ARM cross-compiler from Arch repos: `arm-none-eabi-gcc`, `arm-none-eabi-newlib`
- `qmk_firmware` cloned at `~/qmk_firmware`; this board is symlinked in:
  `~/qmk_firmware/keyboards/xande_split_kb` → `<repo>/keyboards/xande_split_kb`
- Build: `qmk compile -kb xande_split_kb -km via`

## Gotchas hit during the QMK 0.33.4 upgrade

- **QMK 0.33.4 ships a Python `SyntaxError`** in `lib/python/qmk/cli/generate/`
  (`config_h.py`, `rules_mk.py`): `except KeyError, IndexError:` must be
  parenthesised. Patch both lines in `~/qmk_firmware` or no `qmk` subcommand runs.
- **`keyboard.json` with `"url": ""`** is rejected wholesale by the current schema
  (manifests as "no LAYOUTs / processor defaults to atmega32u4"). Omit `url` or
  give it a value.
- **VIA on Linux needs a udev rule.** `/dev/hidraw*` is root-only by default, so
  usevia.app fails with `NotAllowedError` / "invalid protocol version". Install
  `udev/60-xande-split-kb.rules` (must be numbered < 73 so the `uaccess` tag is
  granted; uses `GROUP="input"`). See that file for steps.

## Live keymap capture

`tools/dump_via_keymap.py` reads the live VIA dynamic keymap straight off the
keyboard over raw HID (decodes via QMK's keycode data, emits a `keymap.c`). Useful
whenever usevia.app can't connect. `tools/live_keymap_raw.json` is a saved snapshot.
