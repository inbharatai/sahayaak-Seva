import type { AudioCaptureDiagnostics } from './audioDiagnostics';
export type { AudioCaptureDiagnostics, AudioTrackSettingsSnapshot } from './audioDiagnostics';

// Shared TypeScript types for the application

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

export interface SentimentTrendPoint {
  date: string;
  positive: number;
  negative: number;
  neutral: number;
  mixed: number;
}

export interface SurveySentimentAnalytics {
  total: number;
  source_counts: {
    survey: number;
    feedback: number;
  };
  sentiment_counts: {
    positive: number;
    negative: number;
    neutral: number;
    mixed: number;
  };
  percentages: {
    positive: number;
    negative: number;
    neutral: number;
    mixed: number;
  };
  trend: SentimentTrendPoint[];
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
  notified: number;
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

export interface Alert {
  type: string;
  severity: string;
  patient_id: number;
  patient_name: string;
  patient_type: string;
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
  requires_review?: boolean;
  review_reasons?: string[];
  patient_id?: number | null;
  visit_id?: number | null;
  media_kind?: string | null;
  source_type?: string | null;
  review_status?: string | null;
  doctor_name?: string | null;
  doctor_registration?: string | null;
  doctor_notes?: string | null;
  reviewed_at?: string | null;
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
  raw_transcript?: string;
  normalized_transcript?: string;
  requested_language?: string;
  translation_applied?: boolean;
  warnings?: string[];
  audio_diagnostics?: AudioCaptureDiagnostics;
  trace_id?: string;
  requires_review?: boolean;
  save_allowed?: boolean;
  save_blocked_reason?: string;
}

export interface PendingAlert {
  id: number;
  type: 'reminder' | 'task';
  title: string;
  description: string | null;
  due: string;
  priority?: string;
}

// --- Long-form Transcription ---
export interface TranscriptSegment {
  speaker: string;
  text: string;
  start: number | null;
  end: number | null;
}

export interface TranscribeLongResult {
  job_id: string;
  transcript: string;
  raw_transcript?: string;
  normalized_transcript?: string;
  segments: TranscriptSegment[];
  detected_language: string;
  requested_language?: string;
  engine: string;
  status: string;
  translation_applied?: boolean;
  warnings?: string[];
  requires_review?: boolean;
  audio_diagnostics?: AudioCaptureDiagnostics;
  trace_id?: string;
}

// --- Structured Extraction ---
export type ExtractionMode = 'survey' | 'feedback' | 'prescription' | 'patient_form';

export interface ExtractResult {
  extracted_data: Record<string, unknown>;
  workflow_type: ExtractionMode;
  confidence: string;
  editable: boolean;
  validation_issues?: string[];
  requires_review?: boolean;
  trace_id?: string;
}

// --- Prescription Draft ---
export interface PrescriptionMedication {
  name: string | null;
  dosage: string | null;
  frequency: string | null;
  duration: string | null;
  route: string;
  instructions: string | null;
  confidence?: string;
}

export interface VitalSigns {
  bp: string | null;
  pulse: string | null;
  temperature: string | null;
  spo2: string | null;
  weight: string | null;
  height: string | null;
  blood_sugar: string | null;
}

export interface PrescriptionDraft {
  patient_name: string | null;
  patient_age: string | null;
  patient_gender: string | null;
  vital_signs?: VitalSigns;
  chief_complaints: string[];
  history_of_present_illness: string | null;
  past_medical_history?: string | null;
  family_history?: string | null;
  allergy_history?: string | null;
  examination_findings: string[];
  diagnosis: string | null;
  differential_diagnosis: string[];
  medications: PrescriptionMedication[];
  investigations_ordered: string[];
  advice: string[];
  follow_up: string | null;
  referral: string | null;
  red_flags: string[];
  urgency?: 'routine' | 'soon' | 'urgent' | 'emergency';
  languages_detected?: string[];
  summary: string | null;
  disclaimer: string;
  historical_comparison?: HistoricalComparison;
}

// --- Feedback Result ---
export interface FeedbackPoint {
  topic: string | null;
  sentiment: 'positive' | 'negative' | 'neutral';
  detail: string | null;
  importance?: 'high' | 'medium' | 'low';
}

export interface FeedbackResult {
  respondent_name: string | null;
  facility_or_service: string | null;
  facility_type?: string | null;
  date_of_service: string | null;
  overall_sentiment: string;
  sentiment_score: number;
  feedback_points: FeedbackPoint[];
  complaints: string[];
  compliments: string[];
  suggestions: string[];
  service_gaps?: string[];
  urgency: string;
  requires_escalation: boolean;
  escalation_reason: string | null;
  languages_detected?: string[];
  summary: string | null;
  impact_stories?: string[];
  impact_score?: number;
}

// --- Survey Result ---
export interface SurveyQA {
  question: string;
  answer: string;
}

export interface NutritionIndicators {
  immunization_status: string | null;
  breastfeeding: string | null;
  muac: string | null;
  weight: string | null;
  height: string | null;
}

export interface WashIndicators {
  water_source: string | null;
  sanitation_type: string | null;
  handwashing_practice: string | null;
  cooking_fuel?: string | null;
}

export interface SurveyResult {
  respondent_name: string | null;
  respondent_age: string | null;
  respondent_gender: string | null;
  location: string | null;
  household_size: number | null;
  questions_and_answers: SurveyQA[];
  key_findings: string[];
  health_concerns: string[];
  nutrition_indicators?: NutritionIndicators;
  wash_indicators?: WashIndicators;
  socioeconomic_indicators: Record<string, unknown>;
  government_schemes?: string[];
  follow_up_needed: boolean;
  follow_up_reason: string | null;
  urgency?: 'low' | 'medium' | 'high';
  languages_detected?: string[];
  summary: string | null;
}

// --- Field Survey Response ---
export interface FieldSurveyData {
  response_id: string;
  date_time: string;
  rha_email?: string | null;
  rha_name?: string | null;
  branch_name?: string | null;
  geo_location?: string | null;
  village_name?: string | null;
  household_number?: string | null;
  patient_name?: string | null;
  patient_gender?: string | null;
  patient_age?: number | null;
  patient_mobile_number?: string | null;
  present_absent?: string | null;
  under_treatment?: string | null;
  aware_of_rhcf?: string | null;
  patient_illness?: string | null;
  eye_test?: string | null;
  bp_reading?: string | null;
  sugar_test?: string | null;
  proposed_visit_date?: string | null;
  transcript?: string | null;
}

export interface FieldSurveyResponse extends FieldSurveyData {
  id: number;
  created_at: string;
}

// --- Daily Summary ---
export interface DailySummaryStats {
  visits: number;
  surveys: number;
  reports: number;
  children_total: number;
  mothers_total: number;
  high_risk_mothers: number;
}

export interface DailySummary {
  date: string;
  households_visited: number;
  villages_covered: string[];
  health_trends: string[];
  sentiment_overview: string | null;
  high_priority_cases: string[];
  impact_stories: string[];
  recommended_followups: string[];
  narrative: string;
  stats?: DailySummaryStats;
  generated: boolean;
}

// --- Historical Comparison (B3) ---
export interface HistoricalComparison {
  anomalies: string[];
  improvements: string[];
  concerns: string[];
}

// --- Unified Patients ---
export type PatientType = 'child' | 'mother' | 'adult' | 'elderly';

export interface Patient {
  id: number;
  type: PatientType;
  name: string;
  age: number | null;
  age_months: number | null;
  gender: string | null;
  phone: string | null;
  address: string | null;
  guardian_name: string | null;
  guardian_phone: string | null;
  weight: number | null;
  height: number | null;
  classification: string | null;
  due_date: string | null;
  last_visit: string | null;
  risk_level: string | null;
  num_children: number | null;
  health_notes: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface PatientFormData {
  type: PatientType;
  name: string;
  age: number | null;
  age_months: number | null;
  gender: string | null;
  phone: string | null;
  address: string | null;
  guardian_name: string | null;
  guardian_phone: string | null;
  weight: number | null;
  height: number | null;
  due_date: string | null;
  last_visit: string | null;
  risk_level: string | null;
  num_children: number | null;
  health_notes: string | null;
  notes: string | null;
}

export interface Prescription {
  id: number;
  patient_id: number;
  draft_json: string;
  screening_json: string | null;
  verified: number;
  doctor_name: string | null;
  doctor_registration: string | null;
  verified_at: string | null;
  created_at: string;
}

export interface PatientStats {
  total: number;
  by_type: Record<string, number>;
  children_severe_underweight: number;
  mothers_high_risk: number;
  mothers_near_delivery_30d: number;
}

export interface PatientAlert {
  type: string;
  severity: string;
  patient_id: number;
  patient_name: string;
  patient_type: string;
  message: string;
}

// Patient Encounters (field visit records linked to a patient)
export interface PatientEncounter {
  id: number;
  patient_id: number;
  worker_name: string | null;
  worker_email: string | null;
  branch_name: string | null;
  geo_location: string | null;
  village_name: string | null;
  household_number: string | null;
  present_absent: 'Present' | 'Absent' | null;
  under_treatment: 'RHCF' | 'Others' | 'No' | null;
  aware_of_rhcf: 'Y' | 'N' | null;
  patient_illness: string | null;
  eye_test: 'Y' | 'N' | null;
  bp_reading: string | null;
  sugar_test: string | null;
  proposed_visit_date: string | null;
  transcript: string | null;
  source: string | null;
  created_at: string | null;
}

export interface EncounterFormData {
  worker_name?: string;
  worker_email?: string;
  branch_name?: string;
  geo_location?: string;
  village_name?: string;
  household_number?: string;
  present_absent?: 'Present' | 'Absent';
  under_treatment?: 'RHCF' | 'Others' | 'No';
  aware_of_rhcf?: 'Y' | 'N';
  patient_illness?: string;
  eye_test?: 'Y' | 'N';
  bp_reading?: string;
  sugar_test?: string;
  proposed_visit_date?: string;
  transcript?: string;
  source?: string;
}

export interface PatientWithEncounterFormData extends PatientFormData {
  // Encounter fields
  worker_name?: string;
  worker_email?: string;
  branch_name?: string;
  geo_location?: string;
  village_name?: string;
  household_number?: string;
  present_absent?: 'Present' | 'Absent';
  under_treatment?: 'RHCF' | 'Others' | 'No';
  aware_of_rhcf?: 'Y' | 'N';
  patient_illness?: string;
  eye_test?: 'Y' | 'N';
  bp_reading?: string;
  sugar_test?: string;
  proposed_visit_date?: string;
  transcript?: string;
}

// Analytics types
export interface AnalyticsDashboard {
  kpis: {
    total_patients: number;
    new_patients_today: number;
    field_visits_today: number;
    high_risk_cases: number;
    followups_due: number;
    documents_scanned: number;
    prescriptions_created: number;
    total_encounters: number;
  };
  patients_by_type: { type: string; count: number }[];
  visits_trend: { date: string; count: number }[];
  risk_distribution: { risk_level: string; type: string; count: number }[];
  vitals_summary: {
    bp_total: number;
    bp_abnormal: number;
    sugar_total: number;
    sugar_abnormal: number;
    eye_test_done: number;
    under_treatment: number;
  };
  village_coverage: { village_name: string; visits: number; unique_patients: number }[];
  followups: {
    total: number;
    completed: number;
    overdue: number;
    upcoming_7d: number;
  };
  documents: {
    by_kind: { kind: string; count: number }[];
    pending_review: number;
  };
  recent_activity: { action: string; entity_id: number; detail: string; created_at: string }[];
}

export interface PatientTrendPoint {
  date: string;
  type: string;
  count: number;
}

export interface AnalyticsVitals {
  bp_readings: { bp_reading: string; count: number }[];
  sugar_readings: { sugar_test: string; count: number }[];
  illness_counts: { patient_illness: string; count: number }[];
}

export interface WorkerPerformance {
  worker_name: string;
  total_encounters: number;
  unique_patients: number;
  villages_covered: number;
}
