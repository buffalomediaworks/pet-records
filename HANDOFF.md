# HANDOFF — Tracking Records of Animals (Izzy medical record)

Updated 2026-09-14 (Cowork session). Supersedes the 2026-09-10 handoff, which
described a hand-edited single HTML file; that approach was retired this session.
Memory file: `/projects/01a08e1f-6e6e-7546-a450-229254e6ecd0/overview.md`

## What changed this session

1. **Architecture.** The record is now generated: YAML data under `pets/izzy/`
   → `build.py` (Jinja2 template) → `docs/izzy/index.html`. The old
   `izzy-medical-record.html` and `build_izzy.py` are obsolete; the new page
   reproduces their content and design (same colors, type, range bars, film
   grid, lightbox) and adds the sections below. **Edit YAML, never the HTML.**
   README.txt is the operating manual.
2. **Records ingested.** 16 previously un-ingested documents from
   `Izzy- All Records` were read and folded in — most importantly the full
   Nickel City patient chart (Jan 2018 – Nov 2024, 84 pp) and the 2025–26
   visit statements. The page now has: a 27-event timeline from whelping;
   a clinical-history section (33 visits/episodes); every IDEXX panel on file
   (10 draws, 2018–2026) with a trends table for 13 analytes; two additional
   imaging reports (Nov 2021 neck/back, Oct 2018 OFA); vaccine log and
   46 weigh-ins with a chart; seven watch items (added: SDMA grey-zone
   history, Jan 2026 mass biopsy with no pathology on file, recurrent UTIs).
3. **Deduplication.** Hash comparison of `Izzy- All Records` + the old handoff
   bundle: 4 of the bundle's 5 `source-records` were byte-identical to files
   in All Records; within All Records the three 174 KB Healthy Paws/Nickel
   City PDFs are one file, `Izzy Research.xlsx` is duplicated, and four
   Nov 2024 – Apr 2025 invoices exist under two names each plus .docx/.xlsx
   conversions. One canonical copy of each unique document now lives in
   `source-records/izzy/` with dated names (see `pets/izzy/sources.yaml`).
   `scripts/find_duplicates.py` is the tool for the next batch. Nothing was
   deleted from `Izzy- All Records`.
4. **Hosting decision:** GitHub Pages via the included Actions workflow
   (Brian's choice). Not yet pushed — see "Next steps".

## Decisions & conventions (carried forward + new)

- Privacy filter (unchanged, now written into README): no owner contact
  details, account/invoice numbers, charges, payment/insurance details, staff
  billing remarks, microchip/rabies tag numbers, other animals or people.
  Surname, clinic, patient ID and pedigree links are approved for public.
- Medical content as the sources state it, attributed; disclaimer stays.
- Lab H/L flags are always the lab's own from that report, stored with the
  value ("16 H"), never computed. Range bars use the current IDEXX interval.
- Lab draw dates are the lab report dates (Jan 6 '26, Apr 25 '25) even when
  the blood was drawn at the visit the day before; noted in labs.yaml.
- Weight chart shows adult weigh-ins only (from age one); table has all.
- `source-records/` and `docs/` are git-ignored: originals contain PII, output
  is built by Actions.
- Every script ships with a how-to (README.txt covers build.py and
  find_duplicates.py).

## Known gaps in the record (call out to Brian; not fabricated on the page)

- Jan 15 2026 mass removal: **histopathology result not on file** — ask
  Nickel City. Also which site the mass was (eye ointment suggests eyelid).
- York Animal Hospital Sep 10 2025: in-house CBC/chem/cPL/UA and one
  radiograph — results not on file.
- Nov 5 2024 pre-op chem/CBC results (after the chart print date) — not on
  file. Feb 10 2025 annual visit record — only known from reminder lists.
- Nov 2021 emergency-clinic (OPVMC) summary and Dec 2018 esophageal FB
  records — referenced in the chart, documents not on file.
- Fecal was overdue at the Jun 23 2026 visit (last Sep 15 2025).
- Chart entries after Nov 5 2024 come from invoices only (procedure names,
  weights, reminders) — no exam notes for 2025–26 visits. A fresh chart
  export from Nickel City (Nov 2024 → today) would fill that.

- Added 2026-12-03 (batch 5, Nov 25 2026 urinalysis + statement): the report's
  comparison column shows a **Jul 2 2025 urinalysis** and the weight log shows a
  **Sep 14 2026 weigh-in (95.4 lbs)** — neither visit record is on file. No urine
  culture or recheck UA on file for the Nov 2026 episode. Owner reported carprofen
  was also being given; it is not on the Nov 25 statement, so it is not on the page.

## Next steps

1. Push `pet-records/` to a public GitHub repo; Settings → Pages → Source:
   GitHub Actions. First push deploys.
2. Request the Jan 2026 pathology report and a current chart export.
3. Optional: retire `handoff/` (old bundle) and the duplicate copies in
   `Izzy- All Records` once satisfied everything is in `source-records/izzy/`.

## Bundle layout (Izzy_Claude folder)

```
pet-records/          ← THE PROJECT (this file, README.txt, build.py, pets/, ...)
  source-records/izzy ← canonical originals, dated names (not for git)
  docs/               ← built pages, for local viewing / manual hosting
handoff/              ← 2026-09-10 bundle, now historical
Izzy- All Records/    ← Brian's original folder, untouched
```
