"""Find SpellIcon.dbc IDs for given icon texture base names.

Usage:
  python find_spellicon.py --src <client>/dbc/SpellIcon.dbc inv_potion_141 inv_potion_140
The printed id is what goes in a spell's SpellIconID (the buff/spell icon).
"""
import argparse
import struct


def main():
    ap = argparse.ArgumentParser(description="Find SpellIconID for given icon texture names")
    ap.add_argument("--src", required=True, help="path to SpellIcon.dbc")
    ap.add_argument("icons", nargs="+", help="icon base names, e.g. inv_potion_141")
    args = ap.parse_args()
    want = {i.lower() for i in args.icons}

    data = open(args.src, "rb").read()
    magic, rc, fc, rs, ss = struct.unpack_from("<4sIIII", data, 0)
    print(f"SpellIcon.dbc records={rc} fields={fc} recsize={rs}")
    hdr = 20
    sb = data[hdr + rc * rs:][:ss]

    def gs(o):
        e = sb.find(b"\x00", o)
        return sb[o:e].decode("latin1")

    for i in range(rc):
        b = hdr + i * rs
        iid = struct.unpack_from("<I", data, b)[0]
        tex = gs(struct.unpack_from("<I", data, b + 4)[0])
        base = tex.replace("/", "\\").split("\\")[-1].lower()
        if base in want:
            print(f"  id={iid}  base={base}  texture={tex}")


if __name__ == "__main__":
    main()
