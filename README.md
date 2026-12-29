![StudyLens](docs/banner.svg)

# StudyLens

**Understand it. Remember it. Reproduce it.**

An AI-powered learning and exam-preparation platform for college and engineering students.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Open%20StudyLens-635BDF?style=for-the-badge)](https://soham-2305.github.io/studylens/)

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-no%20framework-F7DF1E?logo=javascript&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-storage-044A64?logo=sqlite&logoColor=white)
![Sarvam AI](https://img.shields.io/badge/Sarvam%20AI-6%20models-171B33)
![Track](https://img.shields.io/badge/Track-Read%20More%20Books-635BDF)

[**Live demo**](https://soham-2305.github.io/studylens/) · [**Repository**](https://github.com/Soham-2305/studylens) · [Features](#-features) · [Languages](#-languages) · [Sarvam AI](#-powered-by-sarvam-ai) · [Setup](#-installation-windows-powershell) · [Testing](#-testing-and-validation)

---

## The problem

You can read a chapter and still be unable to write the answer in an exam. Notes, syllabus and old question papers sit in different places, and it is hard to know what to revise next.

**StudyLens** brings them together around one habit: **write it from memory, see exactly what you missed, and come back to it at the right time.**

```mermaid
flowchart LR
  N[Notes PDF] --> T[Topics] --> S[Study] --> R[Recall from memory] --> F[Feedback] --> V[Revision date]
  V --> S
```

## ✨ Features

### 📚 Organise your material
| Feature | How it helps you learn |
|---|---|
| PDF upload and text extraction | Turn text-based notes into a study library grouped by subject. Scanned PDFs are not supported. |
| Heading-based topics | Study one manageable topic at a time, with page numbers so you can check the source. |
| Syllabus management | Draft a syllabus from a PDF or type it, correct it, and mark topics completed or difficult. |
| Question-to-topic matching | See which syllabus topics past questions belong to. Matches by shared words (or optionally with AI) are suggestions until you confirm them. |

### ✍️ Understand and remember
| Feature | How it helps you learn |
|---|---|
| Explanations and definitions | A simple and a detailed explanation before you attempt recall. |
| 2, 5 and 10-mark answers | Practise the length the exam asks for. Each answer point carries a quote from your notes and its page; unsupported points are excluded from grading. |
| Memory aids | An acronym, a story or a Hinglish sentence, as you prefer. |
| Practice questions and prerequisites | Test yourself further and fill a gap before it blocks you. |
| Ask about this topic | Ask a question by typing or speaking. StudyLens says when a quote from your notes does not confirm the answer. |

### 🧠 Recall and feedback
| Feature | How it helps you learn |
|---|---|
| Active recall | Write the answer with your notes hidden. |
| Evidence-based grading | See what was covered, partial or missing, and which statements were wrong. Credit must be backed by words from your own answer. |
| Improved model answer | Compare against the checked answer points, with keywords you could add and what to revise next. |
| Prism second opinion | Ask a second model to review the same answer and flag disagreements for you to check. |
| Revision scheduling | The next date is set from your score and errors: 1, 3, 7 or 14 days. |

### 📈 Progress and planning
| Feature | How it helps you learn |
|---|---|
| Blind-Spot Radar | Each concept is mastered, understood once, partial, missing, misunderstood, due for revision or untested. |
| Revision tasks | One open task per weak or practised topic, with the reason shown. Mark it done or postpone it. |
| Progress history | See how your scores on each topic change over time. |

### 📝 PYQ Intelligence
| Feature | How it helps you learn |
|---|---|
| Question extraction | Pull question numbers, subquestions, marks, unit and page from text PDFs, and correct uncertain ones. |
| Repeats and similar questions | Find exact repeats and similar wording across papers. With AI grouping, also questions with the same meaning. |
| Analysis | Counts by marks, year, unit and question type. Past frequency does not predict the next exam. |
| Practise a past question | Answer it in viva mode against a matching topic. |

### 🗺️ Diagrams, application and voice
| Feature | How it helps you learn |
|---|---|
| AI diagrams | Generate flowcharts, concept maps, ER, data-flow and other diagrams. Only connections with a matching quote are kept. |
| Redraw from memory | Rebuild the diagram and get it compared without using AI. You can also write your own diagram. |
| Viva and application practice | Basic, conceptual, difficult, past-question, revision and real-world modes, with follow-ups, hints and a report. |
| Voice input | Speak answers and questions in the chosen language, then edit the transcript before submitting. |
| Listen | Hear explanations, answers, questions and feedback, translated when needed, with playback controls. |

## 🌐 Languages

Choose a **study language** under the upload area or on a study card. The choice is remembered in your browser.

**Ten Indian languages:** Hindi, Marathi, Bengali, Gujarati, Tamil, Telugu, Kannada, Malayalam, Punjabi and Odia. **English-Hinglish** is an additional mixed-language mode, and English remains the default.

| Applies to the study language | How |
|---|---|
| Explanations, definitions, concept names, 2/5/10-mark points, prerequisite, practice questions, memory aid | Translated from the English study card |
| Recall feedback, corrections, model answer and viva | Translated; you can write or speak your answer in the same language |
| Ask about this topic, Listen | Question, answer and audio in that language |

- **English stays the source of truth.** Cards are generated and answers graded in English, so scores work the same in every language. Source quotes and page numbers are shown as they are in your PDF.
- **Technical notation is protected.** Code, equations, complexity such as `O(n log n)`, identifiers and acronyms are kept out of translation. Concept names show the English term in brackets.
- **Translation uses credits.** It happens when you press Study, choose another language, or get feedback, and is saved, so seeing the same text again is free. The first view of a card takes longer. A card is translated piece by piece (roughly 20 to 30 requests), which counts towards `DAILY_AI_CALLS` on a privately hosted server.
- **If translation fails,** the English text is shown with the reason. Your score is still saved.
- **Still in English:** buttons and labels, extracted source text, diagrams, PYQ Intelligence, syllabus, radar and revision tasks. A Hinglish-phrase memory aid is left as written.

**Differences between languages:** English-Hinglish uses `mayura:v1` (code-mixed, Latin script), and speech in this mode is handled as Hindi. All other languages use `sarvam-translate:v1`.

> **Verification status:** all ten languages and English-Hinglish pass offline tests with a fake Sarvam, which check that the right requests are made and the results displayed. They do not show translation quality. Live runs have so far covered only the earlier Hindi and Marathi workflows. To check every language with your own key, run `python check_languages.py` (11 small paid requests).

## 🇮🇳 Powered by Sarvam AI

| Product (model) | Endpoint | What StudyLens uses it for | Implemented | Live-tested |
|---|---|---|:---:|:---:|
| **Sarvam 105B** (`sarvam-105b`) | `/v2/chat/completions` | Study cards and explanations, evidence check, recall grading, Ask, viva, diagrams, concept grouping, syllabus matching | ✅ | ✅ |
| **Sarvam Translate** (`sarvam-translate:v1`) | `/translate` | Study content, feedback and audio text into ten Indian languages; answers and questions into English | ✅ | Hindi, Marathi only |
| **Mayura** (`mayura:v1`) | `/translate` | English-Hinglish mixed-language output | ✅ | Not yet |
| **Saaras** (`saaras:v4`) | `/speech-to-text` | Transcribing recordings of up to 29 seconds, in the chosen language | ✅ | ✅ (not the new languages) |
| **Bulbul** (`bulbul:v3`) | `/text-to-speech` | Spoken explanations, answers, questions and feedback | ✅ | ✅ (not the new languages) |
| **Sarvam Prism** (`sarvam-prism`) | `/v2/systemone` | Optional second opinion on recall grading | ✅ | ✅ |

*Live-tested* means the maintainer ran it against the real API in the latest local build. It is not a measure of accuracy, and not every workflow that uses a model was tested live. Automated tests use fake replies.

### How they work together

```mermaid
flowchart TB
  N[Your notes] --> C["Study card<br/>Sarvam 105B"]
  C --> L["Listen<br/>Translate + Bulbul"]
  C --> A{Answer from memory}
  A -->|typed| T["Translate to English<br/>if another language"]
  A -->|spoken| ST["Transcribe<br/>Saaras"] --> T
  T --> G["Grade<br/>Sarvam 105B"]
  G --> H["History and revision date"]
  G --> FB[Feedback]
  FB -.->|optional, on request| P["Second opinion<br/>Prism"]
  FB --> L2["Hear feedback<br/>Translate + Bulbul"]
```

**About grading.** 105B's assessment sets the score. An invalid reply is retried within a limit of two model calls, and nothing is saved if it is still invalid.

**About Prism.** It is an additional opinion, not a replacement. It never changes the score, attempt history or revision date, and its result is not saved. Its confidence shows how sure the model is, not proof that it is right.

<details><summary>How the recall score is calculated</summary>

`score = max(0, coverage − error deduction − depth deduction)`

- **Coverage:** points are weighted 3, 2 or 1. Covered earns full weight and partial earns half.
- **Errors:** 15 per major, 5 per minor.
- **Depth (full / thin / very thin):** 2 marks: 0/0/5. 5 marks: 0/5/10. 10 marks: 0/8/15. Applies only if at least one point is covered.

Model judgement can be wrong. The score is practice feedback, not an exam prediction.
</details>

## 🚀 Try StudyLens

| | |
|---|---|
| **Public frontend** | https://soham-2305.github.io/studylens/ |

- **Free to explore:** each visitor gets a private copy of clearly labelled, hand-written sample data. It is not AI output, and exploring it uses nobody's API credits.
- **AI actions use your key:** choose **Add Sarvam key** to generate or grade with your own credits. The developer's key is never used for visitors.
- **Limits:** up to 8 note PDFs and 10 question papers per visitor, 10 MB and 150 pages per PDF, plus request rate limits.
- **Do not upload private material.** The demo is a shared server and its data may be erased at any restart.

> **Demo version:** the public demo may be behind the latest local release. At the time of writing, the Prism second opinion and the newer grading retry were not yet in the deployed demo. Run StudyLens locally to use them.

## 🏗️ Architecture

```mermaid
flowchart TB
  B["Browser<br/>index.html and JavaScript modules"] -->|HTTP or HTTPS| A["Python backend<br/>app.py"]
  A --> PDF["PDF processing<br/>pypdf"]
  A --> M["Feature modules<br/>learn · pyq · prep · diagram · prism"]
  A --> DB[(SQLite)]
  M --> DB
  A -.->|only with an API key| SV["Sarvam APIs<br/>105B · Translate · Mayura · Saaras · Bulbul · Prism"]
```

| | Local mode (default) | Public demo mode |
|---|---|---|
| Frontend | Served by your own Python server | Static page on GitHub Pages |
| Backend | Listens on `127.0.0.1` | Hosted server, accepts the configured frontend origin only |
| API key | Yours, read by the server from `.env` | Each visitor's own, sent per request and never stored |
| Data | SQLite file on your computer | SQLite on the demo server, separated per browser |
| Identity | A typed name, which is not a login | A random token kept in the visitor's browser |

In both modes, the text needed for an AI action is sent to Sarvam. Nothing is sent without a key.

## 🧰 Technology stack

| Layer | Used |
|---|---|
| Backend | Python standard-library HTTP server (`ThreadingHTTPServer`) |
| Frontend | HTML, CSS and plain JavaScript |
| Storage | SQLite |
| PDF processing | `pypdf` |
| Configuration | `python-dotenv` |
| AI | Sarvam 105B, Translate, Mayura, Saaras, Bulbul, Prism |
| Testing | Python test scripts with fake Sarvam replies, `reportlab` for sample PDFs, Playwright for browser checks |

### Project structure

```
studylens/
├── app.py              # Server, routes, PDF topics, study cards, grading, voice
├── learn.py            # Radar, revision tasks, viva
├── pyq.py              # Question-paper extraction and analysis
├── prep.py             # Syllabus, question matching, tasks
├── diagram.py          # Diagram generation and redraw scoring
├── prism.py            # Prism second opinion
├── languages.py        # Study languages and protection of formulas and code
├── demo.py             # Public demo identity, limits and sample data
├── index.html          # Main interface
├── learn.js, prep.js, diagram.js, voice.js, audio.js
├── config.js           # Which backend the frontend calls
├── reprocess.py        # Safely re-extract topics in an existing database
├── smoke.py            # Paid one-call key check
├── check_translate.py  # Paid one-call translation check
├── check_languages.py  # Paid translation check for every study language
├── test_*.py           # Automated tests
└── docs/               # Images, demo video, release checklist
```

## 💻 Installation (Windows PowerShell)

You need Git and Python 3.9 or newer.

**1. Clone the repository**
```powershell
git clone https://github.com/Soham-2305/studylens.git
cd studylens
```

**2. Create and activate a virtual environment**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```
If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

**3. Install requirements**
```powershell
pip install -r requirements.txt
```

**4. Configure your key** (optional; only AI features need it)
```powershell
Copy-Item .env.example .env
notepad .env
```
Put your own key after `SARVAM_API_KEY=` and save. In local mode the key is read and used by the server only; the browser never receives it.

**5. Start the app**
```powershell
python app.py
```

**6. Open** http://127.0.0.1:8000

On macOS or Linux, activate with `source .venv/bin/activate` and copy the file with `cp .env.example .env`.

<details><summary>Environment variables</summary>

| Name | Default | Purpose |
|---|---|---|
| `SARVAM_API_KEY` | none | Enables AI features in local mode. A value set in the terminal takes priority over `.env`. |
| `PORT` | 8000 | Server port |
| `DB` | `studylens.db` | Database path |
| `MAX_UPLOAD_MB` | 100 | Upload size limit |
| `MAX_PAGES` | 1000 | Page limit per PDF |
| `MAX_EXTRACT_SECONDS` | 120 | Text extraction time limit |
| `DAILY_AI_CALLS` | 0 locally, 150 when hosted privately | Daily cap on calls made with the server's key (0 = no cap) |
| `PUBLIC_HOST` | `RENDER_EXTERNAL_HOSTNAME` if set | Public hostname when hosted |
| `ACCESS_CODE` | none | Shared password (8+ characters), required to host in private mode |
| `PUBLIC_DEMO_MODE` | off | Public demo: visitor keys, sample data, stricter limits |
| `FRONTEND_ORIGIN` | `https://soham-2305.github.io` | The one other website allowed to call a demo server |

</details>

## 🔒 Security and privacy

**Keys**
- Never commit an API key or put one in frontend code.
- `.gitignore` excludes `.env`, databases, `uploads/`, `data/` and PDFs. Check `git status` before every commit.

**Public demo**
- A visitor's key stays in the memory of the current browser tab; reloading clears it. It is sent with each request and held only while that request runs. It is not written to the database or logs.
- Each browser gets a random token, and its data is stored under a hash of that token. Another visitor's token cannot open it, and the typed name is ignored.
- Clearing browser storage loses access to your demo data.
- The developer's key is ignored in demo mode.
- You are still sending your key to a server run by someone else. Use a key you can revoke.

**Local and private use**
- The server listens only on your computer unless a public host is configured.
- The typed name separates study data but is **not a login**. When hosting privately, anyone with the access code can open any name.

**Your study material**
- Uploaded PDFs are not kept; their extracted text is stored in the database.
- Voice recordings are sent to Sarvam and not stored. Transcripts, translations and generated audio are cached in the database.

## 🧪 Testing and validation

```powershell
pip install -r requirements.txt -r requirements-dev.txt
playwright install chromium

$tests = "languages","offline","grading","prism","demo","e2e","learn","pyq","prep","listen","voice","diagram","diagram_generate","v61","env","reprocess"
foreach ($t in $tests) { python "test_$t.py"; if ($LASTEXITCODE) { "FAILED: test_$t.py" } }

python test_e2e.py --strict   # also fails on known product gaps
```

| Test | Covers |
|---|---|
| `test_languages.py` | Every study language, persistence and switching, formulas, failures |
| `test_offline.py` | Core upload, cards, grading and HTTP behaviour |
| `test_grading.py` | Grading validation, two-call retry, safe log labels |
| `test_prism.py` | Prism parsing, errors, read-only behaviour, key isolation |
| `test_demo.py` | Demo-mode identity, visitor keys, limits, sample data |
| `test_e2e.py` | One student journey from upload to revision |
| Others | Radar and viva, PYQ, syllabus, listening, voice, diagrams, `.env` loading, reprocessing |

- **These tests use fake Sarvam replies and no real key**, so they consume no API credits. They say nothing about live model quality.
- **`smoke.py`, `check_translate.py` and `check_languages.py` are not tests of that kind.** They make real, paid requests with your key.
- **Cross-origin check:** `test_crossorigin.py` still expects an earlier demo backend hostname, so it currently fails until its hostname is updated to match `config.js`.
- **Live status:** 105B, Translate, Bulbul and Prism have succeeded in the maintainer's local runs. Saaras has no confirmed live result.

## 🖼️ Screenshots and demo

▶️ [Watch the short demo video](docs/recordings/sarvamai2.mp4)

<details><summary>Screens from earlier versions (older interface, sample data)</summary>

| Syllabus and matching | Question-paper analysis |
|---|---|
| ![Syllabus view](docs/screenshots/syllabus.png) | ![PYQ view](docs/screenshots/pyq.png) |

| Dashboard (V3.1) | Recall feedback (V3.1, simulated AI output) |
|---|---|
| ![Dashboard](docs/dashboard.png) | ![Recall feedback](docs/feedback.png) |

</details>

## 👤 Team and links

**Pixel** (solo) · Sarvam AI Year-End Hackathon 2026 · Track: **Read More Books**

[Live demo](https://soham-2305.github.io/studylens/) · [Repository](https://github.com/Soham-2305/studylens) · [@Soham-2305](https://github.com/Soham-2305) · [Open an issue](https://github.com/Soham-2305/studylens/issues)

More: [Changelog](CHANGELOG.md) · [End-to-end report (V6.3)](E2E_REPORT.md) · [Release checklist](docs/RELEASE_CHECKLIST.md)
