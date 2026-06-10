"""Add mod-size-elixirs spells to a client Spell.dbc.
Usage:
  python dbc_spell_gen.py --src <client>/dbc/Spell.dbc [--out out/DBFilesClient]
Writes <out>/Spell.dbc (default: ./out/DBFilesClient/Spell.dbc). Pack that into the client MPQ.
"""
import argparse
import os
import struct

TEMPLATE_ID = 8212  # "Enlarge" potion-use spell (drink anim, self target, visual)

# field indices
F_ID           = 0
F_RECOVERYTIME = 29
F_STACKAMOUNT  = 49
F_EFFECT0      = 71
F_EFFECTBASE0  = 80
F_EFFECTAURA0  = 95
F_SPELLICONID  = 133
F_SPELLNAME0   = 136
F_DESCRIPTION0 = 170
F_AURADESC0    = 187
F_STARTRECOVCAT  = 205  # StartRecoveryCategory (133 = global cooldown)
F_STARTRECOVTIME = 206  # StartRecoveryTime (1500 = normal GCD)

SPELL_EFFECT_DUMMY      = 3
SPELL_EFFECT_APPLY_AURA = 6
SPELL_AURA_DUMMY        = 4

SPELLS = [
    # cast spells: DUMMY effect (no aura), drink anim + normal GCD. Description = item "Use:" text.
    dict(id=800100, kind="cast", name="Noggenfogger Up",   icon=2184, recovery=0,
         desc="Become slightly larger. Stacks up to 5 times.",  auradesc=""),
    dict(id=800101, kind="cast", name="Noggenfogger Down", icon=2390, recovery=0,
         desc="Become slightly smaller. Stacks up to 5 times.", auradesc=""),
    # aura spells: the actual buffs (name shown in buff bar, stackable to 5).
    dict(id=800102, kind="aura", name="Enlarged", icon=2184, recovery=0,
         desc="You are larger than normal.",  auradesc="You are larger than normal."),
    dict(id=800103, kind="aura", name="Shrunken", icon=2390, recovery=0,
         desc="You are smaller than normal.", auradesc="You are smaller than normal."),
]


def main():
    ap = argparse.ArgumentParser(description="Add mod-size-elixirs spells to a client Spell.dbc")
    ap.add_argument("--src", required=True, help="path to the extracted client Spell.dbc")
    ap.add_argument("--out", default=os.path.join("out", "DBFilesClient"),
                    help="output directory; writes <out>/Spell.dbc (default: out/DBFilesClient)")
    args = ap.parse_args()

    with open(args.src, "rb") as f:
        data = bytearray(f.read())

    magic, rec_count, field_count, rec_size, str_size = struct.unpack_from("<4sIIII", data, 0)
    assert magic == b"WDBC" and field_count == 234 and rec_size == 936, (magic, field_count, rec_size)

    HEADER = 20
    str_start = HEADER + rec_count * rec_size
    records = bytes(data[HEADER:str_start])
    strings = bytearray(data[str_start:str_start + str_size])

    def find_record(spell_id):
        for i in range(rec_count):
            base = i * rec_size
            if struct.unpack_from("<I", records, base)[0] == spell_id:
                return records[base:base + rec_size]
        raise SystemExit(f"template spell {spell_id} not found")

    template = find_record(TEMPLATE_ID)

    def set_u32(buf, field_idx, value):
        struct.pack_into("<I", buf, field_idx * 4, value & 0xFFFFFFFF)

    def append_string(s):
        if not s:
            return 0  # offset 0 = empty string
        off = len(strings)
        strings.extend(s.encode("latin1") + b"\x00")
        return off

    new_records = bytearray()
    for sp in SPELLS:
        is_aura = sp["kind"] == "aura"
        rec = bytearray(template)
        set_u32(rec, F_ID, sp["id"])
        set_u32(rec, F_EFFECT0, SPELL_EFFECT_APPLY_AURA if is_aura else SPELL_EFFECT_DUMMY)
        set_u32(rec, F_EFFECTAURA0, SPELL_AURA_DUMMY if is_aura else 0)
        set_u32(rec, F_STACKAMOUNT, 5 if is_aura else 0)
        set_u32(rec, F_EFFECTBASE0, 0)
        set_u32(rec, F_RECOVERYTIME, sp["recovery"])
        # cast spells trigger the normal global cooldown; aura spells don't cast
        set_u32(rec, F_STARTRECOVCAT, 0 if is_aura else 133)
        set_u32(rec, F_STARTRECOVTIME, 0 if is_aura else 1500)
        set_u32(rec, F_SPELLICONID, sp["icon"])
        set_u32(rec, F_SPELLNAME0, append_string(sp["name"]))
        set_u32(rec, F_DESCRIPTION0, append_string(sp["desc"]))
        set_u32(rec, F_AURADESC0, append_string(sp["auradesc"]))
        new_records.extend(rec)

    new_rec_count = rec_count + len(SPELLS)
    out = bytearray()
    out.extend(struct.pack("<4sIIII", b"WDBC", new_rec_count, field_count, rec_size, len(strings)))
    out.extend(records)
    out.extend(new_records)
    out.extend(strings)

    os.makedirs(args.out, exist_ok=True)
    out_path = os.path.join(args.out, "Spell.dbc")
    with open(out_path, "wb") as f:
        f.write(out)

    print(f"wrote {out_path}")
    print(f"records {rec_count} -> {new_rec_count}, stringSize {str_size} -> {len(strings)}")
    print(f"added spells: {[s['id'] for s in SPELLS]}")


if __name__ == "__main__":
    main()
