from pydantic import BaseModel, Field
from typing import Optional, Literal, List
from datetime import date, datetime


# --- Children ---
class ChildCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    age_months: int = Field(..., ge=0, le=72)
    weight: float = Field(..., gt=0, le=50)
    height: float = Field(..., gt=0, le=200)
    gender: Optional[str] = "unknown"
    guardian_name: Optional[str] = Field(None, max_length=200)
    guardian_phone: Optional[str] = Field(None, max_length=15)
    notes: Optional[str] = Field(None, max_length=2000)


class ChildUpdate(BaseModel):
    """Partial update — only sent fields will be changed."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    age_months: Optional[int] = Field(None, ge=0, le=72)
    weight: Optional[float] = Field(None, gt=0, le=50)
    height: Optional[float] = Field(None, gt=0, le=200)
    gender: Optional[str] = None
    guardian_name: Optional[str] = Field(None, max_length=200)
    guardian_phone: Optional[str] = Field(None, max_length=15)
    notes: Optional[str] = Field(None, max_length=2000)


class ChildResponse(BaseModel):
    id: int
    name: str
    age_months: int
    weight: float
    height: float
    gender: str
    guardian_name: Optional[str]
    guardian_phone: Optional[str]
    classification: Optional[str]
    notes: Optional[str]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# --- Mothers ---
class MotherCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    age: Optional[int] = Field(None, ge=14, le=60)
    phone: Optional[str] = Field(None, max_length=15)
    address: Optional[str] = Field(None, max_length=500)
    due_date: Optional[date] = None
    last_visit: Optional[date] = None
    health_notes: Optional[str] = Field(None, max_length=2000)
    risk_level: Optional[str] = Field("normal", pattern="^(normal|moderate|high|critical)$")
    num_children: Optional[int] = Field(0, ge=0, le=20)


class MotherUpdate(BaseModel):
    """Partial update — only sent fields will be changed."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    age: Optional[int] = Field(None, ge=14, le=60)
    phone: Optional[str] = Field(None, max_length=15)
    address: Optional[str] = Field(None, max_length=500)
    due_date: Optional[date] = None
    last_visit: Optional[date] = None
    health_notes: Optional[str] = Field(None, max_length=2000)
    risk_level: Optional[str] = Field(None, pattern="^(normal|moderate|high|critical)$")
    num_children: Optional[int] = Field(None, ge=0, le=20)


class MotherResponse(BaseModel):
    id: int
    name: str
    age: Optional[int]
    phone: Optional[str]
    address: Optional[str]
    due_date: Optional[date] = None
    last_visit: Optional[date] = None
    health_notes: Optional[str]
    risk_level: Optional[str]
    num_children: Optional[int]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# --- Visits ---
class VisitCreate(BaseModel):
    visit_type: str = Field(..., min_length=1)
    mother_id: Optional[int] = None
    child_id: Optional[int] = None
    visit_date: date
    notes: Optional[str] = None
    worker_name: Optional[str] = None
    location: Optional[str] = None


class VisitResponse(BaseModel):
    id: int
    visit_type: str
    mother_id: Optional[int]
    child_id: Optional[int]
    visit_date: date
    notes: Optional[str]
    worker_name: Optional[str]
    location: Optional[str]
    created_at: Optional[datetime] = None


# --- Notes ---
class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    content: str = Field(..., min_length=1, max_length=10000)
    category: Optional[str] = "general"
    tags: Optional[str] = Field(None, max_length=500)


class NoteResponse(BaseModel):
    id: int
    title: str
    content: str
    category: Optional[str]
    tags: Optional[str]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# --- Documents ---
class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: Optional[str]
    extracted_text: Optional[str]
    category: Optional[str]
    download_url: Optional[str] = None
    ai_analysis: Optional[str] = None
    requires_review: bool = False
    review_reasons: List[str] = []
    patient_id: Optional[int] = None
    visit_id: Optional[int] = None
    media_kind: Optional[str] = None
    source_type: Optional[str] = None
    review_status: Optional[str] = None
    doctor_name: Optional[str] = None
    doctor_registration: Optional[str] = None
    doctor_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    related_mother_id: Optional[int]
    related_child_id: Optional[int]
    created_at: Optional[datetime] = None


