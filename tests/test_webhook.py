"""Offline tests for the Dialogflow webhook.

These send the same JSON that Dialogflow sends and check the replies.
They only cover intents answered from local data, so no API keys or
network access are needed.
"""
import pytest

from app import app

SESSION = "projects/test/agent/sessions/test-session"


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def call_webhook(client, intent, parameters=None, query_text="", contexts=None):
    body = {
        "session": SESSION,
        "queryResult": {
            "queryText": query_text,
            "intent": {"displayName": intent},
            "parameters": parameters or {},
            "outputContexts": contexts or [],
        },
    }
    response = client.post("/webhook", json=body)
    assert response.status_code == 200
    return response.get_json()


def reply_text(data):
    if "fulfillmentText" in data:
        return data["fulfillmentText"]
    return data["fulfillmentMessages"][0]["text"]["text"][0]


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_chat_page_loads(client):
    assert client.get("/").status_code == 200


def test_symptom_maps_to_nutrient(client):
    data = call_webhook(client, "CheckMicronutrientCondition",
                        {"symptom": "anemia"}, "I have anemia")
    text = reply_text(data).lower()
    assert "iron" in text
    assert "food suggestions" in text


def test_unknown_symptom_falls_back(client):
    data = call_webhook(client, "CheckMicronutrientCondition",
                        {"symptom": ""}, "I feel sad")
    assert "couldn't recognise" in reply_text(data)


def test_explain_nutrient_role(client):
    data = call_webhook(client, "ExplainNutrientRole", {"nutrient": "vitamin c"})
    assert "Vitamin C" in reply_text(data)


def test_deficiency_effect(client):
    data = call_webhook(client, "NutrientDeficiencyEffect", {"nutrient": "vitamin d"})
    assert "rickets" in reply_text(data).lower()


def test_foods_high_in_nutrient(client):
    data = call_webhook(client, "ListFoodsHighInNutrient", {"nutrient": "iron"})
    assert "red meat" in reply_text(data).lower()


def test_rdi_for_nutrient(client):
    data = call_webhook(client, "GetRDIForNutrient", {"nutrient": "iron"})
    assert "mg" in reply_text(data)


def test_meal_request_asks_for_profile_first(client):
    data = call_webhook(client, "RequestMealForNutrient",
                        {"nutrient": "iron", "diet_type": "Vegan", "mealtype": "lunch"})
    assert "how old" in reply_text(data).lower()


def test_profile_is_saved_in_context(client):
    data = call_webhook(client, "CaptureUserProfile",
                        {"age": 30, "gender": "male", "weight": "80", "height": "180"})
    assert "profile is saved" in reply_text(data)
    context = data["outputContexts"][0]
    assert context["name"].endswith("/contexts/user_profile")
    assert context["parameters"]["gender"] == "male"


def test_unknown_intent(client):
    data = call_webhook(client, "SomethingElse")
    assert "not sure" in reply_text(data).lower()


def test_meals_load_for_every_nutrient():
    from services.meal_service import MEAL_DATAFRAME
    assert len(MEAL_DATAFRAME) > 0
    assert MEAL_DATAFRAME["Target_Nutrient"].nunique() >= 10
