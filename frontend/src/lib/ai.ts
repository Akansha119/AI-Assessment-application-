export interface Citation {
  source_id: string;
  source_title: string;
  chunk_id: string;
  excerpt: string;
}

export interface AIChatResponse {
  conversation_id: string;
  reply: string;
  citations: Citation[];
  provider: string;
  model: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  created_at: string;
  last_message_at?: string | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations: Citation[];
  created_at: string;
}

export interface ConversationDetail extends ConversationSummary {
  messages: ChatMessage[];
}

export interface GeneratedOption {
  option_id: string;
  option_text: string;
  is_correct: boolean;
  display_order: number;
}

export interface GeneratedVersion {
  id: string;
  question_text: string;
  explanation?: string | null;
  difficulty: string;
  approval_status: string;
  options: GeneratedOption[];
  sources: {
    id: string;
    source_id: string;
    source_chunk_id?: string | null;
    excerpt?: string | null;
  }[];
}

export interface GeneratedQuestion {
  id: string;
  status: string;
  category: string;
  current_version?: GeneratedVersion | null;
}

export interface GenerationJob {
  id: string;
  exam_id: string;
  subject_id: string;
  topic_id?: string | null;
  status: string;
  provider: string;
  model: string;
  difficulty: string;
  count_requested: number;
  count_generated: number;
  instructions?: string | null;
  question_ids: string[];
  error?: string | null;
  created_at: string;
  completed_at?: string | null;
  questions: GeneratedQuestion[];
}

export interface AIUsage {
  generation_jobs: number;
  jobs_completed: number;
  jobs_failed: number;
  drafts_generated: number;
  conversations: number;
  messages: number;
}
