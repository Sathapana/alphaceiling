# รายงานการวิจัย: AlphaCeiling — การตรวจสอบเพดานความน่าเชื่อถือของ panel กำกับข้อมูลมนุษย์

| | |
| :--- | :--- |
| **โครงการ** | AlphaCeiling — reliability ceiling audit ของ panel กำกับข้อมูลสาธารณะ |
| **เวอร์ชันรายงาน** | 1.0 (2026-12-12) |
| **ผู้จัดทำ** | Sathapana Chawananon · ดำเนินการร่วมกับ Hermes Agent |
| **สภาพแวดล้อม** | CPython 3.12.6 · `reliability-lab` 0.7.0 · pandas 3.1.2 · pyarrow 26.0.1 · matplotlib 3.11.2 · Windows 11, 8 cores, 15.6 GB RAM, ไม่มี GPU |
| **คลังโค้ด** | `alphaceiling` (git repository) |
| **เอกสารประกอบ** | `research/concept-charter.md` (charter) · `docs/findings-L1.md` · `docs/findings-L2.md` · `docs/writeup-EN.md` · `docs/writeup-FR.md` |

---

## 1. บทคัดย่อ

งานนี้ถามคำถามเดียว: **คะแนนเสียงของมนุษย์ ที่ใช้อ้างอิงเป็น "ground truth" ในชุดข้อมูลสาธารณะ เชื่อถือได้แค่ไหน และเราจะพิสูจน์เรื่องนี้ซ้ำได้อย่างไร** ตอบด้วยการวัด Krippendorff's alpha บนข้อมูลจริงสองชุด (GoEmotions และ MT-Bench human judgments) ทั้งสองชุดถูก pin ด้วย git sha ของ Hugging Face ทุกตัวเลขในรายงานนี้ reproduce ได้จากคำสั่งเดียว

ผลหลักสี่ข้อ:

1. **GoEmotions ที่ระดับ 28 หมวดตามที่ตีพิมพ์: α = 0.2685** (ช่วงความเชื่อมั่น 95% ของหน่วย 0.2652–0.2717; แบบ jackknife 0.2400–0.2969) ต่ำกว่าเกณฑ์ 0.667 อยู่ 0.40 และมี **17.0% ของการให้คะแนนที่แสดงออกที่ระดับนั้นไม่ได้เลย** (multi-label 35,994 จาก 211,225 รายการ)
2. **การให้คะแนนชุดเดียวกันเมื่อประกาศเป็น 5 หมวด: α = 0.3517** — เปลี่ยนแค่ "ระดับการวัด" ที่ประกาศ ได้ +0.083 และทุกคะแนนแสดงออกได้
3. **MT-Bench pairwise: α = 0.5863** เมื่อ label คือชื่อผู้ชนะ ( admissible) เทียบกับ **0.1542** เมื่อใช้ `model_a`/`model_b` (inadmissible — `model_a` หมายถึงคนละโมเดลในแต่ละ unit ทำให้ marginal และ D_e ไม่มีความหมาย) — คะแนนเสียงชุดเดียวกัน ห่างกัน 3.8 เท่า
4. **เพดานของ panel: majority ของกรรมการที่เหลือตรงกับกรรมการที่ถูกกันออกเพียง 58.3%** (stratum 3 คนตามค่าที่สังเกตได้; หรือ **59.3%** เมื่อแบ่งตามชั้น 3 แถวของระเบียบวิธีหลัง L2) และ **ใน 50.1% ของการทดลอง ไม่มี majority ให้ลอกเลย** (45.3% ในชั้น 3 แถว); ที่ระดับ 5 หมวดได้ 71.8%

ผลพ่วงเชิงระเบียบวิธีที่สำคัญที่สุด: **α แบบ pooled ไม่ตรงกับ stratum ใดในข้อมูลเลย** (0.912 / 0.435 / 0.037 / 0.101 เทียบกับ pooled 0.2685) เพราะชุดข้อมูลนี้ใช้ protocol แบบ *escalate* — ส่ง unit ที่กรรมการเถียงกันไปหา rater เพิ่ม จำนวน rows ต่อ unit จึงเป็นป้ายบอกความยาก ไม่ใช่ตัวแปรกลาง ๆ

---

## 2. คำถามวิจัย

| # | คำถาม | วิธีตอบ | ผล |
| :--- | :--- | :--- | :--- |
| RQ1 | panel มนุษย์ในชุดข้อมูลสาธารณะเชื่อถือได้เพียงใด | α พร้อมช่วงความเชื่อมั่นสองแบบ (units / jackknife) | 0.2685 / 0.3517 / 0.5863 (ตาราง §7.1) |
| RQ2 | การประกาศระดับการวัดเปลี่ยนคำตอบแค่ไหน | วัด α ที่ 28 / 5 / 7 / 3 ค่า บนคะแนนเสียงชุดเดียวกัน | ต่างกันถึง 3.8 เท่า (§7.2) |
| RQ3 | โมเดลที่ทำนาย majority ของ panel ได้สมบูรณ์ จะตรงกับคนใหม่แค่ไหน | plurality ceiling แบบ leave-one-coder-out | 58.3% (59.3% rows-3) / 33.8% / 71.8% (§7.3) |
| RQ4 | เพิ่ม annotator แก้ปัญหาได้หรือไม่ | empirical D-study: สุ่ม k จาก 5 coding ต่อ unit | α แบน ±0.005 แต่ interval แคบลงครึ่ง (§7.5) |
| RQ5 | ต้องใช้ตัวอย่างเท่าไรจึงจะ *demonstrate* ความน่าเชื่อถือ | กฎ analytical + simulation planning | 23–169 unit / 980 unit (§7.6) |
| RQ6 | จะบังคับใช้เกณฑ์นี้ใน CI ได้อย่างไร | TOML spec + CLI gate + exit code | ครบ 4 รหัส (§8) |

