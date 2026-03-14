"""Tests for growth classification edge cases."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.growth import classify_growth, get_median_weight


def test_growth_classification_normal():
    result = classify_growth(age_months=12, weight=9.8, height=75)
    assert result["classification"] == "normal"


def test_growth_classification_moderate():
    result = classify_growth(age_months=12, weight=7.5, height=70)
    assert result["classification"] == "moderate_underweight"


def test_growth_classification_severe():
    result = classify_growth(age_months=24, weight=7.0, height=84)
    assert result["classification"] == "severe_underweight"


def test_growth_at_zero_months():
    result = classify_growth(age_months=0, weight=3.3, height=50)
    assert result["classification"] == "normal"


def test_growth_at_72_months():
    result = classify_growth(age_months=72, weight=20.0, height=115)
    assert result["classification"] == "normal"


def test_growth_interpolation():
    # age 15 is between known keys 14 and 15, but 15 exists
    median = get_median_weight(15)
    assert median > 0


def test_growth_interpolation_between_keys():
    # 25 months is between 24 and 30
    median = get_median_weight(25)
    assert 12.2 < median < 13.3


def test_growth_beyond_max_age():
    # > 72 months should return last known median
    median = get_median_weight(80)
    assert median == 20.5


def test_growth_result_structure():
    result = classify_growth(age_months=18, weight=10.0, height=80)
    assert "classification" in result
    assert "weight" in result
    assert "median_weight" in result
    assert "weight_ratio" in result
    assert "advice" in result
    assert "age_months" in result
    assert "height" in result


def test_growth_weight_ratio_calculation():
    result = classify_growth(age_months=12, weight=9.6, height=75)
    # median at 12 months is 9.6, so ratio should be ~1.0
    assert abs(result["weight_ratio"] - 1.0) < 0.05


def test_growth_advice_contains_text():
    result = classify_growth(age_months=12, weight=9.8, height=75)
    assert len(result["advice"]) > 10

    severe = classify_growth(age_months=12, weight=5.0, height=65)
    assert "URGENT" in severe["advice"]