class DocumentAnalysisUpdate(BaseModel):
    analysis: dict = Field(default_factory=dict)
    reviewed: bool = True
    edited_fields: List[str] = Field(default_factory=list)


class DocumentReviewUpdate(BaseModel):
    doctor_name: str = Field(..., min_length=1, max_length=200)
    doctor_registration: str = Field(..., min_length=1, max_length=100)
    doctor_notes: Optional[str] = Field(None, max_length=4000)


# --- Reminders ---
class ReminderCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = None
    due_date: datetime
    category: Optional[str] = "general"


class ReminderResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    due_date: datetime
    is_completed: int
    notified: int
    category: Optional[str]
    created_at: Optional[datetime] = None


# --- Chat ---
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    context: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    tokens_used: Optional[int] = None


# --- Translation ---
class TranslationRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    source_lang: Optional[str] = "auto"
    target_lang: str = "en"
    quality_mode: Optional[str] = Field(default="natural", pattern="^(literal|natural|formal)$")


class TranslationResponse(BaseModel):
    translated_text: str
    source_lang: str
    target_lang: str
    quality_mode: Optional[str] = "natural"


# --- Memory ---
class MemoryCreate(BaseModel):
    key: str = Field(..., min_length=1, max_length=200)
    value: str = Field(..., min_length=1)
    category: Optional[str] = "general"


class MemoryResponse(BaseModel):
    id: int
    key: str
    value: str
    category: Optional[str]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# --- Reports ---
class ReportCreate(BaseModel):
    report_type: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1, max_length=300)
    content: Optional[str] = None
    children_count: Optional[int] = 0
    mothers_count: Optional[int] = 0
    visits_count: Optional[int] = 0
    worker_name: Optional[str] = None
    report_date: date


class ReportResponse(BaseModel):
    id: int
    report_type: str
    title: str
    content: Optional[str]
    children_count: Optional[int]
    mothers_count: Optional[int]
    visits_count: Optional[int]
    worker_name: Optional[str]
    report_date: date
    created_at: Optional[datetime] = None


# --- Nutrition ---
class NutritionRequest(BaseModel):
    category: str = Field(..., pattern="^(infant|toddler|pregnant|lactating)$")
    vegetarian: Optional[bool] = False
    language: Optional[str] = "en"


# --- Growth ---
class GrowthInput(BaseModel):
    age_months: int = Field(..., ge=0, le=72)
    weight: float = Field(..., gt=0, le=50)
    height: float = Field(..., gt=0, le=200)
    gender: Optional[str] = "unknown"


# --- Tasks ---
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = Field("", max_length=5000)
    due_at: datetime
    priority: Literal["low", "medium", "high"] = "medium"


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    description: Optional[str] = Field(None, max_length=5000)
    due_at: Optional[datetime] = None
    priority: Optional[Literal["low", "medium", "high"]] = None
    status: Optional[Literal["active", "completed"]] = None


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    due_at: datetime
    priority: str
    status: str
    notified: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# --- Email ---
class EmailCredentials(BaseModel):
    email: str = Field(..., min_length=5, max_length=200)
    app_password: str = Field(..., min_length=1, max_length=200)
    imap_host: Optional[str] = "imap.gmail.com"


class EmailSend(BaseModel):
    to: str = Field(..., min_length=5, max_length=200)
    subject: str = Field(..., min_length=1, max_length=500)
    body: str = Field(..., min_length=1, max_length=10000)
    reply_to_message_id: Optional[str] = None


class EmailCompose(BaseModel):
    instruction: str = Field(..., min_length=1, max_length=2000)
    target_language: str = "en"
    context: Optional[str] = Field(None, max_length=5000)
    action: Optional[str] = "compose"  # compose, reply, edit


# --- Document AI Assist ---
class AIAssistRequest(BaseModel):
    action: Literal["rewrite", "correct", "write"] = "rewrite"
    text: str = Field(..., min_length=1, max_length=10000)
    prompt: Optional[str] = Field(None, max_length=1000)


