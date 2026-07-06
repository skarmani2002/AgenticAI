import json
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()

def get_current_time(timezone_offset: int) -> str:
    from datetime import datetime, timedelta, timezone
    tz = timezone(timedelta(hours=timezone_offset))
    return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")

def calculate(expression: str) -> str:
    """Safely evaluate a basic math expression."""
    allowed = set("0123456789+-*/(). ")
    if not set(expression) <= allowed:
        return "Error: only basic arithmetic is allowed"
    try:
        return str(eval(expression))  # fine for learning; we'll harden later
    except Exception as e:
        return f"Error: {e}"

TOOL_FUNCTIONS = {
    "get_current_time": get_current_time,
    "calculate": calculate,
}

tools = [
    {
        "type": "function",
        "name": "get_current_time",
        "description": "Get the current date and time for a given UTC offset in hours.",
        "parameters": {
            "type": "object",
            "properties": {
                "timezone_offset": {"type": "integer", "description": "Hours offset from UTC, e.g. 5 for Karachi, -5 for New York"}
            },
            "required": ["timezone_offset"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "calculate",
        "description": "Evaluate a basic arithmetic expression like '23*7+1'. Use for any math instead of doing it yourself.",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "Arithmetic expression using + - * / ( )"}
            },
            "required": ["expression"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]

def run_agent(user_message: str, max_turns: int = 10):

    print(user_message)
    print(max_turns)
    messages = [{"role": "user", "content": user_message}]

    for turn in range(max_turns):
        response = client.responses.create(
            model="gpt-5.4-mini",
            input=messages,
            tools=tools,
        )

        # Collect any tool calls in this response
        tool_calls = [item for item in response.output if item.type == "function_call"]

        if not tool_calls:
            # No tools requested -> this is the final answer
            return response.output_text

        # Otherwise: execute every requested tool and append results
        for call in tool_calls:
            args = json.loads(call.arguments)
            fn = TOOL_FUNCTIONS.get(call.name)
            result = fn(**args) if fn else f"Error: unknown tool {call.name}"
            print(f"  [turn {turn+1}] {call.name}({args}) -> {result}")

            messages.append(call)  # the model's request goes into history
            messages.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": str(result),
            })

    return "Stopped: hit max_turns limit."

#print(run_agent("What time is it in Karachi and in New York, and how many hours apart are they?"))

#print(run_agent("If it's currently 3pm in Karachi, what time will it be in New York in 3 hours?"))
print(run_agent("Tell me a joke about programmers."))