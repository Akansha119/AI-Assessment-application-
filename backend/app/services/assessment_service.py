"""Assessment engine: test creation, attempts, autosave, scoring and results.

Raises:
    LookupError — exam/subject/topic/version/attempt/result not found.
    ValueError  — invalid configuration, immutable published test, expired or
                  already-submitted attempt, invalid answer option.
"""
import json
import random
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.assessment import StudentAnswer, Test, TestAttempt, TestQuestion, TestResult
from app.repositories.assessment_repository import (
    AnswerRepository,
    AttemptRepository,
    PublishedVersionRepository,
    ResultRepository,
    TestRepository,
)
from app.core.logging import get_logger
from app.repositories.exam_repository import ExamRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.topic_repository import TopicRepository
from app.schemas.assessment import (
    AnalyticsItem,
    AnswerOut,
    AnswerSaveIn,
    AttemptOut,
    AttemptQuestionOut,
    ResultAnalyticsOut,
    ResultDetailOut,
    ResultOut,
    ResultQuestionOut,
    TestCreate,
    TestDetailOut,
    TestOut,
    TestStudentDetailOut,
    TestStudentQuestionOut,
    TestQuestionStaffOut,
    TestUpdate,
)


logger = get_logger("assessiq.assessment")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _json_list(value: Optional[str]) -> list:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _json_map(value: Optional[str]) -> dict:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