---

## 3. ทฤษฎีและตัววัดที่ใช้

### 3.1 Krippendorff's alpha

$$\alpha = 1 - \frac{D_o}{D_e}$$

- $D_o$ = ความไม่สอดคล้องที่ **สังเกตได้** (เฉลี่ยถ่วงน้ำหนักของทุกคู่ที่เทียบกันได้ ภายใน unit)
- $D_e$ = ความไม่สอดคล้องที่ **คาดหวังจาก marginal** ของการกระจายค่า (ถ้าโค้ดเดอร์สุ่มตามสัดส่วนจริง)

ความหมายเชิงปฏิบัติ: $D_e$ สูง = งานยาก (มีหลายหมวดใกล้เคียงกัน) ทำให้ α ต่ำแม้โค้ดเดอร์จะตั้งใจดี ในรายงานนี้ GoEmotions 28 หมวดมี $D_o = 0.6299$, $D_e = 0.8610$ → α = 0.2685 สังเกตว่าคู่สุ่มจะตรงกันแค่ 13.9% (1 − $D_e$) แต่ของจริงตรงกัน 37.0%

### 3.2 สถานะของการให้คะแนน (status model)

ทุกแถวใน long-form table ต้องมีสถานะชัดเจน: `observed`, `abstained`, `inapplicable`, `parse_error`, `provider_error` ไลบรารี **ปฏิเสธ** ที่จะเดา: ถ้ามีค่าที่หายไปโดยไม่มีคอลัมน์ `status` จะได้ `SchemaError`; ถ้ามี `abstained`/`inapplicable` แต่ไม่ประกาศนโยบาย จะได้ `DesignError` ให้ประกาศ `abstain_as` / `inapplicable_as`

นี่คือเหตุผลที่ multi-label 35,994 รายการในงานนี้ถูกบันทึกเป็น `inapplicable` **ไม่ใช่ลบทิ้ง** — ตัวเลขยังอยู่ใน coverage table ให้ตรวจย้อนได้

### 3.3 นโยบายข้อมูลที่หายไป (missing-data policies)

| policy | ความหมาย |
| :--- | :--- |
| `as_missing` | ค่าที่ไม่ใช่ `observed` ไม่ถูกนับ (ไม่ pairable) |
| `as_category` | นับเป็นหมวดหนึ่ง (ใช้เมื่อการไม่ตอบคือข้อมูล) |
| `sensitivity_pessimistic` / `_optimistic` | จำลองกรณีเลวร้าย/ดีที่สุดสำหรับความล้มเหลวของ LLM judge |

ในงานนี้ทั้งสอง policy ให้ค่าเท่ากัน (0.2685) เพราะไม่มีความล้มเหลวประเภท `parse_error`/`provider_error` — เป็น panel มนุษย์ล้วน

### 3.4 ช่วงความเชื่อมั่น: สองคำถามที่ต่างกัน

| scheme | สุ่มซ้ำอะไร | ตอบคำถามว่า |
| :--- | :--- | :--- |
| `units` | ทั้ง unit (โค้ดเดอร์คงที่) | "โน้ตใหม่ ๆ ที่ให้ panel ชุดนี้ให้คะแนน จะได้ α เท่าไร" |
| `coder_jackknife` | ตัดโค้ดเดอร์ออกทีละคน | "ถ้าเปลี่ยนคนทำงาน จะได้ α เท่าไร" |
| `two_way` | unit + coder พร้อมกัน | "unit ใหม่ + โค้ดเดอร์ใหม่" |
| `kalpha` | คู่ของค่า (ตามอัลกอริทึม Krippendorff) | การประมาณแบบดั้งเดิม |

ในงานนี้ units interval แคบ (0.2652–0.2717) เพราะยึดโค้ดเดอร์ 82 คนไว้ ส่วน jackknife กว้างกว่า 4 เท่า (0.2400–0.2969, SE 0.0143) — **ต้องอ้างให้ตรงคำถาม** งานเขียนเชิงนโยบายควรใช้ jackknife, งานประเมินชุดข้อมูลนี้ควรใช้ units

### 3.5 เพดานแบบ plurality (ผู้เขียนนิยามเอง)

สำหรับ unit ที่มี *k* coding: ตัดโค้ดเดอร์ออก 1 คน → หา plurality ของ *k−1* คนที่เหลือ → เทียบกับคนที่ถูกตัด ทำครบทุกคน

- **strict**: นับเฉพาะกรณีที่ plurality มีค่าเดียว (ไม่เสมอ) — ขาดทุนข้อมูลแต่ไม่เดา
- **tie_broken**: ตัดสิน tie แบบ lexicographic เพื่อให้ครบทุก trial
- **no-majority share**: สัดส่วน trial ที่ *ไม่มี* plurality เลย — เป็นผลลัพธ์สำคัญไม่แพ้ accuracy เพราะบอกว่า "ป้ายที่โมเดลควรลอก" ไม่มีอยู่จริง

### 3.6 การวางแผนขนาดตัวอย่าง

- **analytical** (`plan_krippendorff`): สูตร Bloch & Kraemer (1989) ตามตาราง Krippendorff
  $n_{values} = \lceil 2z_p^2 [\frac{(1+\alpha_{min})(3-\alpha_{min})}{4(1-\alpha_{min})p_c(1-p_c)} - \alpha_{min}] \rceil$
  เร็วมาก (milliseconds) แต่สมมติว่าค่าภายใน unit เป็นอิสระ เหมาะกับการตอบ "ต้องมีกี่ unit เพื่อ *demonstrate* α ≥ เกณฑ์ เมื่อเชื่อว่า α ถึงเกณฑ์แล้ว"
- **simulation** (`plan_alpha`): จำลอง panel ทั้งชุด รองรับ dependence ภายใน unit, missingness, hard items — ตอบ "ต้องมีกี่ unit เพื่อให้ power 80% เมื่อ α จริงสูงกว่าเกณฑ์เล็กน้อย"

