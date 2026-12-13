import json
import os

file_path = os.path.join(os.path.dirname(__file__), "nutrient_info.json")

with open(file_path, "r", encoding="utf-8") as f:
    nutrient_info = json.load(f)