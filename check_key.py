import os

from dotenv import load_dotenv
from google import genai

load_dotenv()  # reads .env and loads the key
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

for model in client.models.list():
    if "flash" in model.name or "embedding" in model.name:
        print(model.name)