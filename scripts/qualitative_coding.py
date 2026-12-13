"""Qualitative strand: open coding of the 60 highest-disagreement units.

Procedure (documented so the coding is auditable rather than asserted):

1. Units are ranked by `d_o_contribution` (share of observed disagreement) in the 28-way study.
2. The top 200 units were exported with their comment text; the top 60 were read in full.
3. An inductive frame was written after reading 28 units, then applied to all 60 with one primary
   code and, where the text carries two distinct problems, one secondary code.
4. One coder (the author). No blinding, no second coder: the counts are descriptive, not a
   generalisable measurement of the corpus.

Codes:

A  external or in-group knowledge required (sports, games, politics, named people, slang)
B  sarcasm, irony, hyperbole, mock praise, understatement
C  mixed or shifting affect within one utterance (two emotions plausibly co-present)
D  intensity or nearest-category ambiguity (annoyance vs anger, approval vs admiration, ...)
E  short, context-free or garbled text (no antecedent, fragment, in-joke shorthand)
F  profanity or hostility (affects disgust/anger vs neutral labelling)

    ./.venv/Scripts/python.exe scripts/qualitative_coding.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "artifacts" / "l2" / "queue_goemotions_28.csv"
OUT = ROOT / "analysis" / "qualitative_coding.csv"
SUMMARY = ROOT / "analysis" / "qualitative_summary.json"


def _raw_parquet() -> Path:
    matches = sorted((ROOT / "data").glob("go_emotions-*.parquet"))
    if not matches:
        raise FileNotFoundError(f"no go_emotions-*.parquet found in {ROOT / 'data'}")
    return matches[-1]


# (unit_id, codes, rationale)
CODING: list[tuple[str, str, str]] = [
    ("eehqkua", "E D", "ขอบคุณสั้น ๆ ซึ่งจับได้หลายอารมณ์ (gratitude/approval/caring) และไม่มีบริบท"),
    ("edgjsvn", "A D", "คำหยาบเชิงตัดสิน + ต้องรู้ว่าคือเพลงเชียร์ของทีมไหน; annoyance/anger/disgust ใกล้กัน"),
    ("ed4r98y", "B E", "ประชดแบบไม่ตรงตัว; ประโยคสั้น ไม่รู้ว่ากำลังตอบอะไร"),
    ("eetplj6", "C B", "ชอบและรำคาญพร้อมกัน (amusement + exasperation) ผ่านคำอติพจน์"),
    ("efgu75e", "F A", "คำเหยียด + คำย่อเฉพาะกลุ่ม (IL, ammo serialized) ที่ต้องรู้บริบท"),
    ("edj56zj", "A F", "อ้างถึงบุคคล/เหตุการณ์เฉพาะ + คำหยาบ"),
    ("ee650ob", "A D E", "สแลง (MINT) ที่ต้องรู้ความหมาย + สั้น + admiration/excitement ใกล้กัน"),
    ("ef4qvwh", "C D", "อิจฉา (ไม่ใช่อารมณ์ในชุด) ต้องถูกแมปเป็น desire/annoyance/neutral"),
    ("edgtzu0", "B A", "ประชดอ้างคำพูดในชุมชนที่ต้องรู้บริบท"),
    ("eewph9r", "C B", "อติพจน์เชิงศีลธรรม (ยอมฉ้อโกงเพื่อลูก) ที่ผสม love/approval"),
    ("eeysedx", "E D", "เล่าประสบการณ์สั้น ๆ ที่ไม่มีบริบท; amusement/surprise ใกล้กัน"),
    ("ed8jaor", "C D", "ความหวังแบบขมขื่น; optimism vs nervousness"),
    ("edetqot", "B A", "กำกับ meta ว่าอาจไม่ประชด — sarcasm ขึ้นกับความรู้เรื่องชุมชน"),
    ("eda9a2v", "C D", "ทุกข์และหงุดหงิดพร้อมกัน + ตัวพิมพ์ใหญ่เพื่อเน้น"),
    ("ef6fxj6", "B D", "คำถามเชิงวาทศิลป์ + ประชดเบา ๆ"),
    ("eek42tb", "E A", "ไม่มี antecedents ว่า 'they' คืออะไร"),
    ("edcs5yu", "B C", "หยอกแบบเอ็นดู; approval/amusement/caring ปนกัน"),
    ("edwxs65", "D A", "optimism vs neutral ในการพูดถึงทีมกีฬา"),
    ("edw4reb", "B A", "ล้อ meta ของชุมชน"),
    ("ed60yz3", "C B", "อติพจน์ (trust issues) ที่ผสม amusement/annoyance"),
    ("edxduqv", "D C", "ชอบแบบไม่ชัดระดับ; approval vs love"),
    ("ee7xatm", "B C", "'awesome' สองความหมาย — admiration ปน sarcasm"),
    ("edp6oa6", "F B A", "ข่มขู่แบบอติพจน์ + คำหยาบ + อ้างถึงบุคคล"),
    ("edhs9hb", "D E", "ปฏิเสธซ้ำ ๆ โดยไม่มีบริบทว่ากำลังเถียงเรื่องอะไร"),
    ("ed4b924", "A B", "อ้างถึงผู้บรรยายกีฬาและ 'คำสาป' เฉพาะกลุ่ม"),
    ("eep2csd", "F D", "คำหยาบ + disapproval/annoyance ใกล้กัน"),
    ("efejctc", "E D", "คำอวยพรสั้น ๆ ที่ไม่มีบริบท; caring/gratitude/approval"),
    ("ed4fewz", "B D", "ประชด ('sheltered life') ที่ annoyance/disapproval ปนกัน"),
    ("eemedcb", "D E", "เล่าประสบการณ์สั้น; disappointment vs neutral"),
    ("ee8no6q", "C A", "สมทบอารมณ์ทีมกีฬา — disappointment ปน amusement"),
    ("eeeu70k", "C A", "admiration + confusion ในประโยคเดียว; ศัพท์เกม"),
    ("efdceca", "D E", "เล่าอาการทางกายสั้น ๆ; fear/surprise/neutral"),
    ("eems57y", "C D", "ขอบคุณตัวเองแบบขำ ๆ; amusement + approval"),
    ("eeucruv", "D A", "แสดงจุดยืนการเมืองแบบอ้อม; disapproval vs neutral"),
    ("edwui9i", "D E", "คำแนะนำที่ไม่มีบริบทว่า 'someone' คือใคร"),
    ("ee8xgsg", "C A", "fear + admiration พร้อมกันต่อผู้เล่น"),
    ("eex0b2y", "A D", "อ้างถึงรายการแข่งขันเฉพาะ + คำสแลง"),
    ("ed7a9y8", "D B", "คำถามที่มีจุดยืนแฝง; confusion vs disapproval"),
    ("eer2b4v", "B D", "understatement/irony; disapproval vs neutral"),
    ("edfrawt", "A C", "อ้างทีม + ทักทายแบบขมขื่น"),
    ("ef9iulg", "D E", "ไม่มีบริบทว่ากำลังรออะไร; disapproval vs annoyance"),
    ("eelpaoa", "D E", "ข้อเท็จจริงสั้น ๆ ที่ไม่มีบริบท"),
    ("eenjiey", "A C", "คำย่อเฉพาะกลุ่ม + admiration/amusement"),
    ("eel6a4r", "E D", "แก้คำพูดตัวเองโดยไม่มี antecedents; neutral vs remorse"),
    ("ed9h959", "C A", "ขำและเศร้าพร้อมกัน; อ้างถึงภรรยา/บริบทเล่าเรื่อง"),
    ("eeijs1a", "E D", "ข้อความขาดตอน/พิมพ์ผิด; อ่านอารมณ์ไม่ได้"),
    ("eeazj1o", "D E", "อ้างคำพูดก่อนหน้า (quote) ที่ไม่ได้มาด้วย"),
    ("efdsu5w", "D B", "ประชด/ดูถูก; disgust vs amusement"),
    ("eddh9t6", "A D", "ศัพท์การเมืองอเมริกัน; disapproval vs neutral"),
    ("edkv76q", "D A", "แสดงความเห็นเรื่องฆาตกร; disapproval vs disgust"),
    ("ef5s1n6", "F A D", "คำหยาบ + ศัพท์เกม; nervousness vs amusement"),
    ("ed74czc", "B D", "ประชดคม ๆ; disapproval vs amusement"),
    ("eeqi8r7", "E D", "คำขู่สั้น ๆ ที่ไม่มีบริบท; fear vs neutral"),
    ("eejfjoa", "B C", "หยอกด้วยคำที่ดูหยาบ; amusement + admiration"),
    ("eelp1r7", "E D", "แสดงความเห็นสั้น; caring vs sadness vs neutral"),
    ("eeuy61l", "A D", "คำเรียกเฉพาะกลุ่ม (grass pupper) + admiration/love"),
    ("ee0tlcd", "A C", "อุปมาที่ต้องรู้บริบท; amusement + caring"),
    ("ed1f2ae", "A D", "อ้างประสบการณ์เฉพาะ; disapproval vs amusement"),
    ("eehwcsw", "C D", "อารมณ์หนัก (ความตาย) ปนการเตือน; sadness vs neutral"),
    ("ed3ufus", "B C", "เศร้าแต่เล่าแบบขำ; sadness + amusement"),
]


def main() -> int:
    queue_full = pd.read_csv(QUEUE)
    by_id = queue_full.assign(_rank=range(1, len(queue_full) + 1)).set_index("unit_id")
    missing = [uid for uid, _, _ in CODING if uid not in by_id.index]
    if missing:
        raise ValueError(f"coded unit_ids absent from {QUEUE}: {missing}")
    raw = pd.read_parquet(_raw_parquet()).drop_duplicates("id").set_index("id")["text"]

    rows = []
    for uid, codes, note in CODING:
        unit = by_id.loc[uid]
        text = str(raw.get(uid, ""))
        rows.append({
            "rank": int(unit["_rank"]),
            "unit_id": uid,
            "pairable_values": int(unit["pairable_values"]),
            "d_o_contribution": round(float(unit["d_o_contribution"]), 6),
            "codes": codes,
            "primary_code": codes.split()[0],
            "rationale": note,
            "text_excerpt": text[:200],
        })
    frame = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUT, index=False, encoding="utf-8")

    code_lists = frame["codes"].str.split()
    counts = {code: int(code_lists.apply(lambda xs, c=code: c in xs).sum()) for code in "ABCDEF"}
    summary = {
        "units_coded": int(len(frame)),
        "units_in_queue": int(len(queue_full)),
        "codes": counts,
        "share": {k: round(v / len(frame), 3) for k, v in counts.items()},
        "units_with_two_or_more_codes": int((code_lists.str.len() >= 2).sum()),
        "mean_codes_per_unit": round(code_lists.str.len().mean(), 2),
        "primary_counts": frame["primary_code"].value_counts().to_dict(),
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
