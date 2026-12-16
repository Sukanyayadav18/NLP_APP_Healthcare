# Healthcare Dataset Manifest — Group 133 (Assignment 1, GS-6)

Curated multimodal healthcare dataset for the Multimodal RAG system.
All sources are publicly available; the assigned domain is **Healthcare**
only. 14 files total: **7 PDFs + 3 TXT + 4 images**, covering all four
mandated file types with strong visual content.

Last verified: every PDF opens, has extractable text, and page/image counts
below were measured with PyMuPDF (`scripts/verify_dataset.py`); every image
was fully decoded with Pillow.

## 1. Long PDFs — `01_long_pdfs/` (reports with charts, tables, figures)

| # | File | Pages | Extractable text | Embedded images | Size |
|---|------|-------|------------------|-----------------|------|
| L1 | `WHO_World_Health_Statistics_2024.pdf` | 96 | 263,479 chars | 6 | 4.73 MB |
| L2 | `WHO_NCD_Progress_Monitor_2022.pdf` | 234 | 300,094 chars | 42 | 2.10 MB |
| L3 | `WHO_Global_Tuberculosis_Report_2024.pdf` | 69 | 218,751 chars | 21 | 4.34 MB |

| File | Source (public) | Visual/table content | Licence |
|------|-----------------|----------------------|---------|
| L1 | WHO, *World health statistics 2024* — https://www.who.int/publications/i/item/9789240094703 (PDF via iris.who.int bitstream `74b12494-…-18442147e1fb`) | SDG indicator charts, country tables, life-expectancy and disease-burden figures | CC BY-NC-SA 3.0 IGO |
| L2 | WHO, *Noncommunicable diseases progress monitor 2022* — https://www.who.int/publications/i/item/9789240047761 (iris bitstream `db06a907-…-a7eb3623e489`) | 194-country indicator tables, NCD mortality charts (cardiovascular, diabetes, cancer, chronic respiratory) | CC BY-NC-SA 3.0 IGO |
| L3 | WHO, *Global tuberculosis report 2024* — https://www.who.int/publications/i/item/9789240101531 (iris bitstream `7292c91e-…-0200f06961ea`) | TB incidence/mortality charts, country tables, diagnostic cascade figures | CC BY-NC-SA 3.0 IGO |

## 2. Short PDFs — `02_short_pdfs/` (brochures, booklets, infographics)

| # | File | Pages | Extractable text | Embedded images | Size |
|---|------|-------|------------------|-----------------|------|
| S1 | `WHO_Patient_Safety_Making_Health_Care_Safer.pdf` | 20 | 32,853 chars | 26 | 1.90 MB |
| S2 | `WHO_Avoiding_Heart_Attacks_and_Strokes.pdf` | 48 | 82,118 chars | 55 | 2.31 MB |
| S3 | `WHO_5_Moments_for_Medication_Safety_Infographic.pdf` | 1 | 1,815 chars | 0 (vector artwork) | 0.24 MB |
| S4 | `NHS_Physical_Activity_Infographic.pdf` | 1 | 363 chars | 127 tiles | 0.51 MB |

| File | Source (public) | Visual content | Licence |
|------|-----------------|----------------|---------|
| S1 | WHO, *Patient Safety: Making health care safer* — https://www.who.int/publications/i/item/WHO-HIS-SDS-2017.11 (iris bitstream `557f8643-…-49e484bf3e51`) | Patient-safety brochure with icons, photos, call-out boxes | CC BY-NC-SA 3.0 IGO |
| S2 | WHO, *Avoiding heart attacks and strokes* booklet — https://afro.who.int/sites/default/files/2017-06/Heart%20Attacks%20Stroke.pdf | Illustrated lay booklet: risk-factor diagrams, food/activity illustrations | © WHO 2005 (reproduction via WHO Press terms) |
| S3 | WHO, *5 moments for medication safety: Infographics* — https://www.who.int/publications/i/item/WHO-HIS-SDS-2019.6 (iris bitstream `8340af6d-…-534e1413375a`) | Single-page visual infographic; text is vector-drawn, testing page-image/VLM handling | CC BY-NC-SA 3.0 IGO |
| S4 | NHS (University Hospitals Birmingham), *Physical activity benefits infographic* — https://therapies.heartofengland.nhs.uk/wp-content/uploads/Physical_activity_infographic.pdf | Single-page infographic built from many small image tiles; very little extractable text — a deliberate hard case for text-only extraction | © NHS — coursework use |

