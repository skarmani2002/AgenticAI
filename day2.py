import json
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()

""


def get_current_time(timezone_offset: int) -> str:
    """Returns current UTC time shifted by the given hour offset."""
    from datetime import timedelta, timezone
    tz = timezone(timedelta(hours=timezone_offset))
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")


tools = [
    {
        "type": "function",
        "name": "get_current_time",
        "description": "Get the current date and time for a given UTC offset in hours. Use this whenever the user asks about the current time or date.",
        "parameters": {
            "type": "object",
            "properties": {
                "timezone_offset": {
                    "type": "integer",
                    "description": "Hours offset from UTC, e.g. 5 for Pakistan, -5 for New York (EST)",
                }
            },
            "required": ["timezone_offset"],
            "additionalProperties": False,
        },
        "strict": True,
    }
]


for item in response.output:
    if item.type == "function_call" and item.name == "get_current_time":
        args = json.loads(item.arguments)          # arguments arrive as a JSON string
        result = get_current_time(**args)           # YOUR code runs the function
        print(f"[tool executed] {item.name}({args}) -> {result}")

        # Append the model's call AND your result to the conversation
        input_messages.append(item)
        input_messages.append({
            "type": "function_call_output",
            "call_id": item.call_id,
            "output": result,
        })

# Second API call: model now sees the tool result and answers in plain language
final = client.responses.create(
    model="gpt-5.4-mini",
    input=input_messages,
    tools=tools,
)
print(final.output_text)