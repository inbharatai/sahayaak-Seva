"""
Child growth classification based on WHO weight-for-age standards (simplified).
"""

# Simplified WHO median weight-for-age (kg) by month, combined genders
WHO_WEIGHT_FOR_AGE = {
    0: 3.3, 1: 4.5, 2: 5.6, 3: 6.4, 4: 7.0, 5: 7.5,
    6: 7.9, 7: 8.3, 8: 8.6, 9: 8.9, 10: 9.2, 11: 9.4,
    12: 9.6, 13: 9.9, 14: 10.1, 15: 10.3, 16: 10.5, 17: 10.7,
    18: 10.9, 19: 11.1, 20: 11.3, 21: 11.5, 22: 11.8, 23: 12.0,
    24: 12.2, 30: 13.3, 36: 14.3, 42: 15.3, 48: 16.3,
    54: 17.3, 60: 18.3, 66: 19.5, 72: 20.5
}


def get_median_weight(age_months: int) -> float:
    if age_months in WHO_WEIGHT_FOR_AGE:
        return WHO_WEIGHT_FOR_AGE[age_months]
    # Interpolate
    keys = sorted(WHO_WEIGHT_FOR_AGE.keys())
    for i in range(len(keys) - 1):
        if keys[i] <= age_months <= keys[i + 1]:
            ratio = (age_months - keys[i]) / (keys[i + 1] - keys[i])
            return WHO_WEIGHT_FOR_AGE[keys[i]] + ratio * (
                WHO_WEIGHT_FOR_AGE[keys[i + 1]] - WHO_WEIGHT_FOR_AGE[keys[i]]
            )
    return WHO_WEIGHT_FOR_AGE[keys[-1]]


def classify_growth(age_months: int, weight: float, height: float) -> dict:
    if age_months < 0 or age_months > 240:
        raise ValueError(f"age_months must be 0-240, got {age_months}")
    if weight <= 0 or weight > 50:
        raise ValueError(f"weight must be >0 and <=50 kg, got {weight}")
    if height < 0 or height > 250:
        raise ValueError(f"height must be 0-250 cm, got {height}")
    median = get_median_weight(age_months)
    ratio = weight / median if median > 0 else 1.0

    if ratio >= 0.9:
        classification = "normal"
        advice = "Child's weight is within normal range. Continue balanced nutrition."
    elif ratio >= 0.7:
        classification = "moderate_underweight"
        advice = (
            "Child is moderately underweight. Increase calorie and protein intake. "
            "Add egg, milk, dal, and banana to daily diet. "
            "Visit your nearest health center for supplementary nutrition. "
            "Monitor weight weekly."
        )
    else:
        classification = "severe_underweight"
        advice = (
            "URGENT: Child is severely underweight. "
            "Refer to nearest health center immediately. "
            "Start therapeutic feeding with ready-to-use therapeutic food (RUTF). "
            "Ensure regular medical checkups. "
            "Report to supervisor immediately."
        )

    return {
        "classification": classification,
        "weight": weight,
        "median_weight": round(median, 2),
        "weight_ratio": round(ratio, 2),
        "advice": advice,
        "age_months": age_months,
        "height": height
    }
