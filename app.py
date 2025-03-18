from flask import Flask, request, jsonify
import json
import os

app = Flask(__name__)

# Load data from JSON file
with open("nutrients.json", "r") as f:
    NUTRIENT_DATA = json.load(f)

@app.route("/webhook", methods=["POST"])
def webhook():
    req = request.get_json()
    intent_name = req.get("queryResult", {}).get("intent", {}).get("displayName", "")
    parameters = req.get("queryResult", {}).get("parameters", {})
    condition = parameters.get("HealthCondition", "").lower()

    if intent_name == "GetNutrientRecommendation":
        response_text = get_nutrient_advice(condition)
    else:
        response_text = "Sorry, I didn't understand that request."

    return jsonify({"fulfillmentText": response_text})

def get_nutrient_advice(condition):
    if condition in NUTRIENT_DATA:
        return NUTRIENT_DATA[condition]["recommendation"]
    else:
        return f"Sorry, I don't have advice for {condition}."

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)