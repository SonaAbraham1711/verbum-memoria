import requests
from urllib.parse import quote

def fetch_verse(reference: str, translation: str = "web") -> dict:
    url = f"https://bible-api.com/{quote(reference)}?translation={translation}"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()
    return {
        "reference": data["reference"],
        "text": data["text"].strip().replace("\n", " "),
        "translation": data["translation_name"],
    }

verse = fetch_verse("Proverbs 3:5-6", translation="web")
print(f"\n{verse['reference']} ({verse['translation']})")
print(verse["text"])
