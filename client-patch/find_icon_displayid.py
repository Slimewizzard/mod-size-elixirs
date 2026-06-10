"""Find ItemDisplayInfo display IDs whose inventory icon matches given names.
3.3.5a ItemDisplayInfo.dbc: field 0 = ID, field 5 (0-based) = InventoryIcon_1 (string offset).

Usage:
  python find_icon_displayid.py --src <client>/dbc/ItemDisplayInfo.dbc inv_potion_141 inv_potion_140
"""
import argparse
import struct


def main():
    ap = argparse.ArgumentParser(description="Find displayids using given inventory icon names")
    ap.add_argument("--src", required=True, help="path to ItemDisplayInfo.dbc")
    ap.add_argument("icons", nargs="+", help="icon base names, e.g. inv_potion_141")
    args = ap.parse_args()
    targets = {i.lower() for i in args.icons}

    with open(args.src, "rb") as f:
        data = f.read()

    magic, rec_count, field_count, rec_size, str_size = struct.unpack_from("<4sIIII", data, 0)
    assert magic == b"WDBC", magic
    header = 20
    sb = data[header + rec_count * rec_size:][:str_size]

    def get_str(off):
        end = sb.find(b"\x00", off)
        return sb[off:end].decode("latin1")

    ICON_FIELD = 5  # 0-based field index of InventoryIcon_1
    found = {}
    for i in range(rec_count):
        base = header + i * rec_size
        rec_id = struct.unpack_from("<I", data, base)[0]
        icon = get_str(struct.unpack_from("<I", data, base + ICON_FIELD * 4)[0]).lower()
        if icon in targets:
            found.setdefault(icon, []).append(rec_id)

    print(f"records={rec_count} fields={field_count} rec_size={rec_size}")
    for icon in targets:
        ids = found.get(icon, [])
        print(f"{icon}: displayids = {ids[:20]}{' ...' if len(ids) > 20 else ''}  (count={len(ids)})")


if __name__ == "__main__":
    main()
