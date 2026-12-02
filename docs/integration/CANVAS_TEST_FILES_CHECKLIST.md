# Canvas Test Files — Checklist

| Field | Value |
|---|---|
| Document | `docs/integration/CANVAS_TEST_FILES_CHECKLIST.md` |
| Version | 1.0 |
| Date | 2026-12-01 |
| Purpose | Test-only Canvas export files that confirm the file layouts before the Canvas importers are built (D-087 as amended by D-112; `INTEGRATION_FEASIBILITY.md` §8) |
| For | The owner, and DSU IT if a sandbox course is used |

## Privacy Rule (Read First)

- Use **only made-up students** created for this test, and the Canvas **Test Student**.
- **No real student may appear in any file**, in any section, even one not used for the test. If one does, do not send that file; delete it.
- The instructor's own name may appear. A made-up instructor is also fine.

## 1. Set Up the Test Course

A DSU IT sandbox course is best. The Test Student alone is not enough: it is a single row, and the importer excludes it.

### Sections and Students

- [ ] **Section 01** with **6** made-up students.
- [ ] **Section 02** with **4** made-up students. This tests splitting a file by section and the under-5 rule.
- [ ] **One made-up student who withdraws** (made inactive or concluded) after some grading.
- [ ] The **Test Student** submits to a few items.

### Points-Graded Assignments (Gradebook)

- [ ] Scores include a **real 0**, a **blank** (missing), an **"EX"** (excused) and one **above the maximum** (for example, 11 out of 10).
- [ ] One **late submission** with a late penalty applied.

### Rubric-Graded Assignment

- [ ] **Enhanced Rubrics** is turned on.
- [ ] A **scored** rubric whose **lowest level is above 0** (for example, levels 1 – 4).
- [ ] **One student left unassessed.**
- [ ] One rubric assignment is a **group assignment**.

### Classic Quiz

- [ ] Three questions: **multiple choice**, **numeric** and **essay**.
- [ ] **Multiple attempts** allowed, scoring policy **"keep highest"**.
- [ ] One student has **two attempts scoring (5, 0) and (0, 5)** on two questions: the tie case.

### New Quiz

- [ ] **Multiple attempts**, scoring policy **"keep latest"**.
- [ ] One student **skips a question** within a submitted attempt ("No Answer").
- [ ] An **essay item left ungraded on more than half of the submissions**.

### Optional

- [ ] A third quiz with scoring policy **"average of all attempts"**.

## 2. Export These Files

| ✓ | # | File | Where in Canvas |
|---|---|---|---|
| [ ] | 1 | Gradebook CSV, whole course | Grades → Export → CSV |
| [ ] | 2 | Gradebook CSV again, filtered to Section 01, if Canvas allows it | Grades, with a section filter → Export |
| [ ] | 3 | Classic Quiz: Student Analysis CSV **and** Item Analysis CSV | Quiz → Quiz Statistics → Student Analysis / Item Analysis |
| [ ] | 4 | Classic Quiz QTI export (.zip) | Settings → Export Course Content → Quiz |
| [ ] | 5 | New Quiz: Student Analysis CSV **and** Quiz and Item Analysis CSV | New Quiz → Reports |
| [ ] | 6 | New Quiz QTI export (.zip) | New Quiz → Export, or a course export |
| [ ] | 7 | Bulk Download Rubrics CSV, **"all students"** and **"completed only"** | Rubric assignment → download rubric results |

## 3. How to Deliver Them

- [ ] **Exactly as downloaded.** Do not open and re-save them in Excel or Numbers: that changes encoding, dates and leading zeros (section "01" becomes "1"), which is what is being checked.
- [ ] **Original file names kept**; .zip files left unopened.
- [ ] **A `README.txt`** in the same folder, stating:
  - [ ] each made-up student's **intended scores** (a simple table is fine);
  - [ ] each quiz's **scoring policy**;
  - [ ] **who withdrew**, and when;
  - [ ] whether **Enhanced Rubrics** was on;
  - [ ] anything that did not go as planned.

## 4. Where to Put Them

- [ ] In a folder **outside the project repository**, for example `/Users/mrasamny/Documents/@Projects/ArgosCanvasSamples/`, so they can never be committed by accident.
- [ ] Tell the development agent the folder's path.

## 5. What Happens Next

1. The development agent checks the files with a **throwaway reader kept outside the application** (D-087), against the seven items in `INTEGRATION_FEASIBILITY.md` §8.
2. A short **confirmation report** states, for each format and file pair, whether it is confirmed and what differs from the documentation.
3. **Confirmed formats** are built in implementation increment I-11. **Unconfirmed formats** wait for a later release; the standardized template and manual entry remain available either way.
4. The application's automated tests use **synthetic files built to the confirmed layouts**, never these files.
