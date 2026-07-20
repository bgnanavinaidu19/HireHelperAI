import os
from dotenv import load_dotenv
from openai import OpenAI
from modules.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, LLM_MODEL

load_dotenv()

client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY
)

print(f"Testing LLM connection with configured model '{LLM_MODEL}' via OpenRouter...")

try:
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": "Respond with 'API Connection Successful!'"}],
        max_tokens=50
    )
    print("Response:", response.choices[0].message.content.strip())
except Exception as e:
    print("❌ Error connecting to OpenRouter API:", e)