> Note on S2: a 48-page illustrated public booklet. It is classed with the
> short/visual PDFs because its role is brochure/booklet-style lay material,
> distinct from the long statistical reports in `01_long_pdfs/`.

## 3. Plain-text notes — `03_text_notes/` (authored for this coursework)

Original paraphrased study notes written for this assignment (not copied
from any source), each stating its WHO/NHS source basis and a
"not medical advice" disclaimer:

| File | Words | Topic | Pairs with |
|------|-------|-------|-----------|
| `notes_cardiovascular_risk_prevention.txt` | 388 | CVD risk factors, warning signs, prevention | S2 + heart image I1 |
| `notes_type2_diabetes_overview.txt` | 362 | Type 2 diabetes, symptoms, prevention, statistics context | L1 + L2 diabetes charts |
| `notes_patient_safety_and_medication.txt` | 346 | Patient safety, five moments for medication safety, hand hygiene | S1 + S3 |

## 4. Standalone images — `04_images/` (Wikimedia Commons)

| # | File | Dimensions | Format | Content (visually checked) |
|---|------|-----------|--------|----------------------------|
| I1 | `anatomy_heart_diagram.jpg` | 1503 × 1183 | JPEG | Labelled heart diagram: aorta, pulmonary artery/veins, atria, ventricles, valves, oxygenated/deoxygenated legend, blood-flow arrows |
| I2 | `anatomy_lungs_chest_wall.jpg` | 770 × 630 | JPEG | Lungs and chest wall: lung, pleural sac, intercostal muscles, diaphragm, magnified inset (English labels) |
| I3 | `human_skeleton_front_numbered.png` | 800 × 850 | PNG | Front view of human skeleton with numbered bones |
| I4 | `cardiac_cycle_atrial_contraction_schematic.png` | 704 × 472 | PNG | Schematic of atrial contraction in the cardiac cycle |

Commons file pages (licence as listed on each page — check before any
public redistribution):
I1 https://commons.wikimedia.org/wiki/File:Diagram_of_the_Human_Heart.jpg ·
I2 https://commons.wikimedia.org/wiki/File:Anatomytool_Lungs_and_chest_wall_English.jpg ·
I3 https://commons.wikimedia.org/wiki/File:Human_skeleton_front_numbered.png ·
I4 https://commons.wikimedia.org/wiki/File:Atrial_Contraction_(schematic_heart_diagram).png

## 5. How to recreate this dataset

1. Create the four folders shown above.
2. Download L1–L3 and S1, S3 from the iris.who.int bitstream URLs in the
   tables (`curl -L -o <file> <url>`); download S2 and S4 from their direct
   publisher URLs.
3. Download I1–I4 from their upload.wikimedia.org URLs (the `/wiki/File:…`
   pages above link to the original file).
4. The three `.txt` notes are original coursework text — recreate by
   paraphrasing the WHO public guidance named in each file header.
5. Verify with: `python -I scripts/verify_dataset.py dataset`

Failed attempts during curation (kept out of the dataset): CDC
*Health, United States 2019* (`hus19-508.pdf`) and the NHS Fairfield
infographic both returned HTTP 403 to direct download and were replaced
by L3 and S2 respectively.

## 6. Suggested cross-modal test queries (for Part-A evaluation)

- "What are the five moments for medication safety?" → should retrieve **S3 image** or the patient-safety `.txt`.
- "Which labelled structures carry oxygenated blood away from the heart?" → **I1 image**.
- "What percentage/indicator does country X have for diabetes?" → **L2 tables/charts**.
- "What are the warning signs of a heart attack or stroke?" → S2 + cardiovascular `.txt`.
- "How do the lungs sit relative to the diaphragm and pleural sac?" → **I2 image**.
- Modality-filter check: the same query under *Text Only* vs *Images/Charts Only* must return disjoint evidence types.