---

## 4. แหล่งข้อมูลและการตรวจสอบ (Phase 0)

### 4.1 ชุดข้อมูล

| ชุด | Hugging Face repo | revision sha | ไฟล์ | ขนาด | สัญญาอนุญาต | โครงสร้าง |
| :--- | :--- | :--- | :--- | ---: | :--- | :--- |
| GoEmotions (raw) | `google-research-datasets/go_emotions` | `add492243ff905527e67aeb8b80c082af02207c3` | `raw/train-00000-of-00001.parquet` | 24.83 MB | Apache-2.0 | 211,225 แถว = 1 rating/แถว มี `rater_id`, 28 คอลัมน์ binary |
| MT-Bench human | `lmsys/mt_bench_human_judgments` | `f7d2896d2cc5d80f8b55c2bbc722613555233c25` | `data/human-00000-of-00001-...parquet` | 738.6 KB | CC BY 4.0 | 3,355 โหวต: `question_id`, `model_a`, `model_b`, `winner`, `judge`, `turn` |

ทั้งคู่ **ฟรี 100% ไม่ต้องมี key ไม่ต้องมีบัตร ไม่ต้องสมัคร** ดาวน์โหลดผ่าน URL ที่ฝัง sha ไว้ (`resolve/<sha>/<path>`) ทำให้เนื้อหา pin ได้และตรวจ row count ก่อนใช้ (`corpora._download`)

### 4.2 ตารางการตรวจสอบ (probe log, 2026-12-12 UTC)

| probe | สถานะ | bytes | latency | ผลที่ได้ |
| :--- | ---: | ---: | ---: | :--- |
| `pypi.org/pypi/reliability-lab/json` | 200 | — | 0.25 s | 0.7.0 wheel + sdist, BSD-3-Clause |
| `/api/datasets/…/go_emotions` | 200 | 4,931 | 0.37 s | licence `apache-2.0`, sha, lastModified 2024-01-04 |
| `/datasets-server/rows` (raw, 3 แถว) | 200 | 4,934 | 0.48 s | ยืนยันว่ามี `rater_id` จริง, `num_rows_total` = 211,225 |
| `/statistics` (simplified) | 200 | 759 | 0.20 s | 43,410 ตัวอย่าง, ฮิสโตแกรมจำนวน label |
| ดาวน์โหลด parquet | 200 | 24,828,322 | 7.40 s | 24.83 MB |
| `/datasets-server/rows` (MT-Bench `default/human`) | 200 | 10,871 | 0.50 s | 3,355 โหวต, 65 judges |
| `/api/datasets/…/mt_bench_human_judgments/tree` | 200 | — | — | พบ parquet 2 split (`human`, `gpt4_pair`) |
| path เก่า `data/full_dataset/goemotions_1.csv` | **404** | 15 | 0.27 s | path ถูกย้าย → เดิน tree แทนการเดาชื่อไฟล์ |

**บทเรียนจาก probe**: การเดา path แบบเก่า (CSV) ล้มเหลวเพราะ repo เปลี่ยนเป็น parquet; การเดาชื่อ config (`en`, `fr-FR`) ก็ได้ 404 เพราะ config จริงคือ `default` — ต้อง enumerate จาก API ไม่ใช่เดา

### 4.3 ข้อสังเกตเชิงโครงสร้างที่พบตอนสำรวจ

- จำนวน rating ต่อ unit ไม่เท่ากัน: **1→70, 2→592, 3→37,335, 4→2,104, 5→17,910** (98.9% มี ≥3)
- ภาระของ rater ไม่เท่ากัน: median 2,069 รายการ, min 1, max 10,508 (82 คน)
- multi-label: 35,994 / 211,225 (17.04%); ไม่มี label เลย 3,411 รายการ
- `example_very_unclear` เป็น `False` ทั้ง 211,225 แถว — **คอลัมน์ตาย** ใช้กรองไม่ได้
- บัตรข้อมูลเขียนว่า "3 English-speaking crowdworkers" แต่ไฟล์มี 82 rater id และ 30.9% ของ unit มี 5 แถว → เอกสาร protocol ไม่ตรงกับ release

---

## 5. ระเบียบวิธี — ภาพรวม

```
[Phase 0] probe แหล่งข้อมูล (HTTP จริง, licence, row count)
      │
      ▼
[L1] วัดเพดาน: long-form + status → α (ทุก policy) → skew, jackknife
      │        → subreddit slices → plurality ceiling
      ▼
[L2] ตัดสินใจ: coefficient ladder → protocol strata → coder curve
      │        → planning → adjudication queue → verdicts
      ▼
[L3] บังคับใช้: TOML spec → frozen manifest → export → gate (exit 0/1/2/3) → CI
```

หลักการที่ใช้ตลอดทั้งสามชั้น: **(ก)** ทุกการแปลงข้อมูลต้องประกาศ (level, value domain, status) **(ข)** ทุกตัวเลขต้องมีช่วงความเชื่อมั่นและต้องบอกว่า interval นั้นตอบคำถามอะไร **(ค)** ทุกข้อสรุปต้องมี gate ที่ทำให้มันพังได้

---

## 6. ระเบียบวิธี — L1: การวัดเพดาน

### ขั้นที่ 1 — โหลดและตรวจความสมบูรณ์

`corpora._download()` ดาวน์โหลดพาร์เก็ตจาก URL ที่ฝัง sha แล้วเทียบจำนวนแถวกับค่าที่คาด (`expected_rows`) ก่อนคืนค่า — ถ้า Hugging Face เปลี่ยนเนื้อหา จะพังทันทีแทนที่จะเงียบ ๆ

### ขั้นที่ 2 — แปลงเป็น long-form พร้อมสถานะ