# --- Batch Translation ---
class BatchEntry(BaseModel):
    key: str
    text: str


class BatchTranslationRequest(BaseModel):
    entries: List[BatchEntry] = Field(..., max_length=200)
    target_lang: str = "hi"
    source_lang: Optional[str] = "en"
    quality_mode: Optional[str] = Field("natural", pattern="^(literal|natural|formal)$")


# --- Push Notifications ---
class PushSubscription(BaseModel):
    user_ref: str = Field(..., min_length=1, max_length=200)
    subscription: dict


# --- Google Calendar ---
class CalendarCredentials(BaseModel):
    email: str = Field(..., min_length=5, max_length=200)
    app_password: str = Field(..., min_length=1, max_length=200)


# --- Long-form Transcription (Groq/OpenAI Whisper) ---
class TranscribeLongResponse(BaseModel):
    job_id: str
    transcript: str
    segments: Optional[List[dict]] = None  # [{speaker, text, start, end}]
    detected_language: Optional[str] = None
    engine: str = "groq-whisper"
    status: str = "completed"
    error: Optional[str] = None


# --- Structured Extraction from Transcript ---
class ExtractRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=50000)
    mode: Literal["survey", "feedback", "prescription", "patient_form"] = Field(...)
    context: Optional[str] = Field(None, max_length=5000)


class ExtractResponse(BaseModel):
    extracted_data: dict
    workflow_type: str
    confidence: Optional[str] = "medium"
    editable: bool = True


# --- Field Survey Responses ---
class FieldSurveyCreate(BaseModel):
    response_id: str = Field(..., min_length=1, max_length=100)
    date_time: str = Field(..., min_length=1)
    rha_email: Optional[str] = Field(None, max_length=200)
    rha_name: Optional[str] = Field(None, max_length=200)
    branch_name: Optional[str] = Field(None, max_length=200)
    geo_location: Optional[str] = Field(None, max_length=100)
    village_name: Optional[str] = Field(None, max_length=200)
    household_number: Optional[str] = Field(None, max_length=50)
    patient_name: Optional[str] = Field(None, max_length=200)
    patient_gender: Optional[Literal["Male", "Female", "Other"]] = None
    patient_age: Optional[int] = Field(None, ge=0, le=150)
    patient_mobile_number: Optional[str] = Field(None, max_length=15)
    present_absent: Optional[Literal["Present", "Absent"]] = None
    under_treatment: Optional[Literal["RHCF", "Others", "No"]] = None
    aware_of_rhcf: Optional[Literal["Y", "N"]] = None
    patient_illness: Optional[str] = Field(None, max_length=2000)
    eye_test: Optional[Literal["Y", "N"]] = None
    bp_reading: Optional[str] = Field(None, max_length=20)
    sugar_test: Optional[str] = Field(None, max_length=20)
    proposed_visit_date: Optional[str] = Field(None, max_length=20)
    transcript: Optional[str] = Field(None, max_length=50000)


class FieldSurveyResponse(BaseModel):
    id: int
    response_id: str
    date_time: str
    rha_email: Optional[str] = None
    rha_name: Optional[str] = None
    branch_name: Optional[str] = None
    geo_location: Optional[str] = None
    village_name: Optional[str] = None
    household_number: Optional[str] = None
    patient_name: Optional[str] = None
    patient_gender: Optional[str] = None
    patient_age: Optional[int] = None
    patient_mobile_number: Optional[str] = None
    present_absent: Optional[str] = None
    under_treatment: Optional[str] = None
    aware_of_rhcf: Optional[str] = None
    patient_illness: Optional[str] = None
    eye_test: Optional[str] = None
    bp_reading: Optional[str] = None
    sugar_test: Optional[str] = None
    proposed_visit_date: Optional[str] = None
    transcript: Optional[str] = None
    created_at: Optional[datetime] = None
