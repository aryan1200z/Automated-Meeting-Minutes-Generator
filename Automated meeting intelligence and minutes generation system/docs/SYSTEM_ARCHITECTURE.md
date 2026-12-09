# SYSTEM ARCHITECTURE & TECHNICAL WORKFLOW

## **1. Architectural Overview**

The system employs a modular, linear-pipeline architecture with feedback persistence. Each stage isolates a specific concern (ingestion, transcription, text normalization, information extraction, sentiment analysis, document synthesis, and database archiving).

```
                      +-----------------------------+
                      |   Meeting Audio / Text      |
                      +--------------+--------------+
                                     |
                                     v
                      +-----------------------------+
                      | Speech-to-Text (Whisper)    |
                      |  or Raw Transcript Input    |
                      +--------------+--------------+
                                     |
                                     v
                      +-----------------------------+
                      |   Text Normalization        |
                      |   & Whitespace Cleaning     |
                      +--------------+--------------+
                                     |
            +------------------------+------------------------+
            |                        |                        |
            v                        v                        v
+-----------------------+ +-----------------------+ +-----------------------+
|  Pattern & NER Engine | | Sentiment Analysis    | | Summary & Keywords    |
|  - Attendees          | | (TextBlob & NLTK)     | | - Key sentences       |
|  - Action Items       | | - Polarity & Tone     | | - Top discussion terms|
|  - Dates & Deadlines  | | - Dynamics breakdown  | |                       |
|  - Key Decisions      | |                       | |                       |
+-----------+-----------+ +-----------+-----------+ +-----------+-----------+
            |                         |                         |
            +-------------------------+-------------------------+
                                     |
                                     v
                      +-----------------------------+
                      | Document Synthesis Engine   |
                      | - python-docx (.docx)       |
                      | - ReportLab (.pdf)          |
                      +--------------+--------------+
                                     |
                                     v
                      +-----------------------------+
                      | Persistent Storage & UI     |
                      | - SQLite Database Records   |
                      | - Streamlit Web Dashboard   |
                      +-----------------------------+
```

---

## **2. Core Module Breakdown**

### **A. Ingestion & Audio Processing (`app/services/audio_transcriber.py`)**
- Accepts `.mp3`, `.wav`, `.m4a`, and `.ogg` formats.
- Integrates with OpenAI Whisper (base model) for local speech-to-text.
- Employs dynamic imports (`importlib`) and defensive exceptions to maintain full application functionality even on minimal environments without FFmpeg.

### **B. Information Extraction Engine (`app/services/extractor.py`)**
- **Whitespace Cleaner:** Removes speech artifacts, irregular spaces, and handles punctuation attachment.
- **Pattern Matcher for Attendees & Actions:**
  - Detects patterns: `[Name] will [action] [deadline]`
  - Detects patterns: `[Name] is assigned to / responsible for [action]`
  - Filters common English pronouns (`we`, `they`, `this`, `it`) to prevent false-positive names.
- **Decision Extractor:** Captures patterns like `decided to use [Tool]`, `decided that`, and `agreed on [Item]`.
- **Temporal Entity Matcher:** Identifies days (`Monday`..`Sunday`), relative references (`Today`, `Tomorrow`, `Next week`), and formatted calendar dates (`24th September`, `2026-09-24`).
- **NLTK Keyword Generator:** Strips English stopwords and extracts the highest-frequency domain keywords.

### **C. Sentiment & Dynamics Engine (`app/services/sentiment_analysis.py`)**
- Computes overall polarity (`-1.0` to `+1.0`) and subjectivity (`0.0` to `1.0`).
- Classifies meeting mood into:
  - **Positive & Constructive** (Polarity > 0.15)
  - **Objective / Neutral** (-0.15 <= Polarity <= 0.15)
  - **Critical / Concerned** (Polarity < -0.15)
- Evaluates individual sentences to show what percentage of discussion was constructive, factual, or critical.

### **D. Document Generator (`app/services/doc_generator.py`)**
- **Microsoft Word (`.docx`):** Built using `python-docx`. Includes executive headings, metadata summary table, bulleted action items, bold highlighted attendees, decisions, and styled verbatim transcripts.
- **Adobe PDF (`.pdf`):** Programmed using `ReportLab` flowables. Implements clean margins, color palettes (deep navy `#1A365D`, brand blue `#3182CE`), line dividers, and formatted cell structures.

### **E. Relational Persistence (`app/database/database.py`)**
- SQLite schema: `meetings` table with automatic primary key, timestamp, attendees list, action items, dates, decisions, transcript, summary, and sentiment columns.
- Embedded storage at `data/meetings.db`.
- Automatic runtime column migration ensures backward compatibility.