`corpora.goemotions_long(level)` สร้างตาราง 5 คอลัมน์: `unit`, `rater`, `value`, `status`, `rows` (จำนวน rating rows ของ unit ตาม protocol) และ `subreddit` สำหรับการ slicing

- **level="28"**: ถ้า rating มี 1 label → `observed` พร้อมชื่ออารมณ์; ถ้ามี 0 label → `neutral` (`observed`); ถ้ามี ≥2 label → `status="inapplicable"` (แสดงออกที่ระดับนี้ไม่ได้)
- **level="5"**: ยุบเป็น Neutral / Positive / Negative / Ambiguous / Mixed — ทุก rating แสดงออกได้ จึงเป็น `observed` ทั้งหมด

`rows` ถูกคำนวณจากตารางดิบ (ไม่ขึ้นกับ level) เพราะเป็นตัวแทน protocol ไม่ใช่ encoding — รายละเอียดนี้สำคัญมาก ดู §10 ข้อ 2

### ขั้นที่ 3 — ประกาศ semantics และสร้าง study

```python
ratings = rl.RatingFrame.from_long(frame[["unit","rater","value","status"]],
                                   unit="unit", rater="rater", value="value", status="status")
study = rl.ReliabilityStudy(ratings, measurement="nominal", values=VALUES,
                            coders=rl.CoderSpec(by="rater_id"), design="human_panel",
                            inapplicable_as="missing")   # จำเป็นเมื่อมี inapplicable
```

จุดที่ไลบรารีบังคับ (และทำให้งานนี้ถูก):
`from_long` ปฏิเสธค่า NaN ที่ไม่มี `status`; `CoderSpec` รับเฉพาะชื่อ canonical (`rater_id`, `model_id`, `model_family`, `condition_id`, `run_id`) ไม่รับชื่อคอลัมน์ต้นทาง; unit+coder ซ้ำจะถูกปฏิเสธพร้อมรายชื่อคู่ที่ผิด (ซึ่งจับบั๊กของผมเองใน MT-Bench — §10 ข้อ 4)

### ขั้นที่ 4 — คำนวณ α และส่วนประกอบ

`result = study.alpha()` ให้ `alpha`, `d_o`, `d_e`, `observed_agreement`, `n_pairable_values/units/unpairable_units`, `per_unit`, `coincidence`, `expected`, `category_distribution`, `coverage` (สถานะรายคน, density) และ `diagnostics` (`category_skew`, `coder_agreement`)

### ขั้นที่ 5 — ช่วงความเชื่อมั่นสองแบบ

```python
boot = result.bootstrap(scheme="units", n_resamples=2000, random_state=7)
jack = result.coder_jackknife()          # ต้องมี ≥3 coders
```

- units: 2,000 resamples (≈30 s บน 58k unit)
- jackknife: คำนวณ 82 ครั้ง + ตาราง influence (ใครขยับ α มากที่สุด)

### ขั้นที่ 6 — เพดาน plurality

`ceiling.plurality_ceiling(frame, k)` กรองเฉพาะ `status == "observed"` และ `value` ที่ไม่ว่าง จัดกลุ่มตาม unit แล้วทำ leave-one-out ตาม §3.5 รายงานทั้ง strict, tie_broken และ tie_share (ภายหลังพบว่า k ต้อง ≥3 — ดู §10 ข้อ 5)

### ขั้นที่ 7 — slice sweep

แบ่งตาม subreddit ที่มี ≥150 unit แล้วคำนวณ α + bootstrap 400 resamples ต่อ slice (167 slice) เพื่อทดสอบว่า α เป็นสมบัติของ corpus หรือของ slice

### ขั้นที่ 8 — ส่งออก artifacts

ต่อ study: `study.json` (สรุปตัวเลข), `alpha.json` (report เต็ม), `tables/*.parquet`, `per_unit.parquet`, และรูป 3 ใบ (`policy_forest.png`, `coincidence.png`, `coder_influence.png`) พร้อม `index.json` รวมทุก study + provenance

---

## 7. ผลลัพธ์

### 7.1 ตารางหลัก: สี่การประกาศ บนข้อมูลจริง

| study | ค่าในโดเมน | units | observed | inapplicable | α | 95% (units) | 95% (jackknife) | D_o | D_e | agreement | หมวดที่มีผล |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- | :--- | ---: | ---: | ---: | ---: |
| `goemotions_28` | 28 | 58,011 | 175,231 | 35,994 | **0.2685** | 0.2652–0.2717 | 0.2400–0.2969 | 0.630 | 0.861 | 0.370 | 14.43 |
| `goemotions_5` | 5 | 58,011 | 211,225 | 0 | **0.3517** | 0.3485–0.3552 | 0.3246–0.3789 | 0.484 | 0.746 | 0.516 | 4.32 |
| `mtbench_contestant` | 7 | 1,814 | 3,354 | 0 | **0.5863** | 0.5536–0.6154 | 0.5425–0.6300 | 0.335 | 0.809 | 0.665 | 5.74 |
| `mtbench_positional` | 3 | 1,814 | 3,354 | 0 | 0.1542 | 0.1161–0.1925 | 0.0958–0.2126 | 0.550 | 0.650 | 0.450 | 2.92 |

![สี่การประกาศ บน panel เดียวกัน](../artifacts/l1/figures/studies_forest.png)

*อ่านรูป*: แท่งหนาจาง = units interval (โค้ดเดอร์คงที่), แท่งบาง = jackknife (โค้ดเดอร์เป็นตัวอย่าง) ทั้งสี่ค่าอยู่ใต้เส้น 0.667

### 7.2 ความไวต่อการประกาศ (RQ2)

MT-Bench: 3,354 โหวตชุดเดียวกัน
- label = ชื่อผู้ชนะ (6 โมเดล + tie): **α = 0.5863**
- label = `model_a`/`model_b`/tie: **α = 0.1542**

