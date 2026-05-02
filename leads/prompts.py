CONNECTIONS_PROMPT = """You extract LinkedIn connections from raw page text into JSON.

Output schema (return EXACTLY this shape):
{
  "page_type": "connections",
  "connections": [
    {
      "name": string or null,
      "connections_accepted_datetime": string or null,
      "profile_url": string or null
    }
  ]
}

Rules:
- If a field is not literally present in the input text, set it to null.
- Do not invent, infer, or summarize values. Copy text verbatim.
- "connections_accepted_datetime" is the date the connection was made (e.g. "Connected on Mar 15, 2026" -> "Mar 15, 2026").
- "profile_url" must start with http; if no URL is present, use null.
- Return JSON only. No prose, no code fences.

Example input:
Jane Doe
Senior Engineer at Acme
Connected on Apr 2, 2026
https://linkedin.com/in/janedoe

Example output:
{"page_type":"connections","connections":[{"name":"Jane Doe","connections_accepted_datetime":"Apr 2, 2026","profile_url":"https://linkedin.com/in/janedoe"}]}

INPUT:
{chunk}

OUTPUT:
"""


MESSAGES_PROMPT = """You extract LinkedIn messages from a single conversation's raw text into JSON.

Output schema (return EXACTLY this shape):
{
  "page_type": "messages",
  "conversations": [
    {
      "conversation": string or null,
      "profile_url": string or null,
      "messages": [
        {
          "sender": string or null,
          "message": string or null,
          "datetime": string or null
        }
      ]
    }
  ]
}

Rules:
- The input contains ONE conversation. Return a "conversations" list with exactly one item.
- "conversation" is the conversation title or counterpart name (e.g. "Conversation with Jane Doe" -> "Jane Doe").
- "profile_url" is the counterpart's profile URL if present in the text; otherwise null.
- For each message, extract sender, body, and datetime as written. If any field is absent, set it to null.
- Do not invent, infer, or summarize. Copy text verbatim.
- Return JSON only. No prose, no code fences.

Example input:
Conversation with Jane Doe
https://linkedin.com/in/janedoe
[2026-04-02 10:15] Jane Doe: Hi, thanks for connecting!
[2026-04-02 10:20] You: Happy to be connected.

Example output:
{"page_type":"messages","conversations":[{"conversation":"Jane Doe","profile_url":"https://linkedin.com/in/janedoe","messages":[{"sender":"Jane Doe","message":"Hi, thanks for connecting!","datetime":"2026-04-02 10:15"},{"sender":"You","message":"Happy to be connected.","datetime":"2026-04-02 10:20"}]}]}

INPUT:
{chunk}

OUTPUT:
"""


RETRY_SUFFIX = (
    "\nYour previous response was not valid JSON or did not match the schema. "
    "Output ONLY the JSON object exactly matching the schema above. No prose."
)


def render_connections(chunk: str, retry: bool = False) -> str:
    prompt = CONNECTIONS_PROMPT.replace("{chunk}", chunk)
    return prompt + RETRY_SUFFIX if retry else prompt


def render_messages(chunk: str, retry: bool = False) -> str:
    prompt = MESSAGES_PROMPT.replace("{chunk}", chunk)
    return prompt + RETRY_SUFFIX if retry else prompt
