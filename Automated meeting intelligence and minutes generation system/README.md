# Automated Meeting Intelligence & Minutes Generation System

[![Python](https://img.shields.io/badge/Python-3.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![NLP](https://img.shields.io/badge/NLP-NLTK%20%7C%20TextBlob-green.svg)](https://www.nltk.org/)
[![ASR](https://img.shields.io/badge/ASR-OpenAI%20Whisper-orange.svg)](https://github.com/openai/whisper)
[![Database](https://img.shields.io/badge/Database-SQLite%203-003B57.svg)](https://www.sqlite.org/)

An enterprise-grade, privacy-first meeting intelligence system that transcribes recorded audio or live speech, extracts attendees, decisions, key dates, and action items via Natural Language Processing, evaluates emotional atmosphere through sentiment analysis, and compiles download-ready corporate Minutes of Meeting (MoM) documents in Word (`.docx`) and PDF (`.pdf`) formats.

---

## 📑 Table of Contents
1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [System Architecture](#system-architecture)
4. [Project Structure](#project-structure)
5. [Requirements & Prerequisites](#requirements--prerequisites)
6. [Installation](#installation)
7. [Configuration](#configuration)
8. [Running Locally](#running-locally)
9. [Running Tests](#running-tests)
10. [Usage Guide](#usage-guide)
11. [Troubleshooting](#troubleshooting)
12. [Documentation Hub](#documentation-hub)

---

## 🎯 Project Overview
Preparing meeting minutes manually is time-consuming and error-prone. Key milestones, decisions, and task assignments are often misrecorded or missed altogether. This system automates the end-to-end meeting workflow—from audio ingestion and speech recognition to entity extraction, tone analysis, SQLite persistence, and document compilation.

All processing runs completely **locally and offline**—no meeting recordings or transcripts are transmitted to external cloud APIs.

---

## ✨ Key Features
- **Speech-to-Text (ASR):** Local transcription powered by OpenAI Whisper (`base` model) with auto-configured FFmpeg fallback.
- **Live Microphone Recording:** Real-time audio capture directly in your browser.
- **NLP Information Extraction:**
  - Identifies attendees and assigned responsibilities using natural conversational syntax.
  - Extracts key technical/business decisions and milestones.
  - Captures calendar dates, relative expressions (today, tomorrow, next week), and international formats.
  - Generates extractive executive summaries and topic keywords.
- **Sentiment & Dynamics Analysis:** Calculates polarity (-1.0 to +1.0) and subjectivity (0.0 to 1.0) with sentence-by-sentence tone breakdown (constructive, factual, friction).
- **Multi-Format MoM Generation:**
  - Formatted Microsoft Word (`.docx`) reports with styled tables and bullet points.
  - Print-ready Adobe PDF (`.pdf`) reports with professional corporate typography.
- **Persistent Archive & History:** Local SQLite database with multi-account authentication, encrypted password storage, and meeting search.
- **Modern User Experience:** Streamlit multi-tab interface featuring custom light/dark mode theming and live database table inspection.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    A[Audio Input / Stream] --> B[Whisper STT Service]
    T[Raw Text Input] --> C[NLP Extractor Service]
    B --> C
    C --> D[Attendees & Actions]
    C --> E[Decisions & Key Dates]
    C --> F[Executive Summary]
    C --> G[Sentiment Analysis]
    D & E & F & G --> H[SQLite Database]
    D & E & F & G --> I[DOCX Generator]
    D & E & F & G --> J[PDF Generator]
    H & I & J --> K[Streamlit UI Dashboard]
```

---

## 📂 Project Structure

```
Automated Meeting Intelligence/
│
├── app/
│   ├── __init__.py
│   ├── main.py                        # Streamlit web application controller
│   │
│   ├── services/                      # Processing & extraction services
│   │   ├── __init__.py
│   │   ├── audio_transcriber.py       # Speech recognition (OpenAI Whisper)
│   │   ├── extractor.py               # NLP entities, actions, decisions, dates, summary
│   │   ├── sentiment_analysis.py      # Tone scoring & sentiment polarity
│   │   └── doc_generator.py           # Word (.docx) & PDF (.pdf) generators
│   │
│   ├── database/                      # SQLite persistence & authentication
│   │   ├── __init__.py
│   │   └── database.py                # Database transactions & password hashing
│   │
│   └── config/                        # Configuration & path management
│       ├── __init__.py
│       └── settings.py                # Centralized pathlib paths & environment settings
│
├── tests/                             # Automated test suites
│   ├── __init__.py
│   └── test_verification.py           # 6-step end-to-end verification pipeline
│
├── scripts/                           # Utility scripts
│   ├── __init__.py
│   └── generate_samples.py            # Synthetic sample audio generator
│
├── data/                              # Persistent data storage
│   ├── audio/                         # Sample audio files (.wav, .mp3, .m4a)
│   └── meetings.db                    # Embedded SQLite database
│
├── docs/                              # Project documentation
│   ├── DATABASE_SCHEMA.md             # Data dictionary and ER diagram
│   ├── PROJECT_DOCUMENTATION.md       # Module index and developer guide
│   ├── PROJECT_SYNOPSIS.md            # Project synopsis and specifications
│   ├── README.md                      # Documentation hub index
│   ├── SRS_DOCUMENT.md                # Software Requirements Specification
│   ├── SYSTEM_ARCHITECTURE.md         # Architecture diagrams and specifications
│   ├── TEST_PLAN_AND_VERIFICATION.md  # Verification matrix and test instructions
│   └── USER_GUIDE.md                  # Comprehensive user operation walkthrough
│
├── .env.example                       # Sample environment configuration
├── .gitignore                         # Git exclusion rules
├── LICENSE                            # Software license
├── README.md                          # Primary project documentation
└── requirements.txt                   # Dependency declarations
```

---

## 📦 Requirements & Prerequisites
- **Python:** Version 3.9 through 3.12+
- **OS:** Windows, macOS, or Linux
- **FFmpeg:** Automatically supplied via `imageio-ffmpeg` (or installed system-wide for Whisper offline decoding)

---

## 🚀 Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd "Automated meeting intelligence and minutes generation system"
   ```

2. **(Optional) Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## ⚙️ Configuration
The system works out-of-the-box with zero configuration. To override default paths or Whisper model sizes, copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

| Variable | Default Value | Description |
|---|---|---|
| `MEETING_DATA_DIR` | `data` | Root directory for application data |
| `MEETING_DB_PATH` | `data/meetings.db` | SQLite database file location |
| `MEETING_AUDIO_DIR` | `data/audio` | Directory storing sample audio recordings |
| `WHISPER_MODEL` | `base` | Model size (`tiny`, `base`, `small`, `medium`) |

---

## 💻 Running Locally

Launch the Streamlit web dashboard:

```bash
streamlit run app/main.py
```

The application will start and automatically open in your default browser at:
👉 **`http://localhost:8501`**

---

## 🧪 Running Tests

Execute the comprehensive automated verification test suite:

```bash
python tests/test_verification.py
```

Generate fresh test audio samples:

```bash
python scripts/generate_samples.py
```

---

## 📖 Usage Guide
1. **Home:** Overview of system capabilities and workflow.
2. **Process Meeting & Generate MoM:**
   - Record live microphone audio, upload audio files (`.wav`, `.mp3`, `.m4a`), or paste meeting transcripts.
   - Click **Run Meeting Intelligence Pipeline** to extract action items, attendees, decisions, dates, keywords, and sentiment.
   - Download generated `.docx` and `.pdf` files instantly.
3. **Archive & Meeting History:** Search past minutes, view full metadata, and re-export documents.
4. **Analytics & Insights:** Review aggregate metrics across all historical meetings.
5. **Account:** Register or log in to manage personalized meeting archives.

---

## 🛠️ Troubleshooting
- **Whisper/FFmpeg warnings:** `imageio-ffmpeg` automatically discovers and links FFmpeg on Windows. If offline transcription is unavailable, you can paste meeting text directly into the transcript tab.
- **Port already in use:** If port 8501 is occupied, run `streamlit run app/main.py --server.port 8502`.
- **Database lock:** Ensure no external SQLite tools have locked `data/meetings.db`.

---

## 📚 Documentation Hub
For full technical specifications, consult the detailed documents in [`docs/`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/docs):
- [`docs/SYSTEM_ARCHITECTURE.md`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/docs/SYSTEM_ARCHITECTURE.md)
- [`docs/DATABASE_SCHEMA.md`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/docs/DATABASE_SCHEMA.md)
- [`docs/USER_GUIDE.md`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/docs/USER_GUIDE.md)
- [`docs/SRS_DOCUMENT.md`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/docs/SRS_DOCUMENT.md)
- [`docs/TEST_PLAN_AND_VERIFICATION.md`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/docs/TEST_PLAN_AND_VERIFICATION.md)
