# PROJECT SYNOPSIS & SPECIFICATION REPORT

## **1. Project Metadata**
- **Project ID:** `BCA_7`
- **Project Title:** Automated Meeting Intelligence and Minutes Generation System
- **Supervisor Name:** Amitoj Kaur
- **Academic Year:** 2026
- **UN Sustainable Development Goal (SDG):** **Goal 9: Industry, Innovation and Infrastructure**
- **Degree / Department:** Bachelor of Computer Applications (BCA)

---

## **2. Problem Statement**
Preparing meeting minutes manually is a repetitive, tedious, and time-consuming administrative task. Key discussion points, agreed-upon decisions, critical milestone dates, and assigned action items are frequently missed, delayed, or recorded inconsistently across teams. A Python-based intelligent software application that automatically processes meeting audio recordings and transcripts into structured, official Minutes of Meeting (MoM) documents dramatically increases organizational accuracy and saves valuable working hours.

---

## **3. Key Objectives**
1. **Automate Minutes Generation:** Eliminate manual note-taking by automatically producing formatted MoM documents.
2. **Hybrid Information Extraction:** Combine NLP pattern matching and regular expressions to accurately discover:
   - Attendees and participant assignments (`[Name] will [Task]`).
   - Decision and technology adoption records (`decided to use [Tool]`).
   - Milestone and calendar deadlines (days, relative references, and formatted dates).
   - NLTK-driven topic keywords.
3. **Sentiment & Tone Analysis:** Evaluate the overall meeting atmosphere (constructive, factual, or critical) and provide sentence-level dynamics breakdown.
4. **Multi-Format Exporting:** Offer instant downloads in both **Microsoft Word (.docx)** and **Adobe PDF (.pdf)** formats.
5. **Digital Record Archiving:** Persist all meeting records securely in a lightweight, zero-configuration local **SQLite3 database**.
6. **Accessible User Interface:** Deliver a clean, browser-based web interface built using **Streamlit**.

---

## **4. Tools, Technologies & Libraries**

| Category | Component / Library | Purpose in Project |
|---|---|---|
| **Core Language** | Python 3 | Primary development language for backend logic and data pipelines |
| **Web Interface** | Streamlit | Responsive browser-based UI for uploading, reviewing, and exporting |
| **Speech-to-Text** | OpenAI Whisper | Offline-capable automatic speech recognition (ASR) engine |
| **Information Extraction** | Regular Expressions (Regex) | High-precision pattern extraction for meeting assignments and decisions |
| **Natural Language Processing**| NLTK & TextBlob | Tokenization, stopword removal, keyword extraction, and sentiment polarity |
| **Database Storage** | SQLite 3 | Embedded relational storage for archiving meeting records and audit trails |
| **Word MoM Generation** | `python-docx` | Generates official Word documents with structured tables and bullet points |
| **PDF MoM Generation** | `ReportLab` | Compiles print-ready PDF reports with headers, dividers, and styling |
| **Version Control** | Git & GitHub | Code management and open-source collaboration |

---

## **5. Expected Research & Practical Outcomes**
- **Conference Paper & Synopsis Submission**
- **Working Functional Prototype**
- **Enterprise Product Development Baseline**
- **Industry & Academic Team Collaboration Tool**