class AssessmentService:
    def __init__(self, db: Session):
        self.db = db
        self.tests = TestRepository(db)
        self.test_questions = None
        self.attempts = AttemptRepository(db)
        self.answers = AnswerRepository(db)
        self.results = ResultRepository(db)
        self.versions = PublishedVersionRepository(db)
        self.exams = ExamRepository(db)
        self.subjects = SubjectRepository(db)
        self.topics = TopicRepository(db)

    # ---------- serialization ----------
    def _question_count(self, test: Test) -> int:
        return len(test.questions)

    def _total_marks(self, test: Test) -> float:
        return round(sum(q.marks for q in test.questions), 2)

    def to_test_out(self, test: Test) -> TestOut:
        return TestOut(
            id=test.id,
            exam_id=test.exam_id,
            subject_id=test.subject_id,
            topic_id=test.topic_id,
            title=test.title,
            description=test.description,
            test_type=test.test_type,
            duration_minutes=test.duration_minutes,
            marks_per_correct=test.marks_per_correct,
            negative_marks=test.negative_marks,
            randomize_questions=test.randomize_questions,
            randomize_options=test.randomize_options,
            status=test.status,
            is_active=test.is_active,
            question_count=self._question_count(test),
            total_marks=self._total_marks(test),
            created_at=test.created_at,
        )

    def to_test_detail(self, test: Test) -> TestDetailOut:
        questions = []
        for item in test.questions:
            version = item.version
            questions.append(
                TestQuestionStaffOut(
                    question_version_id=item.question_version_id,
                    question_id=version.question_id,
                    display_order=item.display_order,
                    marks=item.marks,
                    question_text=version.question_text,
                    question_type=version.question.question_type,
                    difficulty=version.difficulty,
                    explanation=version.explanation,
                    correct_answer=version.correct_answer,
                    options=[
                        {
                            "option_id": option.option_id,
                            "option_text": option.option_text,
                            "is_correct": option.is_correct,
                        }
                        for option in version.options
                    ],
                )
            )
        base = self.to_test_out(test)
        return TestDetailOut(**base.model_dump(), questions=questions)

    def to_test_student_detail(self, test: Test) -> TestStudentDetailOut:
        questions = [
            TestStudentQuestionOut(
                question_version_id=item.question_version_id,
                display_order=item.display_order,
                marks=item.marks,
                question_text=item.version.question_text,
                question_type=item.version.question.question_type,
                difficulty=item.version.difficulty,
                options=[
                    {"option_id": option.option_id, "option_text": option.option_text}
                    for option in item.version.options
                ],
            )
            for item in test.questions
        ]
        base = self.to_test_out(test)
        return TestStudentDetailOut(**base.model_dump(), questions=questions)

    def to_result_out(self, result: TestResult) -> ResultOut:
        attempt = result.attempt
        test = attempt.test
        started = _aware(attempt.started_at)
        submitted = _aware(attempt.submitted_at)
        time_taken = 0
        if started and submitted:
            time_taken = max(0, int((submitted - started).total_seconds()))
        return ResultOut(
            id=result.id,
            attempt_id=result.attempt_id,
            test_id=test.id,
            test_title=test.title,
            status=attempt.status,
            total_marks=result.total_marks,
            marks_obtained=result.marks_obtained,
            marks_percentage=(
                round(result.marks_obtained / result.total_marks * 100, 2)
                if result.total_marks
                else 0.0
            ),
            accuracy=result.accuracy,
            correct_count=result.correct_count,
            incorrect_count=result.incorrect_count,
            unanswered_count=result.unanswered_count,
            avg_response_time_seconds=result.avg_response_time_seconds,
            started_at=attempt.started_at,
            submitted_at=attempt.submitted_at,
            time_taken_seconds=time_taken,
        )

    def _answer_map(self, attempt: TestAttempt) -> dict:
        return {answer.question_version_id: answer for answer in attempt.answers}

    def _attempt_question_ids(self, attempt: TestAttempt) -> list[str]:
        order = _json_list(attempt.question_order)
        if order:
            return [str(value) for value in order]
        return [str(item.question_version_id) for item in attempt.test.questions]

    def _to_attempt_out(self, attempt: TestAttempt) -> AttemptOut:
        test = attempt.test
        by_version = {str(item.question_version_id): item for item in test.questions}
        answers = self._answer_map(attempt)
        option_orders = _json_map(attempt.option_orders)
        questions = []
        for index, version_id in enumerate(self._attempt_question_ids(attempt)):
            item = by_version.get(version_id)
            if item is None:
                continue
            version = item.version
            options = version.options
            order = option_orders.get(str(version.id))
            if order:
                rank = {option_id: i for i, option_id in enumerate(order)}
                options = sorted(
                    options, key=lambda option: rank.get(option.option_id, 999)
                )
            answer = answers.get(version.id)
            selected = _json_list(answer.selected_option_ids) if answer else []
            questions.append(
                AttemptQuestionOut(
                    question_version_id=version.id,
                    display_order=index + 1,
                    marks=item.marks,
                    question_text=version.question_text,
                    question_type=version.question.question_type,
                    difficulty=version.difficulty,
                    options=[
                        {"option_id": option.option_id, "option_text": option.option_text}
                        for option in options
                    ],
                    selected_option_ids=selected,
                    is_marked_for_review=(
                        answer.is_marked_for_review if answer else False
                    ),
                    time_spent_seconds=answer.time_spent_seconds if answer else 0,
                )
            )
        expires = _aware(attempt.expires_at) or _utcnow()
        remaining = max(0, int((expires - _utcnow()).total_seconds()))
        result = self.to_result_out(attempt.result) if attempt.result else None
        return AttemptOut(
            id=attempt.id,
            test_id=test.id,
            test_title=test.title,
            status=attempt.status,
            started_at=attempt.started_at,
            expires_at=attempt.expires_at,
            submitted_at=attempt.submitted_at,
            remaining_seconds=remaining,
            time_limit_enforced=attempt.time_limit_enforced,
            marks_per_correct=test.marks_per_correct,
            negative_marks=test.negative_marks,
            questions=questions,
            result=result,
        )

    # ---------- test configuration ----------
    def _validate_chain(self, exam_id, subject_id, topic_id) -> None:
        if self.exams.get(exam_id) is None:
            raise LookupError("Exam not found")
        if subject_id is not None and self.subjects.get(subject_id) is None:
            raise LookupError("Subject not found")
        if topic_id is not None:
            topic = self.topics.get(topic_id)
            if topic is None:
                raise LookupError("Topic not found")
            if subject_id is not None and topic.subject_id != subject_id:
                raise ValueError("Topic does not belong to the given subject")

    def _resolve_versions(self, payload: TestCreate):
        if payload.question_version_ids:
            seen = set()
            versions = []
            for version_id in payload.question_version_ids:
                if version_id in seen:
                    raise ValueError("Duplicate question versions are not allowed")
                seen.add(version_id)
                version = self.versions.get(version_id)
                if version is None:
                    raise LookupError(f"Question version {version_id} not found")
                if version.published_at is None:
                    raise ValueError(
                        "Only published question versions can be added to a test"
                    )
                if version.question.exam_id != payload.exam_id:
                    raise ValueError("Question does not belong to the test's exam")
                versions.append(version)
            return versions

        versions = self.versions.select_for_exam(
            payload.exam_id,
            subject_id=payload.subject_id,
            topic_id=payload.topic_id,
            difficulty=payload.difficulty,
            count=payload.count,
        )
        if len(versions) < payload.count:
            raise ValueError(
                f"Only {len(versions)} published questions match; "
                f"{payload.count} requested"
            )
        return versions

    def create_test(self, payload: TestCreate, created_by=None) -> Test:
        self._validate_chain(payload.exam_id, payload.subject_id, payload.topic_id)
        versions = self._resolve_versions(payload)

        test = Test(
            exam_id=payload.exam_id,
            subject_id=payload.subject_id,
            topic_id=payload.topic_id,
            title=payload.title,
            description=payload.description,
            test_type=payload.test_type,
            duration_minutes=payload.duration_minutes,
            marks_per_correct=payload.marks_per_correct,
            negative_marks=payload.negative_marks,
            randomize_questions=payload.randomize_questions,
            randomize_options=payload.randomize_options,
            status="draft",
            created_by=created_by,
        )
        self.db.add(test)
        self.db.flush()
        for index, version in enumerate(versions):
            self.db.add(
                TestQuestion(
                    test_id=test.id,
                    question_version_id=version.id,
                    display_order=index + 1,
                    marks=payload.marks_per_correct,
                )
            )
        self.db.commit()
        return self.tests.get_with_questions(test.id)

    def update_test(self, test_id, payload: TestUpdate) -> Test:
        test = self.tests.get_with_questions(test_id)
        if test is None:
            raise LookupError("Test not found")
        if test.status != "draft":
            raise ValueError("Only draft tests can be edited")
        data = payload.model_dump(exclude_unset=True)
        subject_id = data.get("subject_id", test.subject_id)
        topic_id = data.get("topic_id", test.topic_id)
        if "subject_id" in data or "topic_id" in data:
            self._validate_chain(test.exam_id, subject_id, topic_id)
        if "test_type" in data:
            from app.schemas.assessment import TEST_TYPES

            if data["test_type"] not in TEST_TYPES:
                raise ValueError("Invalid test_type")
        for field, value in data.items():
            setattr(test, field, value)
        self.db.commit()
        return self.tests.get_with_questions(test_id)

    def publish_test(self, test_id) -> Test:
        test = self.tests.get_with_questions(test_id)
        if test is None:
            raise LookupError("Test not found")
        if not test.questions:
            raise ValueError("A test needs at least one question before publishing")
        test.status = "published"
        self.db.commit()
        return test

    def retire_test(self, test_id) -> Test:
        test = self.tests.get(test_id)
        if test is None:
            raise LookupError("Test not found")
        test.status = "retired"
        self.db.commit()
        return self.tests.get_with_questions(test_id)

    def list_tests(
        self,
        *,
        exam_id=None,
        status=None,
        published_only=False,
        skip=0,
        limit=100,
    ):
        return self.tests.list_filtered(
            exam_id=exam_id,
            status=status,
            published_only=published_only,
            active_only=published_only,
            skip=skip,
            limit=limit,
        )

    def count_tests(self, *, exam_id=None, status=None, published_only=False) -> int:
        return self.tests.count_filtered(
            exam_id=exam_id,
            status=status,
            published_only=published_only,
            active_only=published_only,
        )

    def get_test(self, test_id, *, published_only=False) -> Test:
        test = self.tests.get_with_questions(test_id)
        if test is None:
            raise LookupError("Test not found")
        if published_only and (test.status != "published" or not test.is_active):
            raise LookupError("Test not found")
        return test

    # ---------- attempts ----------
    def start_attempt(self, test_id, user) -> AttemptOut:
        test = self.get_test(test_id, published_only=True)
        existing = self.attempts.get_active(user.id, test.id)
        if existing is not None:
            raise ValueError("An attempt is already in progress for this test")

        question_ids = [str(item.question_version_id) for item in test.questions]
        if test.randomize_questions:
            random.shuffle(question_ids)
        option_orders = {}
        for item in test.questions:
            option_ids = [option.option_id for option in item.version.options]
            if test.randomize_options:
                random.shuffle(option_ids)
            option_orders[str(item.question_version_id)] = option_ids

        now = _utcnow()
        attempt = TestAttempt(
            test_id=test.id,
            student_id=user.id,
            status="in_progress",
            started_at=now,
            expires_at=now + timedelta(minutes=test.duration_minutes),
            question_order=json.dumps(question_ids),
            option_orders=json.dumps(option_orders),
            time_limit_enforced=True,
        )
        self.db.add(attempt)
        self.db.commit()
        return self._to_attempt_out(self.attempts.get_with_answers(attempt.id))

    def _get_attempt(self, attempt_id, user, admin: bool) -> TestAttempt:
        attempt = self.attempts.get_with_answers(attempt_id)
        if attempt is None or (not admin and attempt.student_id != user.id):
            raise LookupError("Attempt not found")
        return attempt

    def _finalize(self, attempt: TestAttempt, status: str) -> TestResult:
        now = _utcnow()
        expires = _aware(attempt.expires_at) or now
        attempt.status = status
        attempt.submitted_at = expires if status == "expired" else now
        result = self._compute_result(attempt)
        self.db.add(result)
        self.db.commit()
        try:
            from app.services.gamification_service import GamificationService

            GamificationService(self.db).record_result(result)
        except Exception as exc:  # never fail a submission because of gamification
            self.db.rollback()
            logger.warning("gamification_award_failed", error=str(exc))
        return result

    def _ensure_live(self, attempt: TestAttempt) -> None:
        if attempt.status != "in_progress":
            raise ValueError("Attempt is already submitted")
        expires = _aware(attempt.expires_at)
        if expires is not None and _utcnow() >= expires:
            self._finalize(attempt, "expired")
            raise ValueError("Time limit exceeded; the attempt was auto-submitted")

    def get_attempt(self, attempt_id, user, admin: bool = False) -> AttemptOut:
        attempt = self._get_attempt(attempt_id, user, admin)
        if attempt.status == "in_progress":
            expires = _aware(attempt.expires_at)
            if expires is not None and _utcnow() >= expires:
                self._finalize(attempt, "expired")
                attempt = self.attempts.get_with_answers(attempt_id)
        return self._to_attempt_out(attempt)

    def _version_ids(self, attempt: TestAttempt) -> set:
        return {str(value) for value in self._attempt_question_ids(attempt)}

    def _get_test_question(self, attempt: TestAttempt, version_id) -> TestQuestion:
        for item in attempt.test.questions:
            if item.question_version_id == version_id:
                return item
        raise LookupError("Question is not part of this attempt")

    def save_answer(
        self, attempt_id, payload: AnswerSaveIn, user, admin: bool = False
    ) -> AnswerOut:
        attempt = self._get_attempt(attempt_id, user, admin)
        self._ensure_live(attempt)
        item = self._get_test_question(attempt, payload.question_version_id)
        valid_ids = {option.option_id for option in item.version.options}
        selected = []
        for option_id in payload.selected_option_ids:
            if option_id not in valid_ids:
                raise ValueError(f"Unknown option {option_id!r}")
            if option_id not in selected:
                selected.append(option_id)

        answer = self.answers.get_for_attempt(attempt.id, item.question_version_id)
        now = _utcnow()
        if answer is None:
            answer = StudentAnswer(
                attempt_id=attempt.id,
                question_version_id=item.question_version_id,
            )
            self.db.add(answer)
        answer.selected_option_ids = json.dumps(selected)
        answer.answered_at = now if selected else None
        answer.time_spent_seconds = min(
            86400, (answer.time_spent_seconds or 0) + payload.time_spent_seconds
        )
        if payload.is_marked_for_review is not None:
            answer.is_marked_for_review = payload.is_marked_for_review
        attempt.last_saved_at = now
        self.db.commit()
        return AnswerOut(
            question_version_id=answer.question_version_id,
            selected_option_ids=_json_list(answer.selected_option_ids),
            is_marked_for_review=answer.is_marked_for_review,
            answered_at=answer.answered_at,
            time_spent_seconds=answer.time_spent_seconds,
        )

    def set_review_flag(
        self, attempt_id, payload, user, admin: bool = False
    ) -> AnswerOut:
        attempt = self._get_attempt(attempt_id, user, admin)
        self._ensure_live(attempt)
        item = self._get_test_question(attempt, payload.question_version_id)
        answer = self.answers.get_for_attempt(attempt.id, item.question_version_id)
        if answer is None:
            answer = StudentAnswer(
                attempt_id=attempt.id,
                question_version_id=item.question_version_id,
                selected_option_ids="[]",
            )
            self.db.add(answer)
        answer.is_marked_for_review = payload.is_marked_for_review
        self.db.commit()
        return AnswerOut(
            question_version_id=answer.question_version_id,
            selected_option_ids=_json_list(answer.selected_option_ids),
            is_marked_for_review=answer.is_marked_for_review,
            answered_at=answer.answered_at,
            time_spent_seconds=answer.time_spent_seconds,
        )

    def get_attempt_result(self, attempt_id, user, admin: bool = False) -> ResultOut:
        attempt = self._get_attempt(attempt_id, user, admin)
        if attempt.result is None:
            raise LookupError("Result not found")
        return self.to_result_out(attempt.result)

    def submit_attempt(self, attempt_id, user, admin: bool = False) -> ResultOut:
        attempt = self._get_attempt(attempt_id, user, admin)
        if attempt.result is not None:
            return self.to_result_out(attempt.result)
        if attempt.status != "in_progress":
            raise ValueError("Attempt is not in progress")
        expires = _aware(attempt.expires_at)
        status = "expired" if expires and _utcnow() >= expires else "submitted"
        result = self._finalize(attempt, status)
        return self.to_result_out(result)

    def _compute_result(self, attempt: TestAttempt) -> TestResult:
        test = attempt.test
        answers = self._answer_map(attempt)
        correct_count = incorrect_count = unanswered = 0
        marks = 0.0
        total = 0.0
        answered_times = []
        for item in test.questions:
            total += item.marks
            version = item.version
            correct_ids = {option.option_id for option in version.options if option.is_correct}
            answer = answers.get(item.question_version_id)
            selected = _json_list(answer.selected_option_ids) if answer else []
            if answer and selected:
                answered_times.append(answer.time_spent_seconds or 0)
            if not selected:
                unanswered += 1
            elif set(selected) == correct_ids:
                correct_count += 1
                marks += item.marks
            else:
                incorrect_count += 1
                marks -= test.negative_marks
        answered = correct_count + incorrect_count
        result = TestResult(
            attempt_id=attempt.id,
            total_marks=round(total, 2),
            marks_obtained=round(marks, 2),
            accuracy=round(correct_count / answered * 100, 2) if answered else 0.0,
            correct_count=correct_count,
            incorrect_count=incorrect_count,
            unanswered_count=unanswered,
            avg_response_time_seconds=(
                round(sum(answered_times) / len(answered_times), 1)
                if answered_times
                else 0.0
            ),
        )
        return result

    # ---------- results ----------
    def list_results(self, *, student_id=None, skip=0, limit=100):
        return self.results.list_filtered(student_id=student_id, skip=skip, limit=limit)

    def count_results(self, *, student_id=None) -> int:
        return self.results.count_filtered(student_id=student_id)

    def _get_result(self, result_id, user, admin: bool) -> TestResult:
        result = self.results.get_detail(result_id)
        if result is None:
            raise LookupError("Result not found")
        attempt = result.attempt
        if not admin and attempt.student_id != user.id:
            raise LookupError("Result not found")
        return result

    def get_result(self, result_id, user, admin: bool = False) -> ResultOut:
        return self.to_result_out(self._get_result(result_id, user, admin))

    def _result_questions(self, result: TestResult) -> list[ResultQuestionOut]:
        attempt = result.attempt
        test = attempt.test
        answers = self._answer_map(attempt)
        order = self._attempt_question_ids(attempt)
        by_version = {str(item.question_version_id): item for item in test.questions}
        questions = []
        for index, version_id in enumerate(order):
            item = by_version.get(version_id)
            if item is None:
                continue
            version = item.version
            correct_ids = [o.option_id for o in version.options if o.is_correct]
            answer = answers.get(version.id)
            selected = _json_list(answer.selected_option_ids) if answer else []
            is_correct = None
            marks_awarded = 0.0
            if selected:
                is_correct = set(selected) == set(correct_ids)
                marks_awarded = item.marks if is_correct else -test.negative_marks
            questions.append(
                ResultQuestionOut(
                    question_version_id=version.id,
                    display_order=index + 1,
                    question_text=version.question_text,
                    question_type=version.question.question_type,
                    difficulty=version.difficulty,
                    subject_id=version.question.subject_id,
                    topic_id=version.question.topic_id,
                    options=[
                        {
                            "option_id": option.option_id,
                            "option_text": option.option_text,
                            "is_correct": option.is_correct,
                        }
                        for option in version.options
                    ],
                    selected_option_ids=selected,
                    correct_option_ids=correct_ids,
                    is_correct=is_correct,
                    marks_awarded=round(marks_awarded, 2),
                    explanation=version.explanation,
                    time_spent_seconds=answer.time_spent_seconds if answer else 0,
                )
            )
        return questions

    def get_result_detail(self, result_id, user, admin: bool = False) -> ResultDetailOut:
        result = self._get_result(result_id, user, admin)
        base = self.to_result_out(result)
        return ResultDetailOut(
            **base.model_dump(), questions=self._result_questions(result)
        )

    def get_result_analytics(
        self, result_id, user, admin: bool = False
    ) -> ResultAnalyticsOut:
        result = self._get_result(result_id, user, admin)
        questions = self._result_questions(result)

        subject_names = {}
        topic_names = {}

        def bucket(store, key, name):
            entry = store.setdefault(
                key, {"name": name, "total": 0, "correct": 0, "incorrect": 0,
                      "unanswered": 0, "marks": 0.0}
            )
            entry["total"] += 1
            if question.is_correct is None:
                entry["unanswered"] += 1
            elif question.is_correct:
                entry["correct"] += 1
            else:
                entry["incorrect"] += 1
            entry["marks"] += question.marks_awarded

        by_subject = {}
        by_topic = {}
        by_difficulty = {}
        for question in questions:
            if question.subject_id not in subject_names:
                subject = self.subjects.get(question.subject_id)
                subject_names[question.subject_id] = subject.name if subject else "Unknown"
            bucket(by_subject, question.subject_id, subject_names[question.subject_id])
            if question.topic_id is None:
                topic_key, topic_name = "none", "Unassigned"
            else:
                if question.topic_id not in topic_names:
                    topic = self.topics.get(question.topic_id)
                    topic_names[question.topic_id] = topic.name if topic else "Unknown"
                topic_key = question.topic_id
                topic_name = topic_names[question.topic_id]
            bucket(by_topic, topic_key, topic_name)
            bucket(by_difficulty, question.difficulty, question.difficulty.title())

        def to_items(store) -> list[AnalyticsItem]:
            items = []
            for entry in store.values():
                answered = entry["correct"] + entry["incorrect"]
                items.append(
                    AnalyticsItem(
                        name=entry["name"],
                        total=entry["total"],
                        correct=entry["correct"],
                        incorrect=entry["incorrect"],
                        unanswered=entry["unanswered"],
                        accuracy=(
                            round(entry["correct"] / answered * 100, 2)
                            if answered
                            else 0.0
                        ),
                        marks_obtained=round(entry["marks"], 2),
                    )
                )
            return sorted(items, key=lambda item: (-item.total, item.name))

        return ResultAnalyticsOut(
            result_id=result.id,
            attempt_id=result.attempt_id,
            by_subject=to_items(by_subject),
            by_topic=to_items(by_topic),
            by_difficulty=to_items(by_difficulty),
        )
