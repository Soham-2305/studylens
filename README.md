# StudyLens

**Understand it. Remember it. Reproduce it.**

StudyLens is an AI-powered learning and exam preparation companion for engineering and college students. It transforms lengthy study PDFs into structured explanations, exam-ready answers and personalised learning experiences, helping students understand concepts, retain important information and confidently reproduce what they learn.

Built with Python and Sarvam AI.

## Features

- **PDF Learning:** Upload study materials, organise them by subject and explore extracted content.
- **Smart Topic Organisation:** Automatically identify topics and subsections from uploaded documents, with page references.
- **AI-Powered Explanations:** Understand difficult concepts through simple and detailed explanations.
- **Exam-Ready Answers:** Generate structured answers tailored for 2, 5 and 10-mark questions.
- **Memory Techniques:** Learn using acronyms, stories and Hinglish explanations.
- **Active Recall:** Test your understanding by writing answers without referring to your notes.
- **Intelligent Evaluation:** Receive feedback on correctly understood concepts, missing information, partial understanding and conceptual mistakes.
- **Source References:** Connect learning points to relevant sections and pages of your uploaded PDFs.
- **Personalised Revision:** Identify weak topics, review previous attempts and prioritise what to study next.
- **Learning History:** Track attempts and revision progress with locally stored data.

## Powered by Sarvam AI

StudyLens integrates Sarvam AI services to power its learning experience.

| Sarvam service | Application |
|---|---|
| Sarvam 105B | Explanations, exam answers, source verification and recall evaluation |
| Sarvam Translate | Multilingual answer evaluation for Hindi and Marathi |
| Sarvam Bulbul v3 | Audio explanations and text-to-speech |

## How StudyLens Works

1. **Upload:** Add your PDF notes or study material.
2. **Organise:** StudyLens extracts content and organises it into topics.
3. **Understand:** Explore explanations, definitions and structured exam answers.
4. **Remember:** Use memory techniques to retain important concepts.
5. **Recall:** Close your notes and write an answer from memory.
6. **Evaluate:** Receive AI-powered feedback on your understanding.
7. **Revise:** Focus on weak topics and strengthen your knowledge through repeated practice.

## Technology Stack

- Python
- HTML, CSS and JavaScript
- SQLite
- Sarvam AI APIs
- PyPDF

## Getting Started

### Requirements

- Python 3
- Sarvam AI API key for AI-powered features

### Installation

```bash
git clone https://github.com/Soham-2305/studylens.git
cd studylens

python -m venv .venv
```

Activate the virtual environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Configure Sarvam AI

Create or obtain your API key through the Sarvam AI platform.

Set the environment variable without placing the key inside the source code.

**Windows PowerShell**
```powershell
$env:SARVAM_API_KEY = [Net.NetworkCredential]::new('', (Read-Host 'Sarvam API Key' -AsSecureString)).Password
```

**macOS / Linux**
```bash
read -rs SARVAM_API_KEY && export SARVAM_API_KEY
```

### Run StudyLens

```bash
python app.py
```

Open your browser at:

http://127.0.0.1:8000

### Run Tests

Install development dependencies:

```bash
pip install -r requirements-dev.txt
```

Run the offline test suite:

```bash
python test_offline.py
```

## Answer Evaluation

StudyLens evaluates answers using weighted concept coverage, error deductions and answer-depth assessment.

The scoring formula is:

`Score = max(0, Coverage - Error Deductions - Depth Deductions)`

Evaluation considers:
- Correctly explained concepts.
- Partially understood concepts.
- Missing important information.
- Major and minor conceptual errors.
- Answer depth based on the selected mark length.

## Project Architecture

```text
StudyLens/
├── app.py
├── index.html
├── smoke.py
├── test_offline.py
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
├── .env.example
└── README.md
```

## Security

- API credentials are read from server-side environment variables.
- API keys are not included in the source code.
- Local study data is stored using SQLite.
- Uploaded study materials are processed locally by the application.

## Project

**Developed for:** Sarvam AI Year-End Hackathon 2026

**GitHub:** https://github.com/Soham-2305/studylens

**Core idea:** Helping students move beyond repeatedly reading notes to actively remembering, understanding and reproducing what they learn.