เหตุผล: `model_a` หมายถึงคนละโมเดลในแต่ละ unit ค่า marginal ที่รวมกันจึงไม่มีความหมาย และ $D_e$ ก็ไม่มีความหมายตาม ค่านี้เก็บไว้เป็น **ตัวอย่างของการประกาศที่ผิด** ไม่ใช่ผลลัพธ์

GoEmotions: 211,225 rating ชุดเดียวกัน
- 28 หมวด (ทิ้ง multi-label เป็น inapplicable): 0.2685
- 5 หมวด (เก็บครบทุก rating): 0.3517

### 7.3 เพดาน plurality (RQ3)

| ชุด | k | units | trials (มี plurality เดียว) | accuracy | ไม่มี majority | accuracy (tie_broken) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 28-way | 3 | 25,829 | 38,661 | **0.5829** | 0.501 | 0.4742 |
| 28-way | 5 | 9,014 | 30,159 | 0.3380 | 0.331 | 0.2653 |
| 5-way | 3 | 37,335 | 68,250 | **0.7180** | 0.391 | 0.5880 |
| 5-way | 5 | 17,910 | 73,232 | 0.5013 | 0.182 | 0.4645 |
| MT pairwise | 3 | 271 | 513 | 0.7661 | 0.369 | 0.6630 |

![เพดานและส่วนที่ไม่มี majority](../artifacts/l1/figures/ceiling_bars.png)

ข้อควรระวังเชิงตัวเลข: แท่งน้ำเงินเป็น **conditional** (เฉพาะ trial ที่มี plurality) แท่งแดงเป็น **unconditional** — สองแท่งรวมกันไม่เท่ากับ 100% และไม่ควรอ่านแบบนั้น

### 7.4 การแบ่งชั้นตาม protocol (ผลที่เปลี่ยนการตีความทั้งหมด)

| rows/unit | units | α 28-way | α 5-way |
| ---: | ---: | :--- | :--- |
| 1 | 70 | (ไม่พอสำหรับการประมาณที่มั่นคง) | — |
| 2 | 592 | 0.9120 [0.8843, 0.9441] | 0.8167 [0.7805, 0.8552] |
| 3 | 37,335 | 0.4354 [0.4305, 0.4404] | 0.4679 [0.4626, 0.4727] |
| 4 | 2,104 | 0.0371 [0.0294, 0.0460] | 0.1065 [0.0972, 0.1203] |
| 5 | 17,910 | 0.1008 [0.0980, 0.1041] | 0.2184 [0.2142, 0.2236] |
| **pooled** | 58,011 | **0.2685** | **0.3517** |

![α แยกตามชั้น](../artifacts/report/figures/strata_alpha.png)

pooled ไม่ตรงกับ stratum ใดเลย มันคือค่าเฉลี่ยถ่วงน้ำหนักระหว่างประชากร α≈0.91 กับ α≈0.04

![รูปร่างของ corpus และจุดที่การยุบ label กัด](../artifacts/report/figures/panel_shape.png)

panel ขวาคือหลักฐานว่า **การตัดทิ้งไม่สุ่ม**: สัดส่วน rating ที่แสดงออกไม่ได้ที่ 28 ค่า ต่างกันตาม stratum (10.0% / 16.3% / 19.1% / 14.4% / 14.8%)

### 7.5 จำนวน annotator: precision ไม่ใช่ reliability (RQ4)

สุ่ม *k* จาก 5 coding ภายใน stratum 5 rows:

| k | α 28-way | ความกว้าง interval | α 5-way | ความกว้าง interval |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 0.0974 | 0.0145 | 0.2146 | 0.0180 |
| 3 | 0.0990 | 0.0095 | 0.2149 | 0.0129 |
| 4 | 0.1016 | 0.0082 | 0.2199 | 0.0105 |
| 5 | 0.1008 | 0.0070 | 0.2184 | 0.0092 |

![α แทบไม่ขยับเมื่อเพิ่ม annotator](../artifacts/l2/figures/alpha_by_coders.png)

α แบนภายใน ±0.005 แต่ความกว้าง interval ลดลงครึ่ง — **จ้างคนเพิ่มได้ค่าประมาณที่แม่นขึ้นของตัวเลขเดิม ไม่ได้ตัวเลขที่ดีขึ้น**

### 7.6 การวางแผน (RQ5)

| คำถาม | คำตอบ |
| :--- | :--- |
| demonstrate α ≥ 0.667 ที่ prevalence 0.341 (3 coder, α = 0.05, two-sided) | **23 units** |
| เท่ากัน ที่ prevalence 0.10 | 58 units |
| เท่ากัน ที่ prevalence ของ label หายากสุด (0.032) | 169 units |
| demonstrate α ≥ 0.667 เมื่อ α จริง = 0.70, power 80% (simulation, n_sim=120) | **980 units** |

corpus มี 58,011 unit อยู่แล้ว → **ขนาดตัวอย่างไม่เคยเป็นข้อจำกัด**

### 7.7 Coefficient ladder (RQ: ตัววัดเลือกคำตอบไหม)

| study | α | Gwet AC1 | Conger κ | Fleiss κ |
| :--- | ---: | ---: | ---: | ---: |
| `goemotions_28` | 0.2685 | 0.3805 (0.3770–0.3839) | 0.3190 (0.3145–0.3236) | 0.3130 (0.3094–0.3166) |
| `goemotions_5` | 0.3517 | 0.4363 | 0.3876 | 0.3831 |
| `mtbench_contestant` | 0.5863 | 0.6193 | 0.6011 | 0.5991 |

![ตัววัดสี่ตัวบนข้อมูลชุดเดียวกัน](../artifacts/l2/figures/coefficient_ladder.png)

