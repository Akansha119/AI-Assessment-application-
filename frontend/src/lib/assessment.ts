export interface TestSummary {
  id: string;
  exam_id: string;
  subject_id: string | null;
  topic_id: string | null;
  title: string;
  description: string | null;
  test_type: string;
  duration_minutes: number;
  marks_per_correct: number;
  negative_marks: number;
  randomize_questions: boolean;
  randomize_options: boolean;
  status: string;
  is_active: boolean;
  question_count: number;
  total_marks: number;
  created_at: string;
}

export interface TestQuestionStaff {
  question_version_id: string;
  question_id: string;
  display_order: number;
  marks: number;
  question_text: string;
  question_type: string;
  difficulty: string;
  explanation: string | null;
  correct_answer: string | null;
  options: { option_id: string; option_text: string; is_correct: boolean }[];
}

export interface TestDetail extends TestSummary {
  questions: TestQuestionStaff[];
}

export interface AttemptQuestion {
  question_version_id: string;
  display_order: number;
  marks: number;
  question_text: string;
  question_type: string;
  difficulty: string;
  options: { option_id: string; option_text: string }[];
  selected_option_ids: string[];
  is_marked_for_review: boolean;
  time_spent_seconds: number;
}

export interface ResultSummary {
  id: string;
  attempt_id: string;
  test_id: string;
  test_title: string;
  status: string;
  total_marks: number;
  marks_obtained: number;
  marks_percentage: number;
  accuracy: number;
  correct_count: number;
  incorrect_count: number;
  unanswered_count: number;
  avg_response_time_seconds: number;
  started_at: string;
  submitted_at: string | null;
  time_taken_seconds: number;
}

export interface Attempt {
  id: string;
  test_id: string;
  test_title: string;
  status: string;
  started_at: string;
  expires_at: string;
  submitted_at: string | null;
  remaining_seconds: number;
  time_limit_enforced: boolean;
  marks_per_correct: number;
  negative_marks: number;
  questions: AttemptQuestion[];
  result: ResultSummary | null;
}

export interface ResultQuestion {
  question_version_id: string;
  display_order: number;
  question_text: string;
  question_type: string;
  difficulty: string;
  subject_id: string;
  topic_id: string | null;
  options: { option_id: string; option_text: string; is_correct: boolean }[];
  selected_option_ids: string[];
  correct_option_ids: string[];
  is_correct: boolean | null;
  marks_awarded: number;
  explanation: string | null;
  time_spent_seconds: number;
}

export interface ResultDetail extends ResultSummary {
  questions: ResultQuestion[];
}

export interface AnalyticsItem {
  name: string;
  total: number;
  correct: number;
  incorrect: number;
  unanswered: number;
  accuracy: number;
  marks_obtained: number;
}

export interface ResultAnalytics {
  result_id: string;
  attempt_id: string;
  by_subject: AnalyticsItem[];
  by_topic: AnalyticsItem[];
  by_difficulty: AnalyticsItem[];
}

export function formatDuration(totalSeconds: number): string {
  const seconds = Math.max(0, Math.floor(totalSeconds));
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  if (h > 0) {
    return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }
  return `${m}:${String(s).padStart(2, "0")}`;
}

export const TEST_TYPE_LABELS: Record<string, string> = {
  topic_wise: "Topic-wise",
  subject_wise: "Subject-wise",
  full_length: "Full-length mock",
  previous_year: "Previous year",
  custom_practice: "Custom practice",
  ai_recommended: "AI recommended",
};
