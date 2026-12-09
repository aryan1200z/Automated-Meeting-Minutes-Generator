# PROJECT DIRECTORY & MODULE DOCUMENTATION

## 1. Directory Structure

```
Automated Meeting Intelligence/
│
├── app/
│   ├── __init__.py
│   ├── main.py                        # Streamlit multi-tab web application (UI & controllers)
│   │
│   ├── services/                      # Business & processing services
│   │   ├── __init__.py
│   │   ├── audio_transcriber.py       # Speech-to-text pipeline (OpenAI Whisper + ffmpeg injection)
│   │   ├── extractor.py               # NLP information extraction (attendees, actions, decisions, dates, summary)
│   │   ├── sentiment_analysis.py      # Sentiment polarity & tone evaluator (TextBlob)
│   │   └── doc_generator.py           # Document synthesizers (python-docx for DOCX & ReportLab for PDF)
│   │
│   ├── database/                      # Persistence layer & user authentication
│   │   ├── __init__.py
│   │   └── database.py                # SQLite persistence layer, authentication & hashing
│   │
│   └── config/                        # Application configuration
│       ├── __init__.py
│       └── settings.py                # Centralized pathlib paths & environment configurations
│
├── tests/                             # Automated test suites
│   ├── __init__.py
│   └── test_verification.py           # Automated 6-step end-to-end verification test suite
│
├── scripts/                           # Utility scripts
│   ├── __init__.py
│   └── generate_samples.py            # Sample audio generator script
│
├── data/                              # Persistent application data
│   ├── audio/                         # Sample audio directory (.wav, .mp3, .m4a)
│   └── meetings.db                    # Embedded SQLite database file
│
├── docs/                              # Project Documentation
│   ├── DATABASE_SCHEMA.md             # Database schema, ER diagram & data dictionary
│   ├── PROJECT_DOCUMENTATION.md       # Complete module index and development reference
│   ├── PROJECT_SYNOPSIS.md            # Academic synopsis & project specifications
│   ├── README.md                      # Documentation hub index
│   ├── SRS_DOCUMENT.md                # Software Requirements Specification (Functional & Non-Functional)
│   ├── SYSTEM_ARCHITECTURE.md         # Architectural pipeline & flowcharts
│   ├── TEST_PLAN_AND_VERIFICATION.md  # Automated test suite matrix and execution manual
│   └── USER_GUIDE.md                  # User walkthrough & operation guide
│
├── .env.example                       # Sample environment configuration
├── .gitignore                         # Version control exclusions
├── LICENSE                            # License terms
├── README.md                          # Main project guide
└── requirements.txt                   # Complete Python package dependency declarations
```

---

## 2. Core Python Packages & Modules Reference

### 1. `app.main` ([`app/main.py`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/app/main.py))
- **Role:** Main application controller and user interface.
- **Key Functions:**
  - Manages session state (`nav_page`, `theme_mode`, `working_transcript`, `authenticated_user`).
  - Hides native Streamlit header/chrome while keeping a zero-gap top layout.
  - Implements dynamic light/dark mode with CSS custom properties.
  - Hosts 5 main application views: *Home*, *Process Meeting & Generate MoM*, *Archive & Meeting History*, *Analytics & Insights*, and *Account*.

### 2. `app.services.audio_transcriber` ([`app/services/audio_transcriber.py`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/app/services/audio_transcriber.py))
- **Role:** Audio ingestion and speech recognition.
- **Key Functions:**
  - `transcribe_audio_file(audio_bytes, filename)`: Auto-locates pre-compiled `ffmpeg` binary from `imageio-ffmpeg`, injects it into system `PATH`, and invokes the OpenAI Whisper model locally.

### 3. `app.services.extractor` ([`app/services/extractor.py`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/app/services/extractor.py))
- **Role:** NLP entity recognition and summarization.
- **Key Functions:**
  - `clean_transcript(text)`: Normalizes irregular speech whitespace and punctuation.
  - `extract_attendees_and_action_items(text)`: Identifies participants and action tasks using conversational syntax matching (`[Name] you will...`, `[Name] will...`, `[Name] to handle...`).
  - `extract_dates(text)`: Extracts days, relative dates, and formatted calendar stamps.
  - `extract_decisions(text)`: Captures formal tech adoptions and agreements.
  - `generate_extractive_summary(text)`: Creates an executive summary.
  - `extract_keywords_nltk(text)`: Computes high-frequency topic keywords.

### 4. `app.services.sentiment_analysis` ([`app/services/sentiment_analysis.py`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/app/services/sentiment_analysis.py))
- **Role:** Conversational atmosphere and tone scoring.
- **Key Functions:**
  - `analyze_sentiment(text)`: Computes TextBlob polarity score (-1.0 to 1.0) and subjectivity (0.0 to 1.0), returning a descriptive label and emoji indicator.

### 5. `app.services.doc_generator` ([`app/services/doc_generator.py`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/app/services/doc_generator.py))
- **Role:** Multi-format document compilation.
- **Key Functions:**
  - `generate_docx(meeting_data)`: Creates official `.docx` Word documents with corporate styles, tables, action lists, and verbatim transcripts.
  - `generate_pdf(meeting_data)`: Builds print-ready `.pdf` files using ReportLab Platypus elements.

### 6. `app.database.database` ([`app/database/database.py`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/app/database/database.py))
- **Role:** Persistence layer and authentication.
- **Key Functions:**
  - `init_db()`: Initializes `users` and `meetings` tables within `data/meetings.db`.
  - `register_user(...)`, `authenticate_user(...)`: SHA-256 hashed password verification.
  - `save_meeting(...)`, `get_all_meetings(...)`, `get_meeting_by_id(...)`: Record transactions.

### 7. `app.config.settings` ([`app/config/settings.py`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/app/config/settings.py))
- **Role:** Centralized configuration and filesystem paths.
- **Key Properties:**
  - `PROJECT_ROOT`, `DATA_DIR`, `DB_PATH`, `AUDIO_DIR`, `WHISPER_MODEL`.
