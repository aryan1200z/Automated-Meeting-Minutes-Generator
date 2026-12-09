import re
from collections import Counter

DAYS_OF_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
    "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
]

def clean_transcript(text: str) -> str:
    """Normalizes whitespace and fixes irregular spacing."""
    if not text:
        return ""
    # Replace multiple spaces/tabs with single space
    cleaned = re.sub(r'[ \t]+', ' ', text)
    # Fix whitespace before punctuation
    cleaned = re.sub(r'\s+([,.:;?!])', r'\1', cleaned)
    # Normalize newlines
    cleaned = re.sub(r'\n+', '\n', cleaned)
    return cleaned.strip()

def extract_dates(text: str) -> list:
    """Extracts date expressions, days, and time horizons using regex."""
    dates = []
    
    # 1. Day references (Monday, Friday, etc., with today, tomorrow, yesterday)
    relative_pattern = r'\b(today|tomorrow|yesterday|tonight|next week|next month)\b'
    for match in re.finditer(relative_pattern, text, re.IGNORECASE):
        dates.append(match.group(0).capitalize())
        
    for day in DAYS_OF_WEEK:
        if re.search(r'\b' + day + r'\b', text, re.IGNORECASE):
            dates.append(day)
            
    # 2. Formats like "24th September", "September 24", "15 Oct 2026", "2026-09-24", "24/09/2026"
    month_regex = "|".join(MONTHS)
    pattern1 = rf'\b(\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{month_regex})(?:\s+\d{{4}})?)\b'
    pattern2 = rf'\b((?:{month_regex})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:\s*,\s*\d{{4}})?)\b'
    pattern3 = r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b'
    pattern4 = r'\b(\d{4}-\d{2}-\d{2})\b'
    
    for pat in [pattern1, pattern2, pattern3, pattern4]:
        for match in re.finditer(pat, text, re.IGNORECASE):
            dates.append(match.group(0))
            
    # Remove duplicates preserving order
    seen = set()
    unique_dates = []
    for d in dates:
        d_lower = d.lower()
        if d_lower not in seen:
            seen.add(d_lower)
            unique_dates.append(d)
    return unique_dates

def extract_attendees_and_action_items(text: str) -> tuple:
    """
    Extracts participant names and action items using regex pattern matching and conversational syntax.
    Handles:
    - [Name] you will [task]
    - [Name] will [task]
    - [Name] please [task]
    - [Name] to handle/work on/take care of [task]
    - [Name] is assigned to/responsible for [task]
    - Attendees/Participants headers
    """
    attendees = []
    action_items = []
    
    stop_names = {
        "we", "it", "this", "that", "there", "they", "he", "she", "who", "all",
        "you", "i", "everyone", "someone", "nobody", "team", "meeting", "project",
        "then", "also", "so", "and", "or", "but", "if", "when", "today", "tomorrow", "now"
    }

    # Normalize split delimiters to identify individual instructions even if periods are missing
    # In live speech, people often say: "Rahul you will ... Priya you will ... Aman you will ..." without periods.
    # We insert virtual sentence breaks before capitalized names that are followed by "you will" or "will".
    preprocessed_text = re.sub(r'(?<=[a-z0-9])\s+([A-Z][a-z]+)\s+(?:you\s+will|will|to\s+handle|please)\b', r'. \1 will', text)
    
    segments = re.split(r'[,.\n;]+|\b(?:and\s+then|next|also)\b', preprocessed_text, flags=re.IGNORECASE)
    
    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
            
        # Pattern 1: "[Name] you will [action]" or "[Name], you will [action]"
        m1 = re.search(r'\b([A-Z][a-z]+)\s*,?\s+you\s+will\s+([^.\n;]+)', seg, re.IGNORECASE)
        if m1:
            name = m1.group(1).capitalize()
            task = m1.group(2).strip()
            if name.lower() not in stop_names:
                attendees.append(name)
                action_items.append(f"{name}: {task.capitalize()}")
                continue

        # Pattern 2: "[Name] will [action]"
        m2 = re.search(r'\b([A-Z][a-z]+)\s+will\s+([^.\n;]+)', seg)
        if m2:
            name = m2.group(1).capitalize()
            task = m2.group(2).strip()
            if name.lower() not in stop_names:
                attendees.append(name)
                action_items.append(f"{name}: Will {task}")
                continue

        # Pattern 3: "[Name] please [action]" or "[Name] to handle/work on/lead [action]"
        m3 = re.search(r'\b([A-Z][a-z]+)\s*,?\s+(?:please|to|should|must)\s+(?:handle|work\s+on|lead|take\s+care\s+of|prepare|develop|complete|build|manage|setup|design)\s+([^.\n;]+)', seg, re.IGNORECASE)
        if m3:
            name = m3.group(1).capitalize()
            task = m3.group(2).strip()
            if name.lower() not in stop_names:
                attendees.append(name)
                action_items.append(f"{name}: {task.capitalize()}")
                continue

        # Pattern 4: "[Name] is responsible for / assigned to / going to / needs to / has to [action]"
        m4 = re.search(
            r'\b([A-Z][a-z]+)\s+(?:is responsible for|is assigned to|agreed to|is going to|needs to|has to)\s+([^.\n;]+)',
            seg,
            re.IGNORECASE,
        )
        if m4:
            name = m4.group(1).capitalize()
            task = m4.group(2).strip()
            if name.lower() not in stop_names:
                attendees.append(name)
                action_items.append(f"{name}: {task.capitalize()}")
                continue

        # Pattern 4b: Speaker prefix "[Name]: ..."
        m_speaker = re.match(r'^([A-Z][a-z]{1,20})\s*:\s+(.+)$', seg)
        if m_speaker:
            name = m_speaker.group(1).capitalize()
            if name.lower() not in stop_names and name.lower() not in {
                "attendees", "participants", "present", "members", "note", "notes",
                "summary", "decision", "decisions", "action", "actions", "agenda", "topic",
                "finalized", "approved", "agreed", "resolved", "deadline", "milestone",
                "status", "update", "important", "reminder", "conclusion", "minutes"
            }:
                attendees.append(name)

    # Pattern 5: Common attendee headers e.g., "Participants: Rahul, Aman, Priya" or "Attendees: ..."
    pattern_att_header = r'(?:attendees|participants|present|members)\s*:\s*([^.\n]+)'
    match_hdr = re.search(pattern_att_header, text, re.IGNORECASE)
    if match_hdr:
        raw_names = re.split(r'[,&]|\band\b', match_hdr.group(1))
        for rn in raw_names:
            clean_rn = rn.strip()
            if clean_rn and clean_rn.isalpha() and clean_rn.lower() not in stop_names:
                attendees.append(clean_rn.capitalize())

    # Remove duplicates while preserving order
    seen = set()
    unique_attendees = []
    for a in attendees:
        if a.lower() not in seen:
            seen.add(a.lower())
            unique_attendees.append(a)
            
    seen_tasks = set()
    unique_actions = []
    for act in action_items:
        clean_act = act.strip()
        if clean_act.lower() not in seen_tasks:
            seen_tasks.add(clean_act.lower())
            unique_actions.append(clean_act)

    return unique_attendees, unique_actions

