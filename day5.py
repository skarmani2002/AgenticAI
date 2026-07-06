import json
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

from pathlib import Path

load_dotenv()
client = OpenAI()



WORKSPACE = Path.home() / "Desktop/AIAGENTS/myfirst-agent/agent-workspace"

print(WORKSPACE)

CONFIRM = True  # flip to False later to see autonomous mode (in the sandbox only!)

def ask_user(action_description: str) -> bool:
    if not CONFIRM:
        return True
    answer = input(f"\n⚠️  Agent wants to: {action_description}\n   Allow? [y/N] ")
    return answer.strip().lower() == "y"

def create_folder(relative_path: str) -> str:
    p = safe_path(relative_path)
    if not ask_user(f"create folder '{relative_path}'"):
        return "User denied this action."
    p.mkdir(parents=True, exist_ok=True)
    return f"Created folder: {relative_path}"

def move_file(source: str, destination: str) -> str:
    src = safe_path(source)
    dst = safe_path(destination)
    if not src.exists():
        return f"Error: {source} does not exist"
    if dst.exists():
        return f"Error: {destination} already exists, refusing to overwrite"
    if not ask_user(f"move '{source}' -> '{destination}'"):
        return "User denied this action."
    dst.parent.mkdir(parents=True, exist_ok=True)
    src.rename(dst)
    return f"Moved {source} -> {destination}"

TOOL_FUNCTIONS = {
    "list_files": list_files,
    "read_file": read_file,
    "create_folder": create_folder,
    "move_file": move_file,
}

{
    "type": "function",
    "name": "create_folder",
    "description": "Create a new folder (and any missing parents) at a path relative to the workspace root.",
    "parameters": {
        "type": "object",
        "properties": {
            "relative_path": {"type": "string", "description": "Folder path relative to workspace root, e.g. 'documents/reports'"}
        },
        "required": ["relative_path"],
        "additionalProperties": False,
    },
    "strict": True,
},
{
    "type": "function",
    "name": "move_file",
    "description": "Move or rename a file within the workspace. Fails if the destination already exists.",
    "parameters": {
        "type": "object",
        "properties": {
            "source": {"type": "string", "description": "Current file path relative to workspace root"},
            "destination": {"type": "string", "description": "New file path relative to workspace root, including filename"},
        },
        "required": ["source", "destination"],
        "additionalProperties": False,
    },
    "strict": True,
},

instructions=(
    "You are a file organization assistant in a sandboxed workspace. "
    "Workflow: first explore with list_files (and read_file when the name alone "
    "isn't enough to categorize), then PROPOSE a complete organization plan in "
    "plain text, and only then carry it out with create_folder and move_file. "
    "Group files into sensibly named folders. Never overwrite. "
    "If the user denies an action, ask what they'd prefer instead."
)

def run_agent(user_message: str, max_turns: int = 10):
    messages = [{"role": "user", "content": user_message}]  

    for turn in range(max_turns):
        response = client.responses.create(
            model="gpt-5.4-mini",
            input=messages,
            tools=tools,
            instructions=instructions,
        )

        tool_calls = [item for item in response.output if item.type == "function_call"]

        if not tool_calls:
            return response.output_text

        for call in tool_calls:
            args = json.loads(call.arguments)
            fn = TOOL_FUNCTIONS.get(call.name)
            try:
                result = fn(**args) if fn else f"Error: unknown tool {call.name}"
            except Exception as e:
                result = f"Error: {e}"
            print(f"  [turn {turn+1}] {call.name}({args}) -> {str(result)[:120]}")

            messages.append(call)
            messages.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": str(result),
            })

    return "Stopped: hit max_turns limit."


    print(run_agent("Please organize my workspace into sensible folders.", max_turns=25))
