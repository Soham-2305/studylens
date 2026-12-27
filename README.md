![StudyLens](docs/banner.svg)

**Understand it. Remember it. Reproduce it.**

![Python](https://img.shields.io/badge/Python-3-3776AB) ![SQLite](https://img.shields.io/badge/SQLite-local-044A64) ![Track](https://img.shields.io/badge/Track-Read%20More%20Books-635BDF)

## The problem
Students can read a chapter and still be unable to write the answer in an exam. Notes, syllabus and old papers sit apart, and it is hard to know what to revise.

**StudyLens** keeps them in one local app: organise your material, practise writing answers from memory, see what you missed, and plan what to study next.

> **Verification status:** Sarvam 105B and text-to-speech have returned HTTP 200 in the maintainer's own runs. Translation is not yet verified live. Automated tests use fake replies.

▶️ [Watch the 15-second demo](docs/recordings/sarvamai2.mp4)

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

## Listen
Choose an explanation, the full exam answer, one point or the memory aid, see the text, then play, pause, stop, replay or seek. Generated audio is saved in the local database and reused.

## Radar, revision and viva
- **Blind-spot radar:** each concept is mastered, understood once, partial, missing, misunderstood, due for revision or untested, from your own recall and viva answers.
- **Revision queue:** one open task per topic, rebuilt after each answer, with the reason shown.
- **Viva arena:** typed viva with five modes, one follow-up per concept, hints and a report. Needs a study card and a key; not yet verified live.

## Diagrams, application and question practice
- Generate a diagram from notes (only connections with a matching quote are kept) or write `A -> B : label` yourself. Redraw it from memory; scoring needs no AI.
- Real-world application: a generated scenario solved in steps, with progressive hints (in Viva & apply).
- Practise a single past question from PYQ papers when it matches a notes topic.

## Hosting a demo
Set `SARVAM_API_KEY` and `ACCESS_CODE` as secrets. `RENDER_EXTERNAL_HOSTNAME` (or `PUBLIC_HOST`) switches on the password
prompt and a `DAILY_AI_CALLS` limit (default 150). Everyone with the code can open any name, so do not upload private
material. Free hosting erases the database on restart.

Diagram notation: `(process)`, `[data store]`, `<decision>`, and `Entity . attribute, attribute` for ER. Question grouping can also mark questions with the same meaning (AI). Edited task dates and priorities are kept when evidence changes.

## Voice
Record recall answers, viva answers or questions in English, Hindi or Marathi (Saaras, 29 seconds per recording; record again to add more). Edit the transcript before submitting. Hear questions, answers, feedback and explanations (Bulbul), translated when needed. Recordings are sent to Sarvam for transcription and are not stored by StudyLens; transcripts and generated audio are cached locally. Voice features are tested offline only, apart from the maintainer's earlier English speech output run.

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
| Sarvam 105B (`sarvam-105b`, `/v2/chat/completions`) | Study cards, evidence check, grading, concept grouping, matching, reading instructions | ✅ | ✅ study answers (maintainer run) |
| Sarvam Translate (`sarvam-translate:v1`) | Hindi or Marathi recall to English | ✅ | ❌ |
| Bulbul (`bulbul:v3`) | Listen: explanations and answers in English | ✅ | ✅ before the new player (maintainer run) |

Speech recognition uses Saaras (`saaras:v4`, not yet verified live). Document AI and the Mayura model are not used.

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

Copy `.env.example` to `.env`, paste your key after `SARVAM_API_KEY=`, save, and restart the app.
```powershell
Copy-Item .env.example .env
notepad .env
```
`.env` is ignored by Git. A `SARVAM_API_KEY` already set in the terminal takes priority over the file.
`python smoke.py` sends one small **paid** request to check the key.

## Tests
```powershell
pip install -r requirements-dev.txt
playwright install chromium
python test_offline.py
python test_pyq.py
python test_prep.py
python test_listen.py
python test_learn.py
python test_voice.py
python test_diagram.py
python test_v61.py
python test_env.py
```
No API calls are made. Without Chromium, browser checks are reported as skipped.

## Team and links
**Pixel** (solo) · Track: **Read More Books** · [Repository](https://github.com/Soham-2305/studylens) · Contact: [@Soham-2305](https://github.com/Soham-2305) or [open an issue](https://github.com/Soham-2305/studylens/issues)

See the [changelog](CHANGELOG.md) and [release checklist](docs/RELEASE_CHECKLIST.md).
