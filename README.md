# MicronutrientBot

A chatbot that answers questions about vitamins and minerals: which foods contain them, how much you need, and what happens if you don't get enough. Built with Dialogflow ES and a Python/Flask webhook as my final-year project at Aston University (BSc Computer Science).

It's for general information only, not medical advice.

![Tests](https://github.com/Mustafaice/micronutrient_chatbot/actions/workflows/ci.yml/badge.svg)

## Why I built it

Micronutrient deficiencies are more common in the UK than people think. Around 11% of adults are estimated to have iron-deficiency anaemia. The information that's out there is either reliable but hard to use (NHS pages), focused on calories and macros (MyFitnessPal), or easy to use but not always accurate (ChatGPT has been shown to be well off USDA figures for nutrient values).

I wanted something conversational that only answers from trusted data. Every answer comes from the USDA FoodData Central API or from NHS content, not from a language model.

## What it does

- Maps symptoms or conditions to nutrients, e.g. "I have anaemia" → iron and vitamin C, then offers food and meal suggestions
- Looks up how much of a nutrient is in a food using the USDA API ("how much iron in sirloin steak?")
- Asks for age, gender, height and weight, then works out what percentage of your recommended daily intake a food or meal gives you
- Suggests meals high in one of 12 nutrients, filtered by vegan/vegetarian and meal type
- Answers general questions (what does vitamin C do, what happens if I'm low on vitamin D) from NHS pages I scraped with BeautifulSoup
- Only keeps your profile for the current session. Nothing is saved.

## Screenshots

A multi-turn conversation, starting from a condition:

![Symptom to food flow](docs/images/symptom-to-food-flow.png)

Nutrient lookups from the USDA API:

![USDA nutrient lookup](docs/images/usda-nutrient-lookup.png)

General nutrition questions:

![Nutrition education](docs/images/nutrition-education.png)

Meal suggestion, and the percentage of daily intake once a profile is set:

![Meal suggestion](docs/images/meal-suggestion.png)
![Personalised RDI](docs/images/personalised-rdi.png)

## How it works

![Architecture](docs/images/architecture.png)

The web chat sends each message to Dialogflow, which picks the intent (e.g. `GetNutrientAmount`) and pulls out entities like the food and nutrient. Dialogflow then calls the Flask webhook in `app.py`, which passes the request to the right handler in `services/intent_handlers/`. The handlers get their data from the USDA API or from the local files in `services/data/` and send the reply back through Dialogflow.

Dialogflow contexts keep track of where the conversation is. For example, if the bot asks "Would you like to know what % of your daily intake that is?", a "yes" only triggers the RDI intent while the `awaiting_rdi` context is active. Getting contexts right was the hardest part of the project. Without them, conversations kept breaking or losing the user's details.

I mapped out the conversation flows before building them:

![Dialogue intent map](docs/images/dialogue-intent-map.png)

**Stack:** Python, Flask, Dialogflow ES (19 intents, 10 custom entities), USDA FoodData Central API, BeautifulSoup, pandas, rapidfuzz, pytest, GitHub Actions.

## Project layout

```
app.py                     Flask app: web chat + webhook routing
services/intent_handlers/  handlers for conditions, nutrients, meals, profile, education
services/usda_service.py   USDA API calls and food matching
services/rdi_service.py    recommended daily intake calculations
services/meal_service.py   loads and filters the meal CSVs
services/scrapers/         NHS scrapers used to build the knowledge base
services/data/             symptom map, nutrient info, meal data
templates/chat.html        web chat page
dialogflow-agent/          exported Dialogflow agent
tests/                     webhook tests
```

## Running it

You need Python 3.10+, a Google Cloud project with Dialogflow ES, and a free [USDA API key](https://fdc.nal.usda.gov/api-key-signup).

```bash
git clone https://github.com/Mustafaice/micronutrient_chatbot.git
cd micronutrient_chatbot
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # fill in your own values
```

1. In the Dialogflow ES console, create an agent and use Settings → Export and Import → Restore from ZIP with a zip of the `dialogflow-agent/` folder.
2. Create a service account key with the Dialogflow API Client role and set `GOOGLE_APPLICATION_CREDENTIALS` to its path. Don't put it in the repo.
3. Start the app:
   ```bash
   set -a && source .env && set +a
   python app.py    # http://localhost:8080
   ```
4. Run `ngrok http 8080` and set the Dialogflow fulfilment webhook URL to `https://<ngrok-url>/webhook`.

Tests (these don't need any keys):

```bash
pip install -r requirements-dev.txt
pytest
```

## Design choices

I looked at **Rasa** instead of Dialogflow. It gives more control, but it needs a lot more setup and has no built-in test console, which mattered when I was changing intents every sprint. I picked **Flask over Django** because the backend is basically a webhook router and didn't need Django's extras.

I originally wanted to **generate meals** from USDA data. The API doesn't have portion sizes or any idea of what makes a realistic meal, so I built curated meal datasets per nutrient instead. There's no open UK nutrition API, so I used **USDA** and added UK names as synonyms (minced beef → ground beef).

## Known issues

- Dialogflow ES gives the webhook 5 seconds to reply. Some USDA lookups need several API calls and go over that, so the user gets a fallback message even though the backend found the answer. In a load test (one request a second for 30 seconds), about 40% of API lookups failed this way. Caching USDA responses should fix most of it.
- It ran locally through ngrok, so the URL changed on every restart. It needs proper hosting.
- Fuzzy matching copes with small typos ("vtamin c") but not cut-off words ("kiw").
- I couldn't get ethics approval for user testing, so testing was 20 scenario tests that I ran myself.

## Author

Mustafa Ise · [github.com/Mustafaice](https://github.com/Mustafaice)
