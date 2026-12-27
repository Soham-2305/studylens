# Changelog
Only V3.1 is in the public Git history (commit `7acbe79`, 2026-12-26). Later entries come from the delivered project ZIPs and **cannot be verified from Git**; no release dates are claimed for them.

## 6.5
- Fixed "A diagram needs between 1 and 40 connections": generated diagrams are cleaned (duplicate, self, dangling and incomplete connections removed) and trimmed to 40 instead of being rejected.
- One evidence-checked repair call when a reply has nodes but no usable connections; never more than two calls per diagram.
- Added mind map and comparison types, topic-specific failure messages, a loading state and duplicate-click protection.

## 6.4
- Live reply handling: more output room, one retry, diagnostics. Diagram "auto" type and clearer errors.
- Fixed: stuck misconceptions, duplicate concepts, upload panel, Listen pause. Added next actions and completion dates.
- PYQ repeat cards and code-noise removal. Removed My Preparation (stored data is kept).

## 6.3
- Added `test_e2e.py` and `E2E_REPORT.md`; Windows encoding fix in `test_env.py`. Application code unchanged.

## 6.2
- The Sarvam key loads from a local `.env` file (`python-dotenv`); terminal variables still override it.

## 6.1
- Manual task date and priority preserved; revision weighs difficulty, importance and daily time.
- Meaning-based question grouping (AI), practise any question, viva history, diagram shapes and ER attributes.

## 6.0
- Diagrams with reproduction scoring, real-world application mode, single past-question practice.
- Hosting safeguards: access code, daily AI limit, `render.yaml`.

## 5.5
- Voice input (Saaras) for recall, viva and topic questions; multilingual speech and Listen; "Ask about this topic".

## 5.4
- Shared concept record, Blind-Spot Radar, recall-driven revision queue and typed Viva Arena (`learn.py`, `learn.js`).
- New tables `evidence` and `viva`; `tasks` gains `topic` and `why`.

## 5.3
- New Listen player with content selection; long text is split instead of cut at 1,000 characters.
- Audio and translations are saved and reused. Added `check_translate.py`.

## 5.2 (not in Git)
- Syllabus drafts and editing, question-to-topic matching, preparation profile, plans and tasks (`prep.py`, `prep.js`).
- Release documentation and screenshots.

## 5.1 (not in Git)
- Shared upload progress panel; parser fixes for leading marks, instructions and subquestions.
- Size, page and time limits; wider duplicate detection; fuller question correction.

## 5.0 (not in Git)
- PYQ upload, extraction, correction, repeat detection and counts (`pyq.py`); 100 MB default limit.

## 4.0 (not in Git)
- Refresh and Back keep the current screen and recall draft; duplicate notes detection; dashboard and topic-title improvements.

## 3.1 (in Git)
- Evidence must appear in the student's answer; depth affects the score; verification IDs validated; chat moved to the V2 endpoint.

## Before 3.1 (not in Git)
- PDF notes, study cards, recall grading and SQLite history.
