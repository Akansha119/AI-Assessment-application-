export interface Badge {
  id: string;
  code: string;
  name: string;
  description: string;
  icon: string;
  category: string;
  criteria_type: string;
  threshold: number;
  min_tests: number;
  display_order: number;
  is_active: boolean;
  is_system: boolean;
}

export interface BadgeStatus extends Badge {
  awarded: boolean;
  awarded_at?: string | null;
}

export interface BadgeAward {
  id: string;
  badge: Badge;
  awarded_at: string;
  source_type?: string | null;
  source_id?: string | null;
  detail?: string | null;
}

export interface Streak {
  student_id: string;
  current_streak: number;
  longest_streak: number;
  total_practice_days: number;
  last_practice_date?: string | null;
}

export interface LeaderboardEntry {
  rank: number;
  display_alias: string;
  tests: number;
  marks_percentage: number;
  accuracy: number;
  improvement: number;
  current_streak: number;
}

export interface Leaderboard {
  exam_id?: string | null;
  category: string;
  generated_at: string;
  entries: LeaderboardEntry[];
}

export interface GamificationSummary {
  streak: Streak;
  awards: BadgeAward[];
  badges: BadgeStatus[];
}

export interface RecomputeResult {
  students_processed: number;
  awards_granted: number;
}
