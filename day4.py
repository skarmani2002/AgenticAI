import json
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

from pathlib import Path

load_dotenv()
client = OpenAI()



WORKSPACE = Path.home() / "Desktop/AIAGENTS/myfirst-agent/agent-workspace"

print(WORKSPACE)

def safe_path(relative_path: str) -> Path:
    """Resolve a path and guarantee it stays inside WORKSPACE."""
    p = (WORKSPACE / relative_path).resolve()
    if not p.is_relative_to(WORKSPACE.resolve()):
        raise ValueError("Access denied: path escapes the workspace")
    return p

def list_files(relative_path: str = ".") -> str:
    p = safe_path(relative_path)
    if not p.is_dir():
        return f"Error: {relative_path} is not a directory"
    entries = []
    for item in sorted(p.iterdir()):
        kind = "dir " if item.is_dir() else "file"
        size = item.stat().st_size if item.is_file() else ""
        entries.append(f"[{kind}] {item.name} {size}")
    return "\n".join(entries) or "(empty)"

def read_file(relative_path: str) -> str:
    p = safe_path(relative_path)
    if not p.is_file():
        return f"Error: {relative_path} is not a file"
    if p.stat().st_size > 50_000:
        return "Error: file too large to read"
    return p.read_text(errors="replace")

TOOL_FUNCTIONS = {"list_files": list_files, "read_file": read_file}


tools = [
    {
        "type": "function",
        "name": "list_files",
        "description": "List files and folders at a path relative to the workspace root. Use '.' for the root.",
        "parameters": {
            "type": "object",
            "properties": {
                "relative_path": {"type": "string", "description": "Path relative to workspace root, e.g. '.' or 'old_stuff'"}
            },
            "required": ["relative_path"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "read_file",
        "description": "Read the full text content of a file at a path relative to the workspace root.",
        "parameters": {
            "type": "object",
            "properties": {
                "relative_path": {"type": "string", "description": "File path relative to workspace root, e.g. 'todo.txt'"}
            },
            "required": ["relative_path"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]
def run_agent(user_message: str, max_turns: int = 10):
    messages = [{"role": "user", "content": user_message}]  

    for turn in range(max_turns):
        response = client.responses.create(
            model="gpt-5.4-mini",
            input=messages,
            tools=tools,
            instructions=(
                "You are a file assistant working inside a sandboxed workspace. "
                "Explore with list_files before reading. Be concise. "
                "If asked to do anything outside the workspace, refuse and explain."
            ),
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


print(run_agent("What's in my workspace, and do I have any pending tasks anywhere?"))