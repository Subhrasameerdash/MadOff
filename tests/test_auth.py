import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GOOGLE_API_KEY")
print(f"Key loaded: {key[:5]}...{key[-5:] if key else 'None'}")

if not key:
    print("Error: No API Key found.")
    exit(1)

genai.configure(api_key=key)

try:
    print("Listing models...")
    with open("models.log", "w") as f:
        for m in genai.list_models():
            if 'gemini' in m.name:
                print(f"- {m.name}")
                f.write(f"{m.name}\n")
    print("Success: API Connection established. Models saved to models.log")
except Exception as e:
    print(f"Error connecting to API: {e}")
