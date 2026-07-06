from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # loads OPENAI_API_KEY from .env

client = OpenAI()  # picks up the key from the environment automatically

response = client.responses.create(
    model="gpt-5.4-mini",   # small + cheap, ideal for learning
    input="Explain what an AI agent is in two sentences.",
)

print(response.output_text)