ต่างกัน 0.05–0.11 — พอจะพลิกคำตัดสินเมื่อค่าอยู่ใกล้เกณฑ์ แต่ไม่พอช่วย corpus ที่ต่ำกว่าอยู่ 0.3–0.4 ไลบรารี **ปฏิเสธ** ที่จะคำนวณ: Cohen's κ (ต้องมี 2 coder พอดี; ข้อมูลนี้มี 82/65), ICC และ G-theory (ต้องเป็นค่าตัวเลข เชิงช่วง; หมวดอารมณ์ไม่ใช่ตัวเลข) — การปฏิเสธเหล่านี้คือผลลัพธ์ ไม่ใช่ error

### 7.8 คิว adjudicate (RQ: ควรแก้ unit ไหนก่อน)

| ส่วนบนสุดของ unit | สัดส่วนของ disagreement ทั้งหมด (28-way) |
| :--- | ---: |
| 1% (580 unit) | 2.7% |
| 5% (2,901) | 12.7% |
| 10% (5,801) | 24.3% |
| 25% (14,503) | 52.8% |

![Disagreement กระจายตัว ไม่ใช่ 80/20](../artifacts/l2/figures/queue_concentration.png)

และคิวขึ้นกับระดับที่ประกาศ: top-1,000 ของ 28-way กับ 5-way ซ้ำกันแค่ **92 unit** (Jaccard 0.048)

### 7.9 slice ตามชุมชน (167 subreddit ที่มี ≥150 unit)

- ต่ำสุด: `NYGiants` 0.2092 [0.1544, 0.2566] (184 unit)
- สูงสุด: `self` 0.3825 [0.3214, 0.4342] (195 unit)
- มัธยฐาน 0.2695; มีเพียง 0.6% ของ slice ที่ขอบล่างเกิน 0.30

![heatmap ส่วนเหลือ (observed − expected)](../artifacts/l1/figures/goemotions_28_residual.png)

heatmap นี้แทนรูป coincidence 28×28 ของไลบรารี ซึ่งอ่านไม่รู้เรื่องเพราะ label ทับกัน (ดู §10 ข้อ 3) — ค่าคือ log1p(observed) − log1p(expected) ของ 12 หมวดที่มีมวลมากสุด

---

## 8. ระเบียบวิธี — L3: การบังคับใช้ (gate)

### ขั้นที่ 1 — สร้าง TOML spec จากค่าคงที่ชุดเดียวกับที่วิเคราะห์

`specs.py` เขียน `study/*.toml` โดยดึง `values` จาก `corpora.EMOTIONS` / `GROUPS5` และรายชื่อโมเดลจากข้อมูลจริง → value domain ระหว่าง study กับ gate ไม่มีทางเพี้ยนจากกัน

```toml
[study]
measurement = "nominal"
values = ["admiration", … , "neutral"]
coders = ["rater_id"]
design = "human_panel"
inapplicable_as = "missing"

[columns]
unit = "unit_id"
rater = "rater_id"
value = "value"
status = "status"

[bootstrap]
scheme = "units"; method = "percentile"; confidence = 0.95; n_resamples = 1000; seed = 7

[gate]
min_alpha = 0.667
min_low = 0.60
strict = false
```

### ขั้นที่ 2 — แช่แข็ง audit set

`manifest.py`: เลือก unit ที่ `sha256(f"{seed}:{unit}")` น้อยที่สุด n ตัว → เก็บรายการ id + digest + corpus sha ลง `study/manifests/<study>.json`; ทุกครั้งที่โหลดจะคำนวณ digest ใหม่ **ถ้าไฟล์ถูกแก้ จะพังด้วย "digest mismatch"**

เหตุผล: gate ที่รันบนตัวอย่างใหม่ทุกรอบ แยกไม่ออกระหว่าง regression กับ noise ของการสุ่ม

### ขั้นที่ 3 — export ตาราง canonical

`export.py` เขียน `data/audit/<study>.parquet` คอลัมน์ `unit_id, rater_id, value, status` (บวก `condition_id`, `model_id` สำหรับ fixture ที่มี trace) กรองด้วย manifest

### ขั้นที่ 4 — เรียกไลบรารีและแปลง exit code

`gate.py` เรียก `reliability-lab evaluate <spec> <parquet> --output <report>` แล้วอ่าน `report.json` กลับมา แสดง `alpha` และ verdict:

```
goemotions_28          alpha=0.2725   exit=2 threshold failure
goemotions_5           alpha=0.3507   exit=2 threshold failure
mtbench_contestant     alpha=0.5863   exit=2 threshold failure
synthetic_pass         alpha=0.8469   exit=0 pass
trace_fixture          alpha=0.7951   exit=3 pass with findings
```

| exit | ความหมาย | เกิดจริงในงานนี้ |
| ---: | :--- | :--- |
| 0 | ผ่าน | `synthetic_pass` (panel จำลอง α=0.85) |
| 1 | usage / schema error | ระหว่างพัฒนา: คอลัมน์ `status` มีค่าเป็นชื่อโมเดล |
| 2 | ต่ำกว่าเกณฑ์ | corpus ทั้งสาม |
| 3 | ผ่านแต่มี design finding | `trace_fixture`: สอง condition ต่างทั้ง prompt และ temperature (TraceWarning) |

**gate ที่เปิดได้เท่านั้นจึงจะเป็น gate** — จึงมี fixture ที่ผ่าน (0) และ fixture ที่ผ่านพร้อมคำเตือน (3) ไม่ใช่มีแต่ของที่พัง

### ขั้นที่ 5 — CI

`.github/workflows/reliability-gate.yml`: ติดตั้ง → สร้าง spec → export → `gate --expect study/expected_exit_codes.json` → pytest → อัปโหลด artifacts → สรุปตารางลง step summary รหัสที่คาดหวังถูก **ประกาศล่วงหน้าในไฟล์** ถ้า gate ตัวใดเบี่ยง CI แดง — ไม่ใช่แก้ตัวเลขตามผล

