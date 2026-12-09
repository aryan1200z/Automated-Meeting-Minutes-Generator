# DATABASE DESIGN & SCHEMA DICTIONARY

## 1. Overview
The **Automated Meeting Intelligence and Minutes Generation System** uses an embedded, zero-configuration **SQLite 3** relational database engine stored at `data/meetings.db`, managed via the [`app.database.database`](file:///c:/Users/AADI/OneDrive/Desktop/Automated%20meeting%20intelligence%20and%20minutes%20generation%20system/app/database/database.py) module.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ MEETINGS : records
    
    USERS {
        INTEGER id PK "Auto Increment"
        TEXT username UK "Unique login handle"
        TEXT full_name "Display name"
        TEXT email UK "Unique email address"
        TEXT password_hash "SHA-256 hash"
        TIMESTAMP created_at "Account creation timestamp"
    }

    MEETINGS {
        INTEGER id PK "Auto Increment"
        INTEGER user_id FK "References users(id)"
        TEXT title "Meeting Title / Subject"
        TEXT date_held "Meeting Date (YYYY-MM-DD)"
        TEXT attendees "Comma-separated list of attendees"
        TEXT raw_transcript "Full text transcript"
        TEXT summary "Extractive executive summary"
        TEXT key_dates "Comma-separated detected dates"
        TEXT decisions "Comma-separated technical decisions"
        TEXT action_items "Comma-separated task assignments"
        TEXT sentiment "Positive / Neutral / Critical"
        REAL sentiment_polarity "TextBlob polarity score"
        REAL sentiment_subjectivity "TextBlob subjectivity score"
        TIMESTAMP created_at "Processing timestamp"
    }
```

---

## 3. Data Dictionary

### Table: `users`
Stores user credentials and profile metadata.

| Column Name | Data Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique identifier for each user |
| `username` | `TEXT` | `UNIQUE NOT NULL` | Login username |
| `full_name` | `TEXT` | `NOT NULL` | Full legal or display name |
| `email` | `TEXT` | `UNIQUE NOT NULL` | User email address |
| `password_hash` | `TEXT` | `NOT NULL` | SHA-256 hexadecimal string of the password |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Account creation timestamp |

---

### Table: `meetings`
Stores processed meeting records, transcripts, extracted information, and metadata.

| Column Name | Data Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique identifier for each meeting |
| `user_id` | `INTEGER` | `REFERENCES users(id)` | Author or owner of the meeting record |
| `title` | `TEXT` | `NOT NULL` | Meeting Subject or Title |
| `date_held` | `TEXT` | `NOT NULL` | Date when meeting occurred |
| `attendees` | `TEXT` | `NULLABLE` | Comma-separated participant names |
| `raw_transcript` | `TEXT` | `NOT NULL` | Cleaned verbatim text transcript |
| `summary` | `TEXT` | `NULLABLE` | Extracted executive summary |
| `key_dates` | `TEXT` | `NULLABLE` | Comma-separated deadline references |
| `decisions` | `TEXT` | `NULLABLE` | Comma-separated technical decisions |
| `action_items` | `TEXT` | `NULLABLE` | Comma-separated task delegations |
| `sentiment` | `TEXT` | `NULLABLE` | High-level tone categorization |
| `sentiment_polarity` | `REAL` | `DEFAULT 0.0` | Numerical polarity (-1.0 to 1.0) |
| `sentiment_subjectivity` | `REAL` | `DEFAULT 0.0` | Numerical subjectivity (0.0 to 1.0) |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Time minutes were generated |

---

## 4. Query Examples & Operations

### A. Insert a New Meeting Record
```sql
INSERT INTO meetings (
    user_id, title, date_held, attendees, raw_transcript,
    summary, key_dates, decisions, action_items,
    sentiment, sentiment_polarity, sentiment_subjectivity
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
```

### B. Retrieve Meeting History for Current User
```sql
SELECT id, title, date_held, created_at, sentiment
FROM meetings
WHERE user_id = ? OR user_id IS NULL
ORDER BY id DESC;
```

### C. Live Table Inspection
Accessed directly within the web application via the **"Archive & Meeting History"** tab using:
```python
import sqlite3
import pandas as pd
conn = sqlite3.connect("meetings.db")
df = pd.read_sql_query("SELECT * FROM users", conn)
```
