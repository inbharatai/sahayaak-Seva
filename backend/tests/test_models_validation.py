"""Tests for Pydantic model validation rules."""
import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pydantic import ValidationError
from models import (
    ChildCreate, MotherCreate, NoteCreate, ReminderCreate,
    ChatRequest, TranslationRequest, MemoryCreate, ReportCreate,
    VisitCreate, GrowthInput,
)


# --- ChildCreate ---
def test_child_create_valid():
    c = ChildCreate(name="Test", age_months=12, weight=9.0, height=72.0)
    assert c.name == "Test"


def test_child_create_name_too_long():
    with pytest.raises(ValidationError):
        ChildCreate(name="x" * 201, age_months=12, weight=9.0, height=72.0)


def test_child_create_negative_age():
    with pytest.raises(ValidationError):
        ChildCreate(name="Test", age_months=-1, weight=9.0, height=72.0)


def test_child_create_age_over_72():
    with pytest.raises(ValidationError):
        ChildCreate(name="Test", age_months=73, weight=9.0, height=72.0)


def test_child_create_zero_weight():
    with pytest.raises(ValidationError):
        ChildCreate(name="Test", age_months=12, weight=0, height=72.0)


def test_child_create_weight_over_50():
    with pytest.raises(ValidationError):
        ChildCreate(name="Test", age_months=12, weight=51, height=72.0)


def test_child_create_height_over_200():
    with pytest.raises(ValidationError):
        ChildCreate(name="Test", age_months=12, weight=9.0, height=201)


# --- MotherCreate ---
def test_mother_create_valid():
    m = MotherCreate(name="Mother")
    assert m.risk_level == "normal"


def test_mother_create_invalid_risk():
    with pytest.raises(ValidationError):
        MotherCreate(name="Mother", risk_level="extreme")


def test_mother_create_age_too_young():
    with pytest.raises(ValidationError):
        MotherCreate(name="Mother", age=13)


def test_mother_create_age_too_old():
    with pytest.raises(ValidationError):
        MotherCreate(name="Mother", age=61)


def test_mother_create_address_too_long():
    with pytest.raises(ValidationError):
        MotherCreate(name="Mother", address="x" * 501)


# --- NoteCreate ---
def test_note_create_valid():
    n = NoteCreate(title="Test", content="Content")
    assert n.category == "general"


def test_note_create_empty_title():
    with pytest.raises(ValidationError):
        NoteCreate(title="", content="Content")


def test_note_create_empty_content():
    with pytest.raises(ValidationError):
        NoteCreate(title="Title", content="")


def test_note_create_title_too_long():
    with pytest.raises(ValidationError):
        NoteCreate(title="x" * 301, content="Content")


# --- ChatRequest ---
def test_chat_request_valid():
    r = ChatRequest(message="Hello")
    assert r.message == "Hello"


def test_chat_request_empty_message():
    with pytest.raises(ValidationError):
        ChatRequest(message="")


def test_chat_request_message_too_long():
    with pytest.raises(ValidationError):
        ChatRequest(message="x" * 5001)


# --- TranslationRequest ---
def test_translation_request_valid():
    t = TranslationRequest(text="Hello", target_lang="hi")
    assert t.quality_mode == "natural"


def test_translation_request_invalid_quality():
    with pytest.raises(ValidationError):
        TranslationRequest(text="Hello", target_lang="hi", quality_mode="bad")


# --- MemoryCreate ---
def test_memory_create_valid():
    m = MemoryCreate(key="pref", value="tea")
    assert m.category == "general"


def test_memory_create_empty_key():
    with pytest.raises(ValidationError):
        MemoryCreate(key="", value="tea")


# --- ReportCreate ---
def test_report_create_valid():
    from datetime import date
    r = ReportCreate(
        report_type="daily", title="Report",
        report_date=date(2026, 1, 1)
    )
    assert r.children_count == 0


# --- GrowthInput ---
def test_growth_input_valid():
    g = GrowthInput(age_months=12, weight=9.0, height=72.0)
    assert g.gender == "unknown"


def test_growth_input_negative_age():
    with pytest.raises(ValidationError):
        GrowthInput(age_months=-1, weight=9.0, height=72.0)


def test_growth_input_zero_weight():
    with pytest.raises(ValidationError):
        GrowthInput(age_months=12, weight=0, height=72.0)


# --- VisitCreate ---
def test_visit_create_valid():
    from datetime import date
    v = VisitCreate(visit_type="home_visit", visit_date=date(2026, 1, 1))
    assert v.mother_id is None
    assert v.child_id is None
