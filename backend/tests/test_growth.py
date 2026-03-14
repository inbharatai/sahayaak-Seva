from utils.growth import classify_growth


def test_growth_classification_normal():
    result = classify_growth(age_months=12, weight=9.8, height=75)
    assert result["classification"] == "normal"


def test_growth_classification_severe_underweight():
    result = classify_growth(age_months=24, weight=7.0, height=84)
    assert result["classification"] == "severe_underweight"