def extract_decisions(text: str) -> list:
    """
    Extracts decisions made during the meeting using pattern indicators:
    - decided to use / decided that
    - agreed to / agreed on
    - finalized / conclusion
    - we chose / we will go with
    """
    decisions = []
    
    # 1. "decided to use [Tool]" or "decided to [Action]"
    pat_decided = r'(?:we\s+|team\s+)?decided\s+to\s+(?:use\s+)?([^.\n;]+)'
    for m in re.finditer(pat_decided, text, re.IGNORECASE):
        item = m.group(1).strip()
        decisions.append(f"Decided to {item}")

    pat_decided_gen = r'(?:we\s+|team\s+)?decided\s+that\s+([^.\n;]+)'
    for m in re.finditer(pat_decided_gen, text, re.IGNORECASE):
        decisions.append(f"Decided that {m.group(1).strip()}")

    # 2. "agreed on / agreed to"
    pat_agreed = r'(?:agreed\s+(?:on|to|upon))\s+([^.\n;]+)'
    for m in re.finditer(pat_agreed, text, re.IGNORECASE):
        decisions.append(f"Agreed on: {m.group(1).strip()}")

    # 3. "finalized [something]" or "finalized: [something]"
    pat_finalized = r'finalized(?:\s*:|\s+)\s*([^.\n;]+)'
    for m in re.finditer(pat_finalized, text, re.IGNORECASE):
        decisions.append(f"Finalized: {m.group(1).strip()}")

    # 4. "chose / selected [Tool/Strategy]"
    pat_chose = r'(?:we\s+|team\s+)?(?:chose|selected|will\s+go\s+with)\s+([^.\n;]+)'
    for m in re.finditer(pat_chose, text, re.IGNORECASE):
        decisions.append(f"Selected: {m.group(1).strip()}")

    # Dedup
    seen = set()
    unique_decisions = []
    for d in decisions:
        if d.lower() not in seen:
            seen.add(d.lower())
            unique_decisions.append(d)
    return unique_decisions

def extract_keywords_nltk(text: str, top_n: int = 8) -> list:
    """Extracts top keywords using NLTK or fallback token frequency."""
    try:
        import nltk
        from nltk.corpus import stopwords
        from nltk.tokenize import word_tokenize
        try:
            stop_words = set(stopwords.words('english'))
        except LookupError:
            nltk.download('stopwords', quiet=True)
            stop_words = set(stopwords.words('english'))
        try:
            tokens = word_tokenize(text)
        except LookupError:
            nltk.download('punkt', quiet=True)
            tokens = word_tokenize(text)
            
        words = [w.capitalize() for w in tokens if w.isalpha() and w.lower() not in stop_words and len(w) > 2]
    except Exception:
        # Regex fallback
        words = [w.capitalize() for w in re.findall(r'\b[a-zA-Z]{3,}\b', text) if w.lower() not in {
            'the', 'and', 'for', 'will', 'that', 'this', 'with', 'from', 'have', 'were', 'been'
        }]
        
    counts = Counter(words)
    return [word for word, _ in counts.most_common(top_n)]

def generate_extractive_summary(text: str, max_sentences: int = 4) -> str:
    """
    Extractive summarizer scoring sentences by key terms, action indicators, and decisions.
    Provides immediate zero-dependency, ultra-fast summary generation.
    """
    cleaned = clean_transcript(text)
    sentences = re.split(r'(?<=[.?!])\s+', cleaned)
    if len(sentences) <= max_sentences:
        return " ".join(sentences)
        
    key_signals = ['will', 'decided', 'agree', 'responsible', 'deadline', 'complete', 'prepare', 'work on', 'finalize']
    scored = []
    for i, s in enumerate(sentences):
        score = 0
        s_lower = s.lower()
        for signal in key_signals:
            if signal in s_lower:
                score += 2
        # Slight boost for earlier sentences and actionable statements
        score += max(0, 3 - i * 0.5)
        scored.append((score, i, s))
        
    scored.sort(key=lambda x: x[0], reverse=True)
    top_sentences = sorted(scored[:max_sentences], key=lambda x: x[1])
    return " ".join([item[2] for item in top_sentences])
