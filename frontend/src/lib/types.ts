// Shared TypeScript types for the application

export interface Child {
  id: number;
  name: string;
  age_months: number;
  weight: number;
  height: number;
  gender: string;
  guardian_name: string | null;
  guardian_phone: string | null;
  classification: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChildFormData {
  name: string;
  age_months: number;
  weight: number;
  height: number;
  gender: string;
  guardian_name: string | null;
  guardian_phone: string | null;
  notes: string | null;
}

export interface Mother {
  id: number;
  name: string;
  age: number | null;
  phone: string | null;
  address: string | null;
  due_date: string | null;
  last_visit: string | null;
  health_notes: string | null;
  risk_level: string | null;
  num_children: number | null;
  created_at: string;
  updated_at: string;
}

export interface MotherFormData {
  name: string;
  age: number | null;
  phone: string | null;
  address: string | null;
  due_date: string | null;
  last_visit: string | null;
  health_notes: string | null;
  risk_level: string;
  num_children: number;
}

export interface Visit {
  id: number;
  visit_type: string;
  mother_id: number | null;
  child_id: number | null;
  visit_date: string;
  notes: string | null;
  worker_name: string | null;
  location: string | null;
  created_at: string;
}

export interface Report {
  id: number;
  report_type: string;
  title: string;
  content: string | null;
  children_count: number;
  mothers_count: number;
  visits_count: number;
  worker_name: string | null;
  report_date: string;
  created_at: string;
}

export interface Note {
  id: number;
  title: string;
  content: string;
  category: string | null;
  tags: string | null;
  created_at: string;
  updated_at: string;
}

export interface Reminder {
  id: number;
  title: string;
  description: string | null;
  due_date: string;
  is_completed: number;
  category: string | null;
  created_at: string;
}

export interface DashboardStats {
  children_count: number;
  mothers_count: number;
  visits_count: number;
  reports_count: number;
  documents_count: number;
  notes_count: number;
  recent_visits: Visit[];
}

export interface ChildStats {
  total: number;
  normal: number;
  moderate_underweight: number;
  severe_underweight: number;
}

export interface Alert {
  type: string;
  severity: string;
  mother_id: number;
  mother_name: string;
  message: string;
}

export interface GrowthResult {
  classification: string;
  weight: number;
  median_weight: number;
  weight_ratio: number;
  advice: string;
  age_months: number;
  height: number;
}

export interface ScreeningResult {
  risk_level?: string;
  summary?: string;
  possible_observations?: string[];
  immediate_actions?: string[];
  doctor_referral_recommended?: boolean;
  red_flags?: string[];
  limitations?: string;
  disclaimer?: string;
  raw?: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

export interface Document {
  id: number;
  filename: string;
  file_type: string | null;
  extracted_text: string | null;
  category: string | null;
  created_at: string;
  download_url?: string | null;
  ai_analysis?: string | null;
}

export interface NewsCardData {
  id: string;
  title_original: string;
  snippet_original: string;
  source_name: string;
  source_url: string;
  source_type: string;
  state_relevance: string;
  category: string;
  published_at: string;
  is_translated_summary: boolean;
  official_score: number;
  trust_score: number;
  badges: string[];
  image_url?: string | null;
}

export interface FeedMeta {
  lang: string;
  state: string;
  category: string;
  tab: string;
  total: number;
  fallback_used: boolean;
  fallback_note: string | null;
  cached: boolean;
}

export interface Memory {
  id: number;
  key: string;
  value: string;
  category: string | null;
  created_at: string;
  updated_at: string;
}

export interface QuickGuide {
  title: string;
  protein_foods?: string[];
  iron_foods?: string[];
  vitamin_c_foods?: string[];
  vegetarian_alternatives?: string[];
  meal_schedule?: string;
  avoid?: string[];
}

export interface Task {
  id: number;
  title: string;
  description: string;
  due_at: string;
  priority: 'low' | 'medium' | 'high';
  status: 'active' | 'completed';
  notified: number;
  created_at: string;
  updated_at: string;
}

export interface EmailItem {
  uid: string;
  subject: string;
  from_addr: string;
  date: string;
  preview: string;
  is_read: boolean;
}

export interface EmailSummary {
  summary: string;
  email_count: number;
  language: string;
}

export interface EmailFull {
  uid: string;
  subject: string;
  from_addr: string;
  to_addr: string;
  date: string;
  body: string;
  message_id: string;
}

export interface EmailComposeResult {
  subject: string;
  body: string;
}

export interface ConversationResult {
  transcript: string;
  detected_language: string;
  detected_language_name: string;
  summary: string;
  report_id: number | null;
  engine: string;
}

export interface PendingAlert {
  id: number;
  type: 'reminder' | 'task';
  title: string;
  description: string | null;
  due: string;
  priority?: string;
}
