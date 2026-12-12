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
RAW = ROOT / "data" / "go_emotions-add49224.parquet"
OUT = ROOT / "analysis" / "qualitative_coding.csv"
SUMMARY = ROOT / "analysis" / "qualitative_summary.json"

# (index, codes, rationale)
CODING: list[tuple[int, str, str]] = [
    (0, "E D", "ขอบคุณสั้น ๆ ซึ่งจับได้หลายอารมณ์ (gratitude/approval/caring) และไม่มีบริบท"),
    (1, "A D", "คำหยาบเชิงตัดสิน + ต้องรู้ว่าคือเพลงเชียร์ของทีมไหน; annoyance/anger/disgust ใกล้กัน"),
    (2, "B E", "ประชดแบบไม่ตรงตัว; ประโยคสั้น ไม่รู้ว่ากำลังตอบอะไร"),
    (3, "C B", "ชอบและรำคาญพร้อมกัน (amusement + exasperation) ผ่านคำอติพจน์"),
    (4, "F A", "คำเหยียด + คำย่อเฉพาะกลุ่ม (IL, ammo serialized) ที่ต้องรู้บริบท"),
    (5, "A F", "อ้างถึงบุคคล/เหตุการณ์เฉพาะ + คำหยาบ"),
    (6, "A D E", "สแลง (MINT) ที่ต้องรู้ความหมาย + สั้น + admiration/excitement ใกล้กัน"),
    (7, "C D", "อิจฉา (ไม่ใช่อารมณ์ในชุด) ต้องถูกแมปเป็น desire/annoyance/neutral"),
    (8, "B A", "ประชดอ้างคำพูดในชุมชนที่ต้องรู้บริบท"),
    (9, "C B", "อติพจน์เชิงศีลธรรม (ยอมฉ้อโกงเพื่อลูก) ที่ผสม love/approval"),
    (10, "E D", "เล่าประสบการณ์สั้น ๆ ที่ไม่มีบริบท; amusement/surprise ใกล้กัน"),
    (11, "C D", "ความหวังแบบขมขื่น; optimism vs nervousness"),
    (12, "B A", "กำกับ meta ว่าอาจไม่ประชด — sarcasm ขึ้นกับความรู้เรื่องชุมชน"),
    (13, "C D", "ทุกข์และหงุดหงิดพร้อมกัน + ตัวพิมพ์ใหญ่เพื่อเน้น"),
    (14, "B D", "คำถามเชิงวาทศิลป์ + ประชดเบา ๆ"),
    (15, "E A", "ไม่มี antecedents ว่า 'they' คืออะไร"),
    (16, "B C", "หยอกแบบเอ็นดู; approval/amusement/caring ปนกัน"),
    (17, "D A", "optimism vs neutral ในการพูดถึงทีมกีฬา"),
    (18, "B A", "ล้อ meta ของชุมชน"),
    (19, "C B", "อติพจน์ (trust issues) ที่ผสม amusement/annoyance"),
    (20, "D C", "ชอบแบบไม่ชัดระดับ; approval vs love"),
    (21, "B C", "'awesome' สองความหมาย — admiration ปน sarcasm"),
    (22, "F B A", "ข่มขู่แบบอติพจน์ + คำหยาบ + อ้างถึงบุคคล"),
    (23, "D E", "ปฏิเสธซ้ำ ๆ โดยไม่มีบริบทว่ากำลังเถียงเรื่องอะไร"),
    (24, "A B", "อ้างถึงผู้บรรยายกีฬาและ 'คำสาป' เฉพาะกลุ่ม"),
    (25, "F D", "คำหยาบ + disapproval/annoyance ใกล้กัน"),
    (26, "E D", "คำอวยพรสั้น ๆ ที่ไม่มีบริบท; caring/gratitude/approval"),
    (27, "B D", "ประชด ('sheltered life') ที่ annoyance/disapproval ปนกัน"),
    (28, "D E", "เล่าประสบการณ์สั้น; disappointment vs neutral"),
    (29, "C A", "สมทบอารมณ์ทีมกีฬา — disappointment ปน amusement"),
    (30, "C A", "admiration + confusion ในประโยคเดียว; ศัพท์เกม"),
    (31, "D E", "เล่าอาการทางกายสั้น ๆ; fear/surprise/neutral"),
    (32, "C D", "ขอบคุณตัวเองแบบขำ ๆ; amusement + approval"),
    (33, "D A", "แสดงจุดยืนการเมืองแบบอ้อม; disapproval vs neutral"),
    (34, "D E", "คำแนะนำที่ไม่มีบริบทว่า 'someone' คือใคร"),
    (35, "C A", "fear + admiration พร้อมกันต่อผู้เล่น"),
    (36, "A D", "อ้างถึงรายการแข่งขันเฉพาะ + คำสแลง"),
    (37, "D B", "คำถามที่มีจุดยืนแฝง; confusion vs disapproval"),
    (38, "B D", "understatement/irony; disapproval vs neutral"),
    (39, "A C", "อ้างทีม + ทักทายแบบขมขื่น"),
    (40, "D E", "ไม่มีบริบทว่ากำลังรออะไร; disapproval vs annoyance"),
    (41, "D E", "ข้อเท็จจริงสั้น ๆ ที่ไม่มีบริบท"),
    (42, "A C", "คำย่อเฉพาะกลุ่ม + admiration/amusement"),
    (43, "E D", "แก้คำพูดตัวเองโดยไม่มี antecedents; neutral vs remorse"),
    (44, "C A", "ขำและเศร้าพร้อมกัน; อ้างถึงภรรยา/บริบทเล่าเรื่อง"),
    (45, "E D", "ข้อความขาดตอน/พิมพ์ผิด; อ่านอารมณ์ไม่ได้"),
    (46, "D E", "อ้างคำพูดก่อนหน้า (quote) ที่ไม่ได้มาด้วย"),
    (47, "D B", "ประชด/ดูถูก; disgust vs amusement"),
    (48, "A D", "ศัพท์การเมืองอเมริกัน; disapproval vs neutral"),
    (49, "D A", "แสดงความเห็นเรื่องฆาตกร; disapproval vs disgust"),
    (50, "F A D", "คำหยาบ + ศัพท์เกม; nervousness vs amusement"),
    (51, "B D", "ประชดคม ๆ; disapproval vs amusement"),
    (52, "E D", "คำขู่สั้น ๆ ที่ไม่มีบริบท; fear vs neutral"),
    (53, "B C", "หยอกด้วยคำที่ดูหยาบ; amusement + admiration"),
    (54, "E D", "แสดงความเห็นสั้น; caring vs sadness vs neutral"),
    (55, "A D", "คำเรียกเฉพาะกลุ่ม (grass pupper) + admiration/love"),
    (56, "A C", "อุปมาที่ต้องรู้บริบท; amusement + caring"),
    (57, "A D", "อ้างประสบการณ์เฉพาะ; disapproval vs amusement"),
    (58, "C D", "อารมณ์หนัก (ความตาย) ปนการเตือน; sadness vs neutral"),
    (59, "B C", "เศร้าแต่เล่าแบบขำ; sadness + amusement"),
]


def main() -> int:
    queue = pd.read_csv(QUEUE).head(60)
    raw = pd.read_parquet(RAW).drop_duplicates("id").set_index("id")["text"]

    rows = []
    for idx, codes, note in CODING:
        unit = queue.iloc[idx]
        text = str(raw.get(unit["unit_id"], ""))
        rows.append({
            "rank": idx + 1,
            "unit_id": unit["unit_id"],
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

    counts = {code: int(frame["codes"].str.contains(code).sum()) for code in "ABCDEF"}
    summary = {
        "units_coded": int(len(frame)),
        "units_in_queue": int(len(pd.read_csv(QUEUE))),
        "codes": counts,
        "share": {k: round(v / len(frame), 3) for k, v in counts.items()},
        "units_with_two_or_more_codes": int((frame["codes"].str.split().str.len() >= 2).sum()),
        "mean_codes_per_unit": round(frame["codes"].str.split().str.len().mean(), 2),
        "primary_counts": frame["primary_code"].value_counts().to_dict(),
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