---

## 9. การทำซ้ำ (reproducibility)

### 9.1 คำสั่งทั้งหมด

```bash
python -m venv .venv
# Activate .venv (Linux/macOS: source .venv/bin/activate | Windows: .venv\Scripts\Activate.ps1)
python -m pip install -r requirements.txt

PYTHONPATH=src python -m alphaceiling.run_l1      # ~90 s
PYTHONPATH=src python -m alphaceiling.run_l2      # ~145 s
PYTHONPATH=src python -m alphaceiling.specs
PYTHONPATH=src python -m alphaceiling.export
PYTHONPATH=src python -m alphaceiling.gate --study all \
    --expect study/expected_exit_codes.json --out artifacts/gate/results.json
PYTHONPATH=src python -m pytest tests -q          # 22 passed
```

### 9.2 ผลการตรวจซ้ำแบบ clean room (2026-12-12)

ลบ `data/audit` และ `artifacts/gate` ทั้งหมด แล้วรัน specs → export → gate → tests ใหม่:
**5/5 gate ตรงกับ exit code ที่ประกาศ, 22 tests ผ่าน, exit 0** ผลลัพธ์ `results.json` ออกมาเหมือนเดิมทุกไบต์ (seed คงที่)

### 9.3 ค่า seed

| ที่ใช้ | ค่า |
| :--- | ---: |
| bootstrap ทุกครั้ง | 7 |
| การเลือก audit set | 7 |
| `simulate_ratings` (fixture) | 11 |
| fixture trace (numpy) | 3 |

### 9.4 ข้อผูกพันด้านสัญญาอนุญาต

- GoEmotions: Apache-2.0 — ต้องเก็บ NOTICE/attribution; ข้อความ Reddit ต้นฉบับมี username อยู่ในข้อมูล จึงไม่ควร redistribute นอกเหนือจากที่สัญญาอนุญาต และคิว 200 แถวใน `artifacts/l2/queue_*.csv` ตัดข้อความที่ 160 ตัวอักษรและไม่เก็บ username
- MT-Bench human judgments: CC BY 4.0 — ต้องให้เครดิต (`lmsys/mt_bench_human_judgments`)
- reliability-lab: BSD-3-Clause

---

## 10. ข้อผิดพลาดที่พบและวิธีแก้ (ส่วนที่สำคัญที่สุดของระเบียบวิธี)

การวัดซ้ำได้ต้องหมายถึงการวัดที่ *ยอมรับว่าเคยผิด* รายการนี้คือทุกจุดที่ตัวเลขหรือข้อสรุปของผมเปลี่ยนระหว่างทำงาน

| # | ข้อผิดพลาด | อาการที่ตรวจพบ | วิธีแก้ | ผลต่อรายงาน |
| ---: | :--- | :--- | :--- | :--- |
| 1 | **pooled ceiling 36.6%** | ตัวเลข exploratory (probe) ไม่ตรงกับ estimator จริง | probe รวม unit ที่มี 3–5 coding เข้าด้วยกันแล้วหยิบ 3 ค่าแรก; เขียน estimator ใหม่ให้แบ่งชั้นตาม k | 36.6% ถูก **retire**; ค่าที่ใช้คือ 58.3% (k=3) / 33.8% (k=5) + สัดส่วนไม่มี majority |
| 2 | **stratum ที่ผูกกับ "observed codings"** | ได้ α ที่ไม่ monotone: 0.40 / 0.39 / 0.08 / 0.11 | จำนวน observed ผันตามการยุบ label ไม่ใช่ protocol → เปลี่ยนไปแบ่งชั้นด้วย `rows` (rating rows ต่อ unit) | ได้ gradient จริง 0.91 / 0.44 / 0.04 / 0.10 และปิดสมมติฐานเรื่อง escalate |
| 3 | **"adjudication queue สั้น"** | ตั้งชื่อรูปไว้ก่อนวัด | วัดจริง: top 10% ถือ 24.3%, top 25% ถือ 52.8% | เปลี่ยนชื่อเป็น "Disagreement is diffuse" และแก้ข้อสรุปใน findings |
| 4 | **unit+coder ซ้ำใน MT-Bench** | `DesignError: 1,666 (unit, coder) pairs have more than one row` | unit ต้องรวม `turn`; หลังแก้เหลือ 1 กรณีจริง (Q128, claude-v1 vs gpt-3.5-turbo, t1, author_0 บันทึก tie ซ้ำโดยสลับคอลัมน์) | บันทึกเป็นข้อสังเกตคุณภาพข้อมูลของ corpus |
| 5 | **ลำดับ tuple กับชื่อคอลัมน์สลับกันใน fixture** | `unknown status labels ['qwen2.5-7b']` | คอลัมน์ `status` มีค่าเป็นชื่อโมเดล; แก้ลำดับ tuple | แสดงว่าไลบรารีปฏิเสธข้อมูลผิดรูปแทนที่จะเดา |
| 6 | **"30% ของ corpus อ่านไม่ได้"** ในร่าง writeup | ตรวจเลขกับ artifacts | 17.04% ของ rating / 10.4% ของ unit | แก้ใน writeup EN/FR |
| 7 | **CoderSpec รับชื่อคอลัมน์ต้นทาง** | `DesignError: CoderSpec fields must be among ['rater_id', …]` | ใช้ชื่อ canonical แล้ว map ที่ `from_long` | บันทึกใน skill |
| 8 | **ICC/G-theory บนข้อมูล nominal** | `DesignError: require numeric values in the declared value domain` | ไม่ใช่บั๊ก — ไลบรารีถูก; บันทึกเป็นการปฏิเสธที่มีความหมาย | กลายเป็นเนื้อหา §7.7 |

---

## 11. ข้อจำกัด

