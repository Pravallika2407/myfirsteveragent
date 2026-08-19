"""
Interactive Event Reminder Agent (Groq - Free & Fast)
======================================================
Chat naturally to manage your events and reminders.

Usage:
    python agent.py

Requires:
    pip install groq
    Set GROQ_API_KEY environment variable

Get free API key at: https://console.groq.com/keys
"""

import json
import os
from datetime import datetime
from groq import Groq

EVENTS_FILE = "events.json"
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# ── Event storage ─────────────────────────────────────────────────────────────

def load_events():
    if not os.path.exists(EVENTS_FILE):
        return []
    with open(EVENTS_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_events(events):
    with open(EVENTS_FILE, "w") as f:
        json.dump(events, f, indent=2)

# ── Tool functions ────────────────────────────────────────────────────────────

def add_event(title, date, notes=""):
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return f"Invalid date '{date}'. Use YYYY-MM-DD format."
    events = load_events()
    events.append({"title": title, "date": date, "notes": notes})
    save_events(events)
    return f"Added: '{title}' on {date}."

def list_events(days=0):
    events = load_events()
    today = datetime.today().date()
    upcoming = []
    for e in events:
        try:
            edate = datetime.strptime(e["date"], "%Y-%m-%d").date()
        except ValueError:
            continue
        days_left = (edate - today).days
        if days_left < 0:
            continue
        if days == 0 or days_left <= days:
            upcoming.append({**e, "days_left": days_left})
    if not upcoming:
        return "No upcoming events found."
    upcoming.sort(key=lambda x: x["days_left"])
    lines = []
    for e in upcoming:
        dl = e["days_left"]
        when = "today" if dl == 0 else "tomorrow" if dl == 1 else f"in {dl} days"
        line = f"• {e['title']} — {e['date']} ({when})"
        if e.get("notes"):
            line += f"\n  Note: {e['notes']}"
        lines.append(line)
    return "\n".join(lines)

def delete_event(title):
    events = load_events()
    matches = [e for e in events if title.lower() in e["title"].lower()]
    if not matches:
        return f"No event found matching '{title}'."
    if len(matches) > 1:
        return "Multiple matches: " + ", ".join(f"'{e['title']}'" for e in matches) + ". Be more specific."
    removed = matches[0]
    events.remove(removed)
    save_events(events)
    return f"Deleted: '{removed['title']}'."

def update_event(title, new_date="", new_notes=""):
    events = load_events()
    matches = [e for e in events if title.lower() in e["title"].lower()]
    if not matches:
        return f"No event found matching '{title}'."
    if len(matches) > 1:
        return "Multiple matches: " + ", ".join(f"'{e['title']}'" for e in matches) + ". Be more specific."
    event = matches[0]
    if new_date:
        event["date"] = new_date
    if new_notes:
        event["notes"] = new_notes
    save_events(events)
    return f"Updated: '{event['title']}' → {event['date']}."

# ── Tool definitions for Groq ─────────────────────────────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_event",
            "description": "Add a new event or reminder.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Event title"},
                    "date":  {"type": "string", "description": "Date in YYYY-MM-DD format"},
                    "notes": {"type": "string", "description": "Optional notes"}
                },
                "required": ["title", "date"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_events",
            "description": "List upcoming events. days=0 for all, days=7 for next 7 days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {"type": "integer", "description": "0 = all events, N = next N days"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_event",
            "description": "Delete an event by title.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Title of event to delete"}
                },
                "required": ["title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_event",
            "description": "Update an event's date or notes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title":     {"type": "string", "description": "Title of event to update"},
                    "new_date":  {"type": "string", "description": "New date in YYYY-MM-DD"},
                    "new_notes": {"type": "string", "description": "New notes"}
                },
                "required": ["title"]
            }
        }
    }
]

TOOL_MAP = {
    "add_event":    add_event,
    "list_events":  list_events,
    "delete_event": delete_event,
    "update_event": update_event,
}

# ── Chat loop ─────────────────────────────────────────────────────────────────

def chat():
    today = datetime.today().strftime("%Y-%m-%d")
    messages = [
        {
            "role": "system",
            "content": f"You are a helpful Event Reminder Agent. Today is {today}. "
                       f"Help users manage their events and deadlines. Keep replies short and clear."
        }
    ]

    print("\n📅 Event Reminder Agent (Groq - Free)")
    print("─" * 40)
    print("Chat naturally to manage your events.")
    print("Try: 'add exam on August 10', 'show my events', 'delete assignment'")
    print("Type 'quit' to exit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "bye"):
            print("Agent: Goodbye! Stay on top of your schedule 👋")
            break

        messages.append({"role": "user", "content": user_input})

        # Agentic loop
        while True:
            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                max_tokens=1024
            )

            msg = response.choices[0].message
            messages.append(msg)

            if msg.tool_calls:
                for call in msg.tool_calls:
                    fn_name = call.function.name
                    fn_args = json.loads(call.function.arguments)
                    fn      = TOOL_MAP.get(fn_name)
                    result  = fn(**fn_args) if fn else f"Unknown tool: {fn_name}"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result
                    })
            else:
                print(f"\nAgent: {msg.content}\n")
                break


if __name__ == "__main__":
    if not os.environ.get("GROQ_API_KEY"):
        print("ERROR: Set your GROQ_API_KEY environment variable first.")
        print("  PowerShell: $env:GROQ_API_KEY='your-key-here'")
        print("  Get free key at: https://console.groq.com/keys")
    else:
        chat()
