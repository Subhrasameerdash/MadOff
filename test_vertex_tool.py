import vertexai
from vertexai.generative_models import GenerativeModel, Tool
import os
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv("GCP_PROJECT_ID")
vertexai.init(project=project_id, location="us-central1")

model = GenerativeModel("gemini-2.5-flash")

# Try constructing tool from dict as workaround
try:
    tool = Tool.from_dict({"google_search": {}})
    print("Created Tool from dict:", tool)
    
    response = model.generate_content("What is the price of a Honda Activa?", tools=[tool])
    print("Response:", response.text)
except Exception as e:
    print("Error:", e)
