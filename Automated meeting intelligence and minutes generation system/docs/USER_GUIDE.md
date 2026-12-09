# INSTALLATION, SETUP & USER GUIDE

This guide details how to set up, run, and demonstrate the **Automated Meeting Intelligence and Minutes Generation System** on Windows, macOS, or Linux.

---

## **1. System Prerequisites**
- **Python:** Python 3.9 to 3.14 installed.
- **Git:** Git installed (optional, for cloning).
- **Web Browser:** Google Chrome, Microsoft Edge, Firefox, or Safari.

---

## **2. Installation Steps**

### Step 1: Clone or Navigate to the Workspace Directory
```bash
cd "C:\Users\AADI\OneDrive\Desktop\Automated meeting intelligence and minutes generation system"
```

### Step 2: Install Required Dependencies
Run pip install using the `requirements.txt` file:
```bash
pip install -r requirements.txt
```

*(Optional dependencies if using local Whisper speech models):*
- Install FFmpeg on your operating system if you wish to run local offline audio decoding through Whisper.

---

## **3. Running the Web Application**

Start the application with Streamlit:
```bash
streamlit run app/main.py
```

Streamlit will initialize the server and open your default web browser to:
👉 **`http://localhost:8501`**

---

## **4. Step-by-Step User Walkthrough**

### **Feature 1: Process New Meeting**
1. Enter your **Meeting Title** (e.g. *Sprint Planning Sync*) and select the **Meeting Date**.
2. **Input Options:**
   - **Upload Audio File:** Upload `.mp3`, `.wav`, or `.m4a` to transcribe using Whisper.
   - **Input Transcript / Notes:** Type, paste, or click the **`Load Sample Transcript`** button.
3. Click the primary button: **`🚀 Analyze Meeting & Generate Minutes`**.
4. The system immediately outputs:
   - **5 KPI Metrics:** Participants count, Action Items, Key Dates, Decisions, and Meeting Tone/Sentiment.
   - **Executive Summary:** Condensed paragraph capturing essential points.
   - **Action Items & Assignments:** Who is responsible for what.
   - **Decisions Made:** Technologies or strategies agreed upon.
   - **Sentiment Dynamics:** Overall sentiment and percentage of constructive vs. factual statements.
5. Click **`📄 Download Word Document (.docx)`** or **`📕 Download PDF Report (.pdf)`** to export the official MoM report.

### **Feature 2: Digital Archive & History**
1. Select **`📁 Meeting History & Records`** from the left navigation sidebar.
2. View all past meetings retrieved from the local `meetings.db` SQLite database.
3. Select any meeting to inspect previous action items, sentiment score, full transcript, and re-download official `.docx` and `.pdf` copies anytime.

### **Feature 3: Academic Specification**
1. Select **`ℹ️ Academic Project Info`** to review project supervisor details (**Amitoj Kaur**), Project ID (**BCA_7**), and UN SDG Goal 9 alignment.
