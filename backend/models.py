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
    created_at: Optional[str]
    updated_at: Optional[str]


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


class MotherResponse(BaseModel):
    id: int
    name: str
    age: Optional[int]
    phone: Optional[str]
    address: Optional[str]
    due_date: Optional[str]
    last_visit: Optional[str]
    health_notes: Optional[str]
    risk_level: Optional[str]
    num_children: Optional[int]
    created_at: Optional[str]
    updated_at: Optional[str]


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
    visit_date: str
    notes: Optional[str]
    worker_name: Optional[str]
    location: Optional[str]
    created_at: Optional[str]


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
    created_at: Optional[str]
    updated_at: Optional[str]


# --- Documents ---
class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: Optional[str]
    extracted_text: Optional[str]
    category: Optional[str]
    download_url: Optional[str] = None
    ai_analysis: Optional[str] = None
    related_mother_id: Optional[int]
    related_child_id: Optional[int]
    created_at: Optional[str]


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
    due_date: str
    is_completed: int
    category: Optional[str]
    created_at: Optional[str]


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
    created_at: Optional[str]
    updated_at: Optional[str]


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
    report_date: str
    created_at: Optional[str]


# --- Nutrition ---
class NutritionRequest(BaseModel):
    category: str = Field(..., pattern="^(infant|toddler|pregnant|lactating)$")
    vegetarian: Optional[bool] = False
    language: Optional[str] = "en"


# --- Schemes ---
class SchemeQuery(BaseModel):
    scheme_name: Optional[str] = Field(None, max_length=200)
    query: Optional[str] = Field(None, max_length=500)
    state: Optional[str] = Field(None, max_length=100)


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


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    due_at: str
    priority: str
    status: str
    notified: int
    created_at: Optional[str]
    updated_at: Optional[str]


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
