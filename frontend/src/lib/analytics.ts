export interface AnalyticsItem {
  name: string;
  total: number;
  correct: number;
  incorrect: number;
  unanswered: number;
  accuracy: number;
  marks_obtained: number;
}

export interface TrendPoint {
  result_id: string;
  attempt_id: string;
  test_id: string;
  test_title: string;
  exam_name?: string | null;
  student_name?: string | null;
  submitted_at?: string | null;
  marks_obtained: number;
  total_marks: number;
  marks_percentage: number;
  accuracy: number;
  correct_count: number;
  incorrect_count: number;
  unanswered_count: number;
  time_taken_seconds: number;
  avg_response_time_seconds: number;
}

export interface ExamAnalytics {
  exam_id?: string | null;
  name: string;
  tests: number;
  results: number;
  marks_obtained: number;
  total_marks: number;
  marks_percentage: number;
  accuracy: number;
}

export interface StudentAnalytics {
  student_id: string;
  tests_taken: number;
  total_marks: number;
  marks_obtained: number;
  marks_percentage: number;
  accuracy: number;
  correct_count: number;
  incorrect_count: number;
  unanswered_count: number;
  total_time_seconds: number;
  avg_response_time_seconds: number;
  repeated_mistakes: number;
  strongest_topic?: string | null;
  weakest_topic?: string | null;
  by_subject: AnalyticsItem[];
  by_topic: AnalyticsItem[];
  by_difficulty: AnalyticsItem[];
  by_exam: ExamAnalytics[];
  trend: TrendPoint[];
}

export interface AdminAnalytics {
  students: number;
  tests: number;
  attempts: number;
  results: number;
  average_marks_percentage: number;
  average_accuracy: number;
  average_time_seconds: number;
  by_exam: ExamAnalytics[];
  recent_results: TrendPoint[];
}
