# SRS (Software Requirements Specification)

## Project Title
**Automated Meeting Intelligence and Minutes Generation System**
- **Project ID:** `BCA_7`
- **Academic Year:** 2026
- **UN SDG:** Goal 9 (Industry, Innovation, and Infrastructure)

---

## 1. Introduction

### 1.1 Purpose
The purpose of this Software Requirements Specification (SRS) document is to provide a complete description of all the functional, behavioral, and non-functional requirements of the Automated Meeting Intelligence and Minutes Generation System.

### 1.2 Scope
This system is an intelligent meeting documentation and analytics platform. It ingests recorded meeting audio files or live microphone streams, executes automatic speech-to-text (ASR), identifies attendees, action items, critical dates, and technical decisions through Natural Language Processing (NLP), evaluates conversational sentiment, and outputs downloadable corporate Minutes of Meeting (MoM) documents in Word (.docx) and PDF formats.

### 1.3 Target Audience
- Project Managers, Team Leads, and Scrum Masters
- Academic & Research Project Evaluators
- Software Engineers & Administrative Personnel

---

## 2. Overall Description

### 2.1 Product Perspective
The system functions as an offline-first, browser-rendered desktop application using Python, Streamlit, SQLite, and client-side web APIs. It does not rely on mandatory cloud APIs or paid subscriptions, guaranteeing complete data privacy.

### 2.2 System Interface Diagram
```
[User Browser]
      │
      ▼
[Streamlit Frontend] ──> [Audio Recorder / File Uploader]
      │                               │
      │                               ▼
      │                      [Whisper Speech-to-Text]
      │                               │
      ▼                               ▼
[NLP Extraction Engine] <── [Meeting Transcript]
  ├── Attendee & Action Item Parser
  ├── Decision & Tech Detection
  ├── Date & Timeline Extractor
  ├── Extractive Text Summarizer
  └── TextBlob Sentiment Analyzer
      │
      ├──> [SQLite Database (`meetings.db`)]
      └──> [Document Synthesizer: DOCX / PDF]
```

### 2.3 User Classes & Characteristics
- **Standard User:** Uploads audio recordings, captures live discussions, reviews summaries, and exports documents.
- **Project Manager / Admin:** Inspects system analytics, audits user accounts, and reviews past meeting archives.

---

## 3. Functional Requirements

### FR-01: User Authentication & Profile Security
- **FR-01.1:** System shall allow user registration with full name, unique username, email, and password.
- **FR-01.2:** Passwords must be hashed using SHA-256 before persistence in the `users` SQLite table.
- **FR-01.3:** System shall authenticate users upon login and track session state without exposing plaintext credentials.

### FR-02: Speech-to-Text Transcription (Batch & Live)
- **FR-02.1:** System shall accept audio files in `.wav`, `.mp3`, `.m4a`, and `.ogg` formats (up to 200MB).
- **FR-02.2:** System shall provide real-time browser audio recording via `streamlit-mic-recorder` through HTML5 Audio API.
- **FR-02.3:** System shall transcribe audio locally using OpenAI Whisper (`base` model) backed by `ffmpeg`.

### FR-03: Information Extraction & Summarization
- **FR-03.1:** Extract assigned participants using patterns (`[Name] will [Task]`, `[Name] you will [Task]`, `[Name] is assigned to [Task]`).
- **FR-03.2:** Extract decision records (`decided to use [Tech]`, `agreed on [Item]`, `finalized [Protocol]`).
- **FR-03.3:** Identify temporal references (`Monday`, `tomorrow`, `25th October 2026`, `2026-11-20`).
- **FR-03.4:** Produce concise extractive executive summaries selecting core topic sentences.

### FR-04: Sentiment Analysis
- **FR-04.1:** Compute meeting polarity (-1.0 to +1.0) and subjectivity (0.0 to 1.0) using TextBlob.
- **FR-04.2:** Classify meeting tone as *Positive & Constructive*, *Objective / Neutral*, or *Critical / Concerned*.

### FR-05: Multi-Format Document Generation
- **FR-05.1:** Compile MoM into Microsoft Word (`.docx`) utilizing structured tables, headings, and bullet points via `python-docx`.
- **FR-05.2:** Generate print-ready Adobe PDF (`.pdf`) reports with headers, lines, and metrics via `ReportLab`.

### FR-06: Database Persistence & Raw Table Inspector
- **FR-06.1:** Store meeting metadata, transcript, summaries, and extraction lists in `meetings` table.
- **FR-06.2:** Provide a live in-browser database viewer for auditing tables and records.

### FR-07: Theming & UX
- **FR-07.1:** Hide native Streamlit chrome (header, deploy button, hamburger menu) without top gap.
- **FR-07.2:** Provide a custom interactive Light / Dark mode toggle switch.

---

## 4. Non-Functional Requirements

### 4.1 Performance & Latency
- Transcription latency for standard 30-second clips shall not exceed 10 seconds on CPU.
- Information extraction, summarization, and PDF synthesis must execute within 1.5 seconds.

### 4.2 Data Privacy & Security
- All speech processing and database operations must run locally on the host machine.
- No audio or transcript data shall be transmitted to external cloud APIs.

### 4.3 Reliability & Availability
- Embedded SQLite database uses Write-Ahead Logging (WAL) to prevent lock contention.
- Graceful fallbacks provided if microphone hardware or audio codecs are missing.

### 4.4 Usability & Aesthetics
- Responsive layout with high contrast typography, accessible metrics, and intuitive tabs.
