import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

try:
    model = genai.GenerativeModel("gemini-pro")
    chat = model.start_chat()
    response = chat.send_message("What does a glucose level of 160 mean?")
    print(response.text)
except Exception as e:
    print("Error:", e)