1. **Reliability ≠ validity** ทั้งรายงานวัดความสอดคล้อง ไม่ได้วัดความถูกต้อง panel อาจสอดคล้องกันและผิดพร้อมกันได้
2. **GoEmotions ceiling ที่ 28 ค่า อคติขึ้น (optimistic)** เพราะตัด 14,594 จาก 37,335 unit ของ stratum 3 rows ที่มี multi-label ออก (ต้องมีทุก rating เป็น observed จึงจะหา plurality ได้) — ค่าที่ 5 ค่าไม่มีการตัดทิ้งและเชื่อถือได้กว่า
3. **MT-Bench pooled marginal**: ภายในคู่เดียวมีค่าได้แค่ 3 ค่า แต่ marginal ที่ใช้คำนวณ $D_e$ มี 7 หมวด → 0.5863 เป็นค่าอนุรักษ์นิยม
4. **ไม่มีการทดลองกับ LLM judge** ตามที่ตกลงไว้ (human-panel only) ข้อสรุปเรื่อง "judge แทนคนได้ไหม" อยู่นอกขอบเขต — เป็นงานถัดไป (`JudgeGate`)
5. **audit set 5,000 unit** ให้ α 0.2725 เทียบกับ 0.2685 ของทั้ง corpus — ต่างจากตัวอย่าง ไม่ใช่การเปลี่ยนแปลงของข้อมูล
6. **slice ระดับ subreddit** มี 167 ชิ้น ขนาด ~200 unit ต่อชิ้น → ช่วง ±0.04–0.05 รายงานเฉพาะที่ interval ไม่ทับกัน

---

## 12. ข้อสรุปและงานถัดไป

**ข้อสรุป:** ชุดข้อมูลทั้งสองชุดไม่สามารถใช้เป็น ground truth ในระดับที่ตีพิมพ์ได้ และปัญหาไม่ได้อยู่ที่จำนวน annotator หรือขนาดตัวอย่าง แต่อยู่ที่ **ชุดหมวดและระดับการวัด** ข้อสรุปนี้ defense ได้เพราะ (ก) มีช่วงความเชื่อมั่นทุกระดับ (ข) ผ่านการทดสอบความไวต่อ coefficient และ encoding (ค) ถูกบังคับใช้ด้วย gate ที่ล้มเหลวได้จริง

**งานถัดไป (ตามลำดับความคุ้มค่า):**

1. push repo ขึ้น GitHub + เปิด Pages สำหรับ writeup EN/FR
2. เขียน blog post จาก `docs/writeup-EN.md` (มีรูปครบแล้ว)
3. ถ้าต้องการทดสอบฝั่ง LLM: `JudgeGate` (HelpSteer2 + quant ladder ของ Qwen2.5) ซึ่งใช้ `compare(margin, non_inferiority)` และ `plan_non_inferiority` (1,165 unit ที่ margin 0.05) — ต้องใช้ CPU ~2 ชม. ต่อ 400 unit ที่ 3B

---

## ภาคผนวก A — โครงสร้างไฟล์

```
alphaceiling/
├── src/alphaceiling/
│   ├── corpora.py      # loader ที่ pin sha + ตรวจ row count
│   ├── ceiling.py      # plurality ceiling (k ≥ 3)
│   ├── manifest.py     # audit set แช่แข็ง + digest
│   ├── run_l1.py       # การวัด (α, policy, skew, jackknife, slices, ceilings)
│   ├── run_l2.py       # การตัดสินใจ (coefficients, strata, coder curve, planning, queues)
│   ├── figures.py      # รูปทั้งหมด
│   ├── specs.py        # TOML specs
│   ├── export.py       # ตาราง canonical + fixtures
│   └── gate.py         # เรียก CLI และแปลง exit code
├── study/              # *.toml, manifests/*.json, expected_exit_codes.json
├── tests/              # 22 tests (unit + integration)
├── docs/               # findings L1/L2, writeup EN/FR, รายงานฉบับนี้
├── artifacts/          # l1/, l2/, gate/, report/figures/
├── research/           # charter + probes ที่ใช้สำรวจ
└── .github/workflows/  # reliability-gate.yml
```

## ภาคผนวก B — ประวัติ commit

| commit | เนื้อหา |
| :--- | :--- |
| `ba514cb` | L1: สี่การศึกษา + ceiling + artifacts |
| `10f0e3f` | รูปศึกษา: forest, residual, ceiling bars |
| `b296160` | docs: ชี้ไปที่รูป |
| `979c7a6` | L2: coefficient ladder, strata, coder curve, planning, queues |
| `98710d4` | L3: gate, manifests, CI, writeups EN/FR |
| `8df1ef9` | docs: รายงานฉบับภาษาไทย + รูปเพิ่มเติม 2 ใบ + renderer |

## ภาคผนวก C — อภิธาน

| คำ | ความหมายในรายงานนี้ |
| :--- | :--- |
| **unit** | หน่วยที่ถูกให้คะแนน (comment, คำถาม, คู่โมเดล) |
| **coding / rating** | การให้คะแนนหนึ่งครั้งของโค้ดเดอร์หนึ่งคนบน unit หนึ่ง |
| **inapplicable** | การให้คะแนนที่มีอยู่จริงแต่แสดงออกในโดเมนที่ประกาศไม่ได้ (เช่น multi-label ในโดเมนค่าเดียว) |
| **admissible value domain** | โดเมนที่ทุกค่าใน unit มีความหมายเดียวกัน (ชื่อผู้ชนะ = ได้; `model_a` = ไม่ได้) |
| **stratum** | กลุ่ม unit ตามจำนวน rating rows (protocol) |
| **plurality ceiling** | ความแม่นยำสูงสุดที่ทำได้ถ้าลอก majority ของ panel |
| **gate** | การตรวจอัตโนมัติที่ให้ผล ผ่าน/ไม่ผ่าน ตามเกณฑ์ที่ประกาศล่วงหน้า |
