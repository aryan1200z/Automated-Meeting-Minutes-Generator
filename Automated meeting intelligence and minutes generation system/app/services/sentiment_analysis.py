from textblob import TextBlob

def analyze_sentiment(text: str) -> dict:
    """
    Analyzes overall meeting sentiment and sentence-level tone.
    Returns polarity (-1.0 to 1.0), subjectivity (0.0 to 1.0), and label.
    """
    if not text or not text.strip():
        return {
            "polarity": 0.0,
            "subjectivity": 0.0,
            "label": "Neutral",
            "emoji": "⚖️",
            "tone_breakdown": {"positive": 0, "neutral": 0, "negative": 0},
            "summary": "No speech content available to evaluate sentiment."
        }

    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    subjectivity = blob.sentiment.subjectivity

    # Determine overall sentiment label & emoji
    if polarity > 0.15:
        label = "Positive & Constructive"
        emoji = "📈"
    elif polarity < -0.15:
        label = "Critical / Concerned"
        emoji = "⚠️"
    else:
        label = "Objective / Neutral"
        emoji = "⚖️"

    # Analyze breakdown across sentences
    pos_count = 0
    neu_count = 0
    neg_count = 0

    for sentence in blob.sentences:
        p = sentence.sentiment.polarity
        if p > 0.1:
            pos_count += 1
        elif p < -0.1:
            neg_count += 1
        else:
            neu_count += 1

    total = max(1, pos_count + neu_count + neg_count)
    summary_text = (
        f"The meeting tone is primarily {label.lower()} with an overall polarity score of {polarity:+.2f} "
        f"and subjectivity of {subjectivity:.2f}. "
        f"{round((pos_count/total)*100)}% constructive statements, "
        f"{round((neu_count/total)*100)}% factual statements, and "
        f"{round((neg_count/total)*100)}% friction/critical points."
    )

    return {
        "polarity": round(polarity, 2),
        "subjectivity": round(subjectivity, 2),
        "label": label,
        "emoji": emoji,
        "tone_breakdown": {
            "positive": pos_count,
            "neutral": neu_count,
            "negative": neg_count
        },
        "summary": summary_text
    }
