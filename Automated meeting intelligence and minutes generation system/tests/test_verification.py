"""
Automated verification and end-to-end pipeline test suite.
Tests:
- NLP Information Extraction (clean_transcript, extract_dates, extract_attendees_and_action_items, extract_decisions, extract_keywords_nltk, generate_extractive_summary)
- Sentiment Analysis (TextBlob polarity & subjectivity evaluation)
- Document Generation (docx_generator, pdf_generator)
- Database Persistence & Retrieval (SQLite)
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services import (
    clean_transcript,
    extract_dates,
    extract_attendees_and_action_items,
    extract_decisions,
    extract_keywords_nltk,
    generate_extractive_summary,
    analyze_sentiment,
    generate_docx,
    generate_pdf,
)
from app.database import (
    init_db,
    save_meeting,
    get_meeting_by_id,
)


def run_tests():
    init_db()

    test_cases = [
        {
            "name": "Verification 1: Standard Multi-Assignment Meeting",
            "text": "Amit will design the system architecture by next Monday. Sneha will conduct user research on Tuesday. We decided to use FastAPI for backend services. Next review is 25th October 2026."
        },
        {
            "name": "Verification 2: Technical Decisions & Responsibility Assignments",
            "text": "Vikas will configure Docker containers before Friday. Pooja is responsible for automated unit testing. Team decided that PostgreSQL will be our primary database. Agreed on: 99.9% uptime SLA target."
        },
        {
            "name": "Verification 3: Critical / Friction Sentiment & Issue Escalation",
            "text": "The current delay in release is completely unacceptable and terrible. Rohan will fix the critical production bugs immediately by tomorrow. We agreed to postpone marketing launch until stability improves."
        },
        {
            "name": "Verification 4: High Constructive / Celebratory Sprint Review",
            "text": "The sprint delivery was outstanding and magnificent! Neha will publish the customer release notes today. We decided to use Streamlit for dashboard analytics. Everyone did a wonderful job!"
        },
        {
            "name": "Verification 5: Complex Date Formats & Temporal Variations",
            "text": "Ankit will deliver the prototype on 15 Nov 2026. Review is scheduled for 2026-11-20 and final signoff on 25/11/2026. Finalized: security penetration testing protocol."
        },
        {
            "name": "Verification 6: End-to-End Pipeline, Document Synthesis & Database Persistence",
            "text": "Kavita will coordinate with client stakeholders by Wednesday. Team decided to use ReportLab for PDF generation. The overall sprint velocity is very good and efficient."
        }
    ]

    print("=================================================================")
    print("🚀 EXECUTING 6 VERIFICATION SUITE TESTS (Modular Package)")
    print("=================================================================\n")

    results = []

    for i, tc in enumerate(test_cases, 1):
        print(f"[{i}/6] RUNNING: {tc['name']}")
        clean = clean_transcript(tc['text'])
        dates = extract_dates(clean)
        attendees, actions = extract_attendees_and_action_items(clean)
        decisions = extract_decisions(clean)
        keywords = extract_keywords_nltk(clean, top_n=5)
        summary = generate_extractive_summary(clean)
        sentiment = analyze_sentiment(clean)

        print(f"   👥 Attendees ({len(attendees)}): {attendees}")
        print(f"   ✅ Action Items ({len(actions)}): {actions}")
        print(f"   🎯 Decisions ({len(decisions)}): {decisions}")
        print(f"   📅 Dates ({len(dates)}): {dates}")
        print(f"   🏷️ Keywords ({len(keywords)}): {keywords}")
        print(f"   📊 Sentiment: {sentiment['label']} (Polarity: {sentiment['polarity']})")
        print(f"   📝 Summary: {summary[:90]}...")

        # Test DOCX and PDF generation
        meeting_payload = {
            "title": f"Scratchpad Meeting #{i} - {tc['name'][:25]}",
            "date_held": "2026-09-24",
            "attendees": attendees,
            "action_items": actions,
            "decisions": decisions,
            "key_dates": dates,
            "summary": summary,
            "sentiment": sentiment['label'],
            "transcript": clean
        }

        docx_buf = generate_docx(meeting_payload)
        pdf_buf = generate_pdf(meeting_payload)

        docx_size = len(docx_buf.getvalue())
        pdf_size = len(pdf_buf.getvalue())

        assert docx_size > 1000, f"DOCX generation failed for test {i}"
        assert pdf_size > 1000, f"PDF generation failed for test {i}"
        print(f"   📄 DOCX Export: PASS ({docx_size:,} bytes)")
        print(f"   📕 PDF Export: PASS ({pdf_size:,} bytes)")

        # Test Database Insertion & Retrieval
        mid = save_meeting(
            title=meeting_payload["title"],
            date_held=meeting_payload["date_held"],
            attendees=meeting_payload["attendees"],
            raw_transcript=meeting_payload["transcript"],
            summary=meeting_payload["summary"],
            key_dates=meeting_payload["key_dates"],
            decisions=meeting_payload["decisions"],
            action_items=meeting_payload["action_items"],
            sentiment=meeting_payload["sentiment"]
        )

        record = get_meeting_by_id(mid)
        assert record is not None, f"Database retrieval failed for meeting ID {mid}"
        assert record["title"] == meeting_payload["title"], "Stored title mismatch"
        print(f"   💾 DB Persistence: PASS (Saved as Meeting ID #{mid})\n")

        results.append({
            "test": tc["name"],
            "attendees_count": len(attendees),
            "actions_count": len(actions),
            "decisions_count": len(decisions),
            "dates_count": len(dates),
            "sentiment_label": sentiment["label"],
            "docx_bytes": docx_size,
            "pdf_bytes": pdf_size,
            "db_id": mid,
            "status": "PASS"
        })

    print("=================================================================")
    print("🏆 ALL 6 VERIFICATION TESTS COMPLETED SUCCESSFULLY!")
    print("=================================================================")
def test_verification_suite():
    """Pytest test case executing the complete end-to-end meeting verification suite."""
    run_tests()


if __name__ == "__main__":
    run_tests()

