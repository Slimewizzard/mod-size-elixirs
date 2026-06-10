"""
Item.dbc: 8 int fields, recordSize 32, no string fields.
  [ID, ClassID, SubClassID, SoundOverrideSubclassID, Material, DisplayInfoID, InventoryType, SheatheType]
Reference (Fel Regen Potion 31676): [31676, 0, 1, -1, 3, 37864, 0, 0]

Usage:
  python dbc_item_gen.py --src <client>/dbc/Item.dbc [--out out/DBFilesClient]
Writes <out>/Item.dbc (default: ./out/DBFilesClient/Item.dbc). Pack that into the client MPQ.
"""
import argparse
import os
import struct

# [ID, Class, Subclass, SoundOverride, Material, DisplayInfoID, InvType, Sheathe]
ITEMS = [
    (800000, 0, 1, -1, 3, 47904, 0, 0),  # Noggenfogger Up   -> INV_Potion_141
    (800001, 0, 1, -1, 3, 37864, 0, 0),  # Noggenfogger Down -> INV_Potion_140
]


def main():
    ap = argparse.ArgumentParser(description="Add mod-size-elixirs items to a client Item.dbc")
    ap.add_argument("--src", required=True, help="path to the extracted client Item.dbc")
    ap.add_argument("--out", default=os.path.join("out", "DBFilesClient"),
                    help="output directory; writes <out>/Item.dbc (default: out/DBFilesClient)")
    args = ap.parse_args()

    data = bytearray(open(args.src, "rb").read())
    magic, rc, fc, rs, ss = struct.unpack_from("<4sIIII", data, 0)
    assert magic == b"WDBC" and fc == 8 and rs == 32, (magic, fc, rs)

    HEADER = 20
    str_start = HEADER + rc * rs
    records = bytes(data[HEADER:str_start])
    strings = bytes(data[str_start:str_start + ss])

    our_ids = {it[0] for it in ITEMS}
    kept = bytearray()
    for i in range(rc):
        base = i * rs
        rid = struct.unpack_from("<i", records, base)[0]
        if rid not in our_ids:  # drop any pre-existing rows for our ids, then re-add
            kept += records[base:base + rs]

    new_records = bytearray(kept)
    for it in ITEMS:
        new_records += struct.pack("<8i", *it)

    new_rc = len(new_records) // rs
    out = bytearray()
    out.extend(struct.pack("<4sIIII", b"WDBC", new_rc, fc, rs, ss))
    out.extend(new_records)
    out.extend(strings)

    os.makedirs(args.out, exist_ok=True)
    out_path = os.path.join(args.out, "Item.dbc")
    with open(out_path, "wb") as f:
        f.write(out)

    print(f"wrote {out_path}")
    print(f"records {rc} -> {new_rc}")
    print(f"added items: {[it[0] for it in ITEMS]}")


if __name__ == "__main__":
    main()
