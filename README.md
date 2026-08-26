# AI StudyBuddy

A **web-based** study assistant powered by **Google Gemini AI**. Built entirely in Python using
[Gradio](https://gradio.app/) — no HTML, JavaScript, or CSS required.

---

## Features

| Tab | What it does |
|---|---|
| 📖 Explain a Topic | Enter any subject and get a clear, student-friendly explanation with examples |
| 📋 Summarize Notes | Paste your study notes → receive a concise, bullet-pointed summary |
| ❓ Quiz | Generate a multiple-choice quiz, type your answers, and get an instant score |
| 🃏 Flashcards | Generate front/back flashcards and step through them with Reveal / Prev / Next |

---

## Project Structure

```
ai_study_buddy/
├── main.py          ← Gradio web app — all pages, routes, and event handlers
├── ai_engine.py     ← Gemini API wrapper, prompt templates, response parsers
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Get a free Gemini API key

Go to [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey) and create a key.

### 3. Set your API key

**Option A — environment variable (recommended)**

```bash
# Windows (PowerShell)
$env:GEMINI_API_KEY = "YOUR_KEY_HERE"

# macOS / Linux
export GEMINI_API_KEY="YOUR_KEY_HERE"
```

**Option B — enter it in the web UI**

Click the **🔑 Gemini API Key** accordion at the top of the page and paste it there.

---

## Running the App

```bash
cd ai_study_buddy
python main.py
```

The app opens automatically at **http://localhost:7860** in your browser.

---

## Requirements

| Package | Version |
|---|---|
| Python | ≥ 3.10 |
| google-generativeai | ≥ 0.7.0 |
| gradio | ≥ 4.0.0 |

---

## Notes

- Built with **Gradio `gr.Blocks`** — the entire UI is defined in Python only.
- Uses **Gemini 1.5 Flash** (free tier). Change the model in `AIEngine.DEFAULT_MODEL` inside
  `ai_engine.py`.
- No data is stored locally; everything is in-memory per session.
