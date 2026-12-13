"""MicronutrientBot - Flask app.

Two jobs:
  1. Serves the web chat page and forwards each message to Dialogflow (/send-message).
  2. Acts as the Dialogflow fulfilment webhook, routing each matched intent
     to the right handler in services/intent_handlers (/webhook).
"""
import os
import uuid

from flask import Flask, request, jsonify, render_template, session
from google.cloud import dialogflow_v2 as dialogflow

from services.intent_handlers.education_handlers import handle_get_rdi_for_nutrient
from services.intent_handlers.condition_handlers import (
    handle_check_micronutrient_condition,
    handle_yes_food_suggestion,
)

from services.intent_handlers.nutrient_handlers import (
    handle_nutrient_based,
    handle_get_nutrient_amount,
    handle_get_full_nutrient_profile,
    handle_nutrient_deficiency,
    handle_nutrient_overdose,
)

from services.intent_handlers.profile_handlers import (
    handle_capture_user_profile,
    handle_yes_rdi,
)

from services.intent_handlers.education_handlers import (
    handle_general_nutrition_info,
    handle_explain_nutrient_role,
    handle_list_foods_high_in_nutrient,
)
from services.knowledge_service import load_general_nutrition_knowledge
from services.intent_handlers.meal_handlers import handle_meal_suggestion
from services.utils import handle_no_intent

# Configuration comes from environment variables - no secrets in the code.
# GOOGLE_APPLICATION_CREDENTIALS (path to the service-account JSON) is read
# directly by the Google client library.
DIALOGFLOW_PROJECT_ID = os.environ.get("DIALOGFLOW_PROJECT_ID", "")
DIALOGFLOW_LANGUAGE_CODE = "en"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32)


def get_session_id():
    """Give each browser its own Dialogflow session, so users don't share a
    conversation or profile. Stored in a signed cookie; cleared when the
    browser session ends."""
    if "dialogflow_session_id" not in session:
        session["dialogflow_session_id"] = str(uuid.uuid4())
    return session["dialogflow_session_id"]


# Dialogflow intent detection
def detect_intent_texts(project_id, session_id, text, language_code):
    session_client = dialogflow.SessionsClient()
    session = session_client.session_path(project_id, session_id)

    text_input = dialogflow.TextInput(text=text, language_code=language_code)
    query_input = dialogflow.QueryInput(text=text_input)

    response = session_client.detect_intent(
        request={
            "session": session,
            "query_input": query_input,
        }
    )
    return response

# Chat interface
@app.route("/")
def index():
    return render_template("chat.html")

@app.route("/send-message", methods=["POST"])
def send_message():
    try:
        data = request.get_json(silent=True) or {}
        user_message = data.get("message", "")
        response = detect_intent_texts(
            project_id=DIALOGFLOW_PROJECT_ID,
            session_id=get_session_id(),
            text=user_message,
            language_code=DIALOGFLOW_LANGUAGE_CODE,
        )
        if response.query_result.fulfillment_text:
            bot_reply = response.query_result.fulfillment_text
        elif response.query_result.fulfillment_messages:
            messages = response.query_result.fulfillment_messages
            if messages and messages[0].text and messages[0].text.text:
                bot_reply = messages[0].text.text[0]
            else:
                bot_reply = "Sorry, I didn’t understand that."
        else:
            bot_reply = "Sorry, I didn’t understand that."
        return jsonify({"reply": bot_reply})
    except Exception as e:
        app.logger.exception("Error in send_message: %s", e)
        return jsonify({"reply": " Sorry something went wrong on the server. please try again"})

@app.route("/webhook", methods=["POST"])
def webhook():
    req = request.get_json(force=True, silent=True) or {}

    intent_name = req.get("queryResult", {}).get("intent", {}).get("displayName", "")
    app.logger.info("Matched intent: %s", intent_name)

    if intent_name == "CheckMicronutrientCondition":
        return handle_check_micronutrient_condition(req,)

    elif intent_name == "NutrientBased":
        return handle_nutrient_based(req)
    elif intent_name == "Yes_FoodSuggestionIntent":
        return handle_yes_food_suggestion(req,)
    elif intent_name == "GetNutrientAmount":
        return handle_get_nutrient_amount(req)

    elif intent_name == "CaptureUserProfile":
        return handle_capture_user_profile(req)


    elif intent_name == "Yes_RDIIntent":
        return handle_yes_rdi(req)
    
    elif intent_name == "NoIntent":
        return handle_no_intent(req)

    elif intent_name == "BalancedDiet":
        nutrition_knowledge = load_general_nutrition_knowledge()
        return handle_general_nutrition_info(req, nutrition_knowledge)

    elif intent_name == "GeneralNutritionInfo":
        nutrition_knowledge = load_general_nutrition_knowledge()  
        return handle_general_nutrition_info(req, nutrition_knowledge) 

    elif intent_name == "ExplainNutrientRole":  
        return handle_explain_nutrient_role(req)

    elif intent_name == "GetRDIForNutrient":
        return handle_get_rdi_for_nutrient(req)
    elif intent_name == "ListFoodsHighInNutrient":
        return handle_list_foods_high_in_nutrient(req)

    elif intent_name == "GetNutrientRDI":
        return handle_get_rdi_for_nutrient(req)

    elif intent_name == "NutrientDeficiencyEffect": 
        return handle_nutrient_deficiency(req)

    elif intent_name == "RequestMealForNutrient":
        return handle_meal_suggestion(req)
    elif intent_name == "Yes_MealSuggestionIntent":
        return handle_meal_suggestion(req)

    elif intent_name == "NutrientOverdoseRisk":
        return handle_nutrient_overdose(req)

    elif intent_name == "Default Welcome Intent":
        return jsonify({
            "fulfillmentMessages": [{"text": {"text": ["Hi there! I’m MicronutrientBot. Ask me about vitamins and minerals, foods rich in a nutrient, or tell me a symptom. (I give general information, not medical advice.)"]}}]
        })

    elif intent_name == "Default Fallback Intent":
        return jsonify({
            "fulfillmentMessages": [{"text": {"text": ["Sorry, I didn’t get that. Try saying something like 'I have anemia' or 'what’s the vitamin C in oranges'."]}}]
        })

    return jsonify({
        "fulfillmentMessages": [{"text": {"text": ["I'm not sure how to help with that yet."]}}]
    })

@app.route("/health")
def health():
    """Simple health check for Docker / cloud hosting."""
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )