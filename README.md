# Alan (thatguycleeb) — split keyboard firmware

QMK firmware and config for **"Alan is a liker of things"**, a custom split
ergonomic keyboard designed by *thatguycleeb*. This repo versions the keyboard
definition, keymaps, and a known-good compiled firmware so the build can be
maintained against current QMK.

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
mainline QMK, so it is maintained here as an out-of-tree (External Userspace)
board.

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
- Build: `qmk compile -kb thatguycleeb/alan -km via`