class PatientCreate(BaseModel):
    type: Literal["child", "mother", "adult", "elderly"] = "adult"
    name: str = Field(..., min_length=1, max_length=200)
    age: Optional[int] = Field(None, ge=0, le=150)
    age_months: Optional[int] = Field(None, ge=0, le=72)
    gender: Optional[str] = Field("unknown", max_length=20)
    phone: Optional[str] = Field(None, max_length=15)
    address: Optional[str] = Field(None, max_length=500)
    guardian_name: Optional[str] = Field(None, max_length=200)
    guardian_phone: Optional[str] = Field(None, max_length=15)
    weight: Optional[float] = Field(None, gt=0, le=200)
    height: Optional[float] = Field(None, gt=0, le=250)
    due_date: Optional[date] = None
    last_visit: Optional[date] = None
    risk_level: Optional[str] = Field("normal", pattern="^(normal|moderate|high|critical)$")
    num_children: Optional[int] = Field(0, ge=0, le=20)
    health_notes: Optional[str] = Field(None, max_length=5000)
    notes: Optional[str] = Field(None, max_length=5000)


class PatientResponse(BaseModel):
    id: int
    type: str
    name: str
    age: Optional[int]
    age_months: Optional[int]
    gender: Optional[str]
    phone: Optional[str]
    address: Optional[str]
    guardian_name: Optional[str]
    guardian_phone: Optional[str]
    weight: Optional[float]
    height: Optional[float]
    classification: Optional[str]
    due_date: Optional[date] = None
    last_visit: Optional[date] = None
    risk_level: Optional[str]
    num_children: Optional[int]
    health_notes: Optional[str]
    notes: Optional[str]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# --- Prescriptions ---
class PrescriptionCreate(BaseModel):
    patient_id: int
    draft_json: str = Field(..., min_length=2, max_length=100000)
    screening_json: Optional[str] = Field(None, max_length=100000)


class PrescriptionVerify(BaseModel):
    doctor_name: str = Field(..., min_length=1, max_length=200)
    doctor_registration: str = Field(..., min_length=1, max_length=100)


class PrescriptionResponse(BaseModel):
    id: int
    patient_id: Optional[int]
    draft_json: str
    screening_json: Optional[str]
    verified: int
    doctor_name: Optional[str]
    doctor_registration: Optional[str]
    verified_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
class PatientEncounterCreate(BaseModel):
    patient_id: int
    worker_name: Optional[str] = Field(None, max_length=200)
    worker_email: Optional[str] = Field(None, max_length=200)
    branch_name: Optional[str] = Field(None, max_length=200)
    geo_location: Optional[str] = Field(None, max_length=100)
    village_name: Optional[str] = Field(None, max_length=200)
    household_number: Optional[str] = Field(None, max_length=50)
    present_absent: Optional[Literal["Present", "Absent"]] = None
    under_treatment: Optional[Literal["RHCF", "Others", "No"]] = None
    aware_of_rhcf: Optional[Literal["Y", "N"]] = None
    patient_illness: Optional[str] = Field(None, max_length=2000)
    eye_test: Optional[Literal["Y", "N"]] = None
    bp_reading: Optional[str] = Field(None, max_length=20)
    sugar_test: Optional[str] = Field(None, max_length=20)
    proposed_visit_date: Optional[str] = Field(None, max_length=20)
    transcript: Optional[str] = Field(None, max_length=50000)
    source: Optional[str] = Field("field_visit", max_length=50)


class PatientEncounterResponse(BaseModel):
    id: int
    patient_id: int
    worker_name: Optional[str] = None
    worker_email: Optional[str] = None
    branch_name: Optional[str] = None
    geo_location: Optional[str] = None
    village_name: Optional[str] = None
    household_number: Optional[str] = None
    present_absent: Optional[str] = None
    under_treatment: Optional[str] = None
    aware_of_rhcf: Optional[str] = None
    patient_illness: Optional[str] = None
    eye_test: Optional[str] = None
    bp_reading: Optional[str] = None
    sugar_test: Optional[str] = None
    proposed_visit_date: Optional[str] = None
    transcript: Optional[str] = None
    source: Optional[str] = None
    created_at: Optional[datetime] = None

# --- Patients (unified beneficiaries) ---
