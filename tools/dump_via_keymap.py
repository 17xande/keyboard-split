#!/usr/bin/env python3
"""Dump the live VIA dynamic keymap from xande-split-kb over raw HID.

Reads the keyboard's EEPROM keymap via the VIA protocol (raw HID, usage page
0xFF60), decodes keycodes using QMK's own keycode data, persists the raw dump,
and emits a ready-to-use keymap.c reflecting exactly what's on the keyboard now.

Needs read/write access to the raw HID node (run with sudo, or via a udev rule).

Usage: sudo python3 tools/dump_via_keymap.py [/dev/hidrawN]
"""
import os
import sys
import json
import glob
import select

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Under sudo, ~ would resolve to /root; resolve the invoking user's home instead.
_user = os.environ.get("SUDO_USER")
_home = os.path.expanduser("~" + _user) if _user else os.path.expanduser("~")
QMK_HOME = os.path.join(_home, "qmk_firmware")

VIA_JSON = os.path.join(REPO, "via.json")
KEYBOARD_JSON = os.path.join(REPO, "keyboards", "xande_split_kb", "keyboard.json")
RAW_OUT = os.path.join(REPO, "tools", "live_keymap_raw.json")
KEYMAP_OUT = os.path.join(REPO, "tools", "generated_keymap.c")

ROWS, COLS = 10, 8  # split: 5 rows/half x 2; cols 8

ID_GET_PROTOCOL_VERSION = 0x01
ID_DYNAMIC_KEYMAP_GET_LAYER_COUNT = 0x11
ID_DYNAMIC_KEYMAP_GET_BUFFER = 0x12


def find_hidraw():
    for path in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        rd = os.path.join(path, "device", "report_descriptor")
        try:
            with open(rd, "rb") as f:
                desc = f.read()
        except OSError:
            continue
        if b"\x06\x60\xff" in desc:
            return "/dev/" + os.path.basename(path)
    return None


def xfer(fd, payload, timeout=1.0):
    buf = bytes(payload) + bytes(32 - len(payload))
    os.write(fd, b"\x00" + buf)
    r, _, _ = select.select([fd], [], [], timeout)
    if not r:
        raise TimeoutError("no HID response (is this the VIA interface?)")
    return os.read(fd, 32)


def read_keymap(fd, layers):
    total = layers * ROWS * COLS * 2
    raw = bytearray()
    off = 0
    while off < total:
        chunk = min(28, total - off)
        resp = xfer(fd, [ID_DYNAMIC_KEYMAP_GET_BUFFER, (off >> 8) & 0xFF, off & 0xFF, chunk])
        raw += resp[4:4 + chunk]
        off += chunk
    codes = {}
    i = 0
    for layer in range(layers):
        for row in range(ROWS):
            for col in range(COLS):
                codes[(layer, row, col)] = (raw[i] << 8) | raw[i + 1]
                i += 2
    return codes


def build_decoder():
    try:
        import hjson
        loader = hjson.load
    except ImportError:
        loader = json.load
    val2names, ranges = {}, []
    files = glob.glob(os.path.join(QMK_HOME, "data/constants/keycodes/keycodes_*.hjson"))
    if not files:
        sys.stderr.write(f"WARNING: no keycode data under {QMK_HOME}; codes stay hex\n")
    for fn in files:
        with open(fn) as f:
            data = loader(f)
        for code, info in (data.get("keycodes") or {}).items():
            if not isinstance(info, dict):
                continue
            names = ([info["key"]] if "key" in info else []) + list(info.get("aliases", []))
            if names:
                val2names.setdefault(int(code, 16), set()).update(names)
        for spec, info in (data.get("ranges") or {}).items():
            if "/" not in spec:
                continue
            base, mask = spec.split("/")
            key = info if isinstance(info, str) else (info.get("key", "?") if isinstance(info, dict) else "?")
            ranges.append((int(base, 16), int(mask, 16), key))

    def shortest(names):
        return sorted(names, key=lambda n: (len(n), n))[0]

    def decode(code):
        if code in val2names:
            return shortest(val2names[code])
        for base, mask, key in ranges:
            if (code & ~mask & 0xFFFF) == base:
                p = code & mask
                if key.startswith("LT("):
                    return f"LT({(p >> 8) & 0x0F}, {decode(p & 0xFF)})"
                if key.startswith("MT("):
                    return f"MT(0x{(p >> 8) & 0x1F:02X}, {decode(p & 0xFF)})"
                return f"{key.split('(')[0]}({p})"
        return f"0x{code:04X}"

    return decode


def layout_macro_order():
    """(row,col) tuples in the LAYOUT() macro arg order, from keyboard.json."""
    with open(KEYBOARD_JSON) as f:
        kb = json.load(f)
    return [tuple(e["matrix"]) for e in kb["layouts"]["LAYOUT"]["layout"]]


def main():
    dev = sys.argv[1] if len(sys.argv) > 1 else find_hidraw()
    if not dev:
        sys.exit("Could not find the VIA raw HID interface (usage page 0xFF60).")
    decode = build_decoder()

    fd = os.open(dev, os.O_RDWR)
    try:
        ver = xfer(fd, [ID_GET_PROTOCOL_VERSION])
        version = (ver[1] << 8) | ver[2]
        layers = xfer(fd, [ID_DYNAMIC_KEYMAP_GET_LAYER_COUNT])[1]
        print(f"Device: {dev}  VIA protocol: 0x{version:04X}  layers: {layers}\n")
        live = read_keymap(fd, layers)
    finally:
        os.close(fd)

    # persist raw codes (so this never needs re-running with sudo)
    raw_json = {str(layer): {f"{r},{c}": live[(layer, r, c)]
                             for r in range(ROWS) for c in range(COLS)}
                for layer in range(layers)}
    with open(RAW_OUT, "w") as f:
        json.dump(raw_json, f, indent=2)
    print(f"Raw dump saved to {RAW_OUT}\n")

    # decoded, active keys only, in matrix order
    for layer in range(layers):
        print(f"===== Layer {layer} (active keys) =====")
        for r in range(ROWS):
            for c in range(COLS):
                name = decode(live[(layer, r, c)])
                if name not in ("KC_NO", "KC_TRNS"):
                    print(f"  [{r},{c}] {name}")
        print()

    # generate keymap.c in LAYOUT() macro order
    order = layout_macro_order()
    blocks = []
    for layer in range(layers):
        keys = [decode(live[(layer, r, c)]) for (r, c) in order]
        rows = ["        " + ", ".join(keys[i:i + 6]) + "," for i in range(0, len(keys), 6)]
        body = "\n".join(rows).rstrip(",")
        blocks.append(f"    [{layer}] = LAYOUT(\n{body}\n    )")
    keymap_c = (
        "// Generated from the live VIA keymap by tools/dump_via_keymap.py\n"
        "#include QMK_KEYBOARD_H\n\n"
        "const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {\n"
        + ",\n\n".join(blocks)
        + "\n};\n"
    )
    with open(KEYMAP_OUT, "w") as f:
        f.write(keymap_c)
    print(f"Generated keymap written to {KEYMAP_OUT}")
    print("\n----- generated keymap.c -----\n")
    print(keymap_c)


if __name__ == "__main__":
    main()
