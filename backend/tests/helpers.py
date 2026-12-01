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


def create_published_question(
    client, headers, exam_id, subject_id, text="What is 2 + 2?",
    topic_id=None, difficulty="easy", options=None, **kw
):
    payload_kw = dict(topic_id=topic_id, difficulty=difficulty, **kw)
    if options is not None:
        payload_kw["options"] = options
    created = create_question(client, headers, exam_id, subject_id, text, **payload_kw)
    assert created.status_code == 201, created.text
    question_id = created.json()["id"]
    submitted = client.post(f"/api/v1/questions/{question_id}/submit", headers=headers)
    assert submitted.status_code == 200, submitted.text
    published = client.post(f"/api/v1/questions/{question_id}/publish", headers=headers)
    assert published.status_code == 200, published.text
    return published.json()


def create_test(client, headers, exam_id, question_version_ids=None, **overrides):
    payload = {
        "exam_id": exam_id,
        "title": "Assessment Mock",
        "test_type": "custom_practice",
        "duration_minutes": 30,
        "marks_per_correct": 2.0,
        "negative_marks": 0.5,
        "count": 1,
    }
    if question_version_ids is not None:
        payload["question_version_ids"] = question_version_ids
        payload["count"] = len(question_version_ids)
    payload.update(overrides)
    return client.post("/api/v1/tests", json=payload, headers=headers)
