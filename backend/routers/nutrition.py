from fastapi import APIRouter
from models import NutritionRequest
from utils.ai import nutrition_advice
from utils.audit import log_action

router = APIRouter(prefix="/api/nutrition", tags=["Nutrition"])


@router.post("/advice")
def get_nutrition_advice(req: NutritionRequest):
    advice = nutrition_advice(req.category, req.vegetarian, req.language or "en")
    log_action("nutrition_advice", "nutrition", details=req.category)
    return {"category": req.category, "vegetarian": req.vegetarian, "advice": advice}


@router.get("/categories")
def nutrition_categories():
    return {
        "categories": [
            {
                "id": "infant",
                "name": "Infant (0-12 months)",
                "description": "Nutrition guidance for babies from birth to 1 year"
            },
            {
                "id": "toddler",
                "name": "Toddler (1-3 years)",
                "description": "Nutrition guidance for children aged 1-3 years"
            },
            {
                "id": "pregnant",
                "name": "Pregnant Women",
                "description": "Nutritional needs during pregnancy"
            },
            {
                "id": "lactating",
                "name": "Lactating Mothers",
                "description": "Nutritional needs while breastfeeding"
            }
        ]
    }


@router.get("/quick-guide/{category}")
def quick_nutrition_guide(category: str):
    """Get offline-compatible quick nutrition guide."""
    guides = {
        "infant": {
            "title": "Infant Nutrition Guide",
            "protein_foods": ["Breast milk", "Formula milk", "Mashed dal (after 6 months)"],
            "iron_foods": ["Ragi porridge", "Green vegetable puree", "Iron-fortified cereal"],
            "vitamin_c_foods": ["Diluted orange juice", "Tomato soup", "Mashed papaya"],
            "vegetarian_alternatives": ["Mashed tofu", "Soy formula"],
            "meal_schedule": "0-6 months: Exclusive breastfeeding. 6-8 months: 2-3 times + breast milk. 8-12 months: 3-4 times + breast milk",
            "avoid": ["Honey (before 1 year)", "Cow milk (before 1 year)", "Salt and sugar", "Whole nuts"]
        },
        "toddler": {
            "title": "Toddler Nutrition Guide",
            "protein_foods": ["Dal", "Paneer", "Eggs", "Milk", "Curd"],
            "iron_foods": ["Spinach", "Jaggery", "Ragi", "Dates", "Pomegranate"],
            "vitamin_c_foods": ["Amla", "Orange", "Guava", "Lemon", "Tomato"],
            "vegetarian_alternatives": ["Tofu", "Rajma", "Chole", "Peanut butter", "Soybean"],
            "meal_schedule": "3 main meals + 2 snacks. Include 1 fruit, 1 green vegetable daily.",
            "avoid": ["Junk food", "Excessive sugar", "Choking hazards (whole grapes, nuts)"]
        },
        "pregnant": {
            "title": "Pregnant Women Nutrition Guide",
            "protein_foods": ["Dal", "Milk", "Paneer", "Eggs", "Nuts", "Chicken"],
            "iron_foods": ["Spinach", "Beetroot", "Dates", "Jaggery", "Pomegranate", "Garden cress"],
            "vitamin_c_foods": ["Amla", "Orange", "Lemon", "Guava", "Bell pepper"],
            "vegetarian_alternatives": ["Tofu", "Soybean chunks", "Mixed dal", "Quinoa"],
            "meal_schedule": "3 main meals + 3 snacks. Extra 300 calories/day. Take IFA tablets.",
            "avoid": ["Raw papaya", "Excessive caffeine", "Raw eggs", "Unpasteurized milk", "Alcohol"]
        },
        "lactating": {
            "title": "Lactating Mother Nutrition Guide",
            "protein_foods": ["Dal", "Milk", "Paneer", "Eggs", "Fish", "Nuts"],
            "iron_foods": ["Spinach", "Jaggery", "Dates", "Garden cress seeds", "Beetroot"],
            "vitamin_c_foods": ["Amla", "Orange", "Guava", "Tomato", "Lemon"],
            "vegetarian_alternatives": ["Tofu", "Soybean", "Mixed beans", "Peanuts"],
            "meal_schedule": "3 main meals + 3 snacks. Extra 500 calories/day. 10-12 glasses water.",
            "avoid": ["Excessive caffeine", "Alcohol", "Strong spices", "Gas-producing foods initially"]
        }
    }

    if category not in guides:
        return {"error": "Invalid category. Use: infant, toddler, pregnant, lactating"}

    return guides[category]
