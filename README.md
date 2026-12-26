![StudyLens](docs/banner.svg)

**Understand it. Remember it. Reproduce it.**

![Python](https://img.shields.io/badge/Python-3-3776AB) ![SQLite](https://img.shields.io/badge/SQLite-local-044A64) ![Track](https://img.shields.io/badge/Track-Read%20More%20Books-635BDF)

## The problem
Students can read a chapter and still be unable to write the answer in an exam. Notes, syllabus and old papers sit apart, and it is hard to know what to revise.

**StudyLens** keeps them in one local app: organise your material, practise writing answers from memory, see what you missed, and plan what to study next.

> **Verification status:** offline behaviour is covered by automated tests. **No live Sarvam request has been verified in this project's testing.** AI features are implemented in code and tested with fake replies.

## Key features
| Area | What it does | Needs Sarvam key |
|---|---|:---:|
| 📚 Notes | Text PDF upload, subjects, heading-based topics with pages | No |
| ✍️ Study and recall | Explanations, 2/5/10-mark answers, memory aids, graded recall | Yes |
| 📝 PYQ Intelligence | Question extraction, correction, repeats and counts | No (concept grouping: yes) |
| 🗂️ Syllabus | Draft from PDF or typing, question-to-topic matching | No (AI matching: optional) |
| 🗓️ Preparation | Profile, plan and editable tasks | No (AI reading of instructions: optional) |
| 📈 Progress | Attempt history and revision categories | No to view |

## Screenshots
Sample data, not a real student's.

| Syllabus and matching | Question-paper analysis |
|---|---|
| ![Syllabus view](docs/screenshots/syllabus.png) | ![PYQ view](docs/screenshots/pyq.png) |
| *Confirmed matches per topic* | *Repeats across papers* |

![Preparation plan](docs/screenshots/preparation.png)
*A plan generated offline by rules.*

<details><summary>Earlier V3.1 screens (older interface, fake AI model)</summary>

![Dashboard](docs/dashboard.png)
![Recall feedback](docs/feedback.png)
*The feedback shown is simulated, not Sarvam output.*
</details>

## Workflow
```mermaid
flowchart LR
  N[Notes PDF] --> T[Topics]
  P[Past papers] --> Q[Questions]
  S[Syllabus] --> M[Matching you confirm]
  Q --> M
  T --> M
  M --> PL[Preparation tasks]
  PL --> ST[Study] --> R[Recall from memory] --> E[Feedback] --> RV[Revision date] --> ST
```

## PYQ Intelligence
- Upload several text PDFs per subject; identical files are detected.
- Extracts question numbers, subquestions, marks, unit and page. Uncertain items are marked for review and can be corrected.
- **Exact repeat:** same wording. **Similar wording:** at least 60% shared key words, which is not the same as the same concept.
- Counts by marks, year, unit and question type. Past frequency does not predict the next exam.

## Syllabus and preparation
1. Upload or type the syllabus and correct the draft before saving.
2. Match questions to topics by shared words, then confirm, reject or assign them yourself. Only confirmed matches are counted.
3. Optionally add an exam date, daily hours and instructions such as "Unit 1 is completed. Focus on 10-mark questions."
4. Generate tasks, then edit, reorder, postpone or complete them. You can also study without a plan.

## Recall and the learning loop
`score = max(0, coverage - error deduction - depth deduction)`

<details><summary>Scoring details</summary>

- Coverage: points weighted 3, 2 or 1; covered earns full weight, partial half.
- Errors: 15 per major, 5 per minor.
- Depth (full / thin / very thin): 2 marks 0/0/5, 5 marks 0/5/10, 10 marks 0/8/15, only if at least one point is covered.
- Answer points need a quote found in your notes, plus a second model check. Your evidence must appear in your answer.

Model judgement can be wrong. The score is practice feedback, not an exam prediction.
</details>

## Sarvam AI integrations
| Product (model) | Used for | In code | Live verified |
|---|---|:---:|:---:|
| Sarvam 105B (`sarvam-105b`, `/v2/chat/completions`) | Study cards, evidence check, grading, concept grouping, matching, reading instructions | ✅ | ❌ |
| Sarvam Translate (`sarvam-translate:v1`) | Hindi or Marathi recall to English | ✅ | ❌ |
| Bulbul (`bulbul:v3`) | Read an explanation aloud in English | ✅ | ❌ |

Speech recognition (Saaras), Document AI and the Mayura model are not used.

## Architecture
```mermaid
flowchart TB
  UI[index.html + prep.js] -->|HTTP on localhost| APP[app.py]
  APP --> PYQ[pyq.py]
  APP --> PREP[prep.py]
  APP --> DB[(SQLite)]
  PYQ --> DB
  PREP --> DB
  APP -.->|only with your key| SV[Sarvam APIs]
```

## Technology
Python standard-library HTTP server, SQLite, pypdf, plain HTML, CSS and JavaScript. Tests use reportlab and Playwright.

## Install (Windows PowerShell)
```powershell
git clone https://github.com/Soham-2305/studylens.git
cd studylens
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:8000. If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.
On Mac or Linux, activate with `source .venv/bin/activate`.

## Environment variables
| Name | Default | Purpose |
|---|---|---|
| `SARVAM_API_KEY` | none | Enables AI features; read only on the server |
| `DB` | `studylens.db` | Database path |
| `MAX_UPLOAD_MB` | 100 | Upload size limit |
| `MAX_PAGES` | 1000 | Page limit |
| `MAX_EXTRACT_SECONDS` | 120 | Checked between pages |

The app does not load `.env` files; `.env.example` only lists names. In PowerShell:
```powershell
$env:SARVAM_API_KEY = [Net.NetworkCredential]::new('', (Read-Host 'Key' -AsSecureString)).Password
```
`python smoke.py` sends one small **paid** request to check the key.

## Tests
```powershell
pip install -r requirements-dev.txt
playwright install chromium
python test_offline.py
python test_pyq.py
python test_prep.py
```
No API calls are made. Without Chromium, browser checks are reported as skipped.

## Limitations
- **A name is not a login. Run it locally only.**
- No OCR for scanned PDFs, and no voice input.
- Parsing and matching are rule-based; check the results. Editing a question's text removes its matches.
- Preferred language and goals are stored but do not yet affect plans. Subtopics and weightage are not extracted.
- A single very complex PDF page can exceed the extraction time limit.
- Uploaded PDF files are not kept, only their extracted text.
- The page loads fonts from Google Fonts.

## Roadmap
Not built yet: Blind-Spot Radar and revision planner, Viva Arena, voice learning, diagram practice, real-world application mode. Also: verify Sarvam live, add real login.

## Team and links
**Pixel** (solo) · Track: **Read More Books** · [Repository](https://github.com/Soham-2305/studylens) · Contact: [@Soham-2305](https://github.com/Soham-2305) or [open an issue](https://github.com/Soham-2305/studylens/issues)

See the [changelog](CHANGELOG.md) and [release checklist](docs/RELEASE_CHECKLIST.md).
