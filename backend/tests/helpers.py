"""Shared Phase 3 test helpers."""


def question_payload(exam_id, subject_id, text="What is 2 + 2?", **overrides):
    payload = {
        "exam_id": exam_id,
        "subject_id": subject_id,
        "question_type": "mcq_single",
        "category": "historical",
        "question_text": text,
        "difficulty": "easy",
        "explanation": "Basic arithmetic.",
        "options": [
            {"option_id": "A", "option_text": "4", "is_correct": True},
            {"option_id": "B", "option_text": "5", "is_correct": False},
            {"option_id": "C", "option_text": "6", "is_correct": False},
        ],
        "sources": [],
    }
    payload.update(overrides)
    return payload


def create_question(client, headers, exam_id, subject_id, text="What is 2 + 2?", **kw):
    resp = client.post(
        "/api/v1/questions",
        json=question_payload(exam_id, subject_id, text, **kw),
        headers=headers,
    )
    return resp


def create_source(client, headers, title="NCERT History", **kw):
    payload = {
        "title": title,
        "source_type": "book",
        "publisher": "NCERT",
        "publication_date": "2020",
        "edition": "1st",
    }
    payload.update(kw)
    return client.post("/api/v1/sources", json=payload, headers=headers)
