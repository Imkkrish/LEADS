import json
import os
import re
import time

DEFAULT_MODEL = "phi3:mini"
_DEFAULT_TIMEOUT_SECONDS = 180.0
_RETRY_ATTEMPTS = 3
_RETRY_BACKOFF_SECONDS = 2.0
_KEEP_ALIVE = "10m"

_CLIENT = None


def _get_client():
    """Lazily build a single ollama.Client with an explicit, generous timeout.

    Built lazily so importing leads.runner does not require the ollama
    package to be installed (mock mode and the existing ImportError
    message both still work).
    """
    global _CLIENT
    if _CLIENT is not None:
        return _CLIENT
    try:
        import ollama
    except ImportError as exc:
        raise RuntimeError(
            "The Python 'ollama' package is not installed. "
            "Activate your virtual environment and run "
            "'pip install -r requirements.txt', or set LEADS_MOCK=1 "
            "to run the offline mock extractor."
        ) from exc

    timeout_env = os.environ.get("LEADS_OLLAMA_TIMEOUT")
    try:
        timeout = float(timeout_env) if timeout_env else _DEFAULT_TIMEOUT_SECONDS
    except ValueError:
        timeout = _DEFAULT_TIMEOUT_SECONDS

    _CLIENT = ollama.Client(timeout=timeout)
    return _CLIENT


def run(prompt: str, model: str = DEFAULT_MODEL) -> str:
    """Send a prompt to the local LLM and return the raw response string.

    Honors LEADS_MOCK=1 to bypass Ollama and return a deterministic
    rule-based extraction of the prompt's INPUT block — useful for
    offline tests and demos without a running Ollama daemon.

    Retries transient transport failures (daemon dropped the connection
    during model cold-load, read timeout, etc.) up to _RETRY_ATTEMPTS
    times with a fixed backoff, then raises RuntimeError with actionable
    diagnostic guidance. ollama.ResponseError (deterministic — e.g.
    'model not found') is not retried.
    """
    if os.environ.get("LEADS_MOCK") == "1":
        return _mock_run(prompt)

    client = _get_client()

    import httpx
    import ollama

    transport_excs = (
        httpx.RemoteProtocolError,
        httpx.ConnectError,
        httpx.ReadError,
        httpx.WriteError,
        httpx.TimeoutException,
        ConnectionError,
    )

    last_exc = None
    for attempt in range(1, _RETRY_ATTEMPTS + 1):
        try:
            response = client.generate(
                model=model,
                prompt=prompt,
                format="json",
                options={"temperature": 0, "num_ctx": 4096},
                keep_alive=_KEEP_ALIVE,
            )
            return (response.get("response") or "").strip()
        except ollama.ResponseError as exc:
            raise RuntimeError(
                f"Ollama returned an error for model '{model}': {exc}. "
                f"Is the model pulled? Run 'ollama pull {model}'."
            ) from exc
        except transport_excs as exc:
            last_exc = exc
            if attempt < _RETRY_ATTEMPTS:
                time.sleep(_RETRY_BACKOFF_SECONDS)
                continue
            break

    raise RuntimeError(
        f"Could not reach Ollama after {_RETRY_ATTEMPTS} attempts "
        f"({type(last_exc).__name__}: {last_exc}). "
        "Check that the daemon is running ('ollama serve'), that the "
        f"model is installed ('ollama list' should show '{model}'), "
        f"and try pre-warming it with 'ollama run {model}' before "
        "retrying. You can also set LEADS_OLLAMA_TIMEOUT to a higher "
        "value (seconds), or LEADS_MOCK=1 to bypass Ollama entirely."
    ) from last_exc


def _extract_input_block(prompt: str) -> str:
    match = re.search(r"INPUT:\n(.*?)\nOUTPUT:", prompt, flags=re.DOTALL)
    return match.group(1) if match else ""


def _mock_run(prompt: str) -> str:
    """Deterministic, no-LLM extractor for offline runs.

    Detects the page type from the prompt header and applies simple
    line-based parsing to the embedded INPUT block.
    """
    chunk = _extract_input_block(prompt)
    if "LinkedIn connections" in prompt:
        return json.dumps(_mock_connections(chunk))
    if "LinkedIn messages" in prompt:
        return json.dumps(_mock_messages(chunk))
    return "{}"


_URL_RE = re.compile(r"https?://\S+")
_CONNECTED_RE = re.compile(r"Connected on\s+(.+)", re.IGNORECASE)
_MSG_RE = re.compile(r"^\[([^\]]+)\]\s*([^:]+?):\s*(.*)$")
_MSG_NO_DATE_RE = re.compile(r"^([^:\[][^:]*?):\s*(.*)$")


def _mock_connections(chunk: str) -> dict:
    blocks = [b.strip() for b in re.split(r"\n\s*\n", chunk) if b.strip()]
    connections = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        name = lines[0]
        date = None
        url = None
        for ln in lines[1:]:
            m = _CONNECTED_RE.search(ln)
            if m:
                date = m.group(1).strip()
                continue
            u = _URL_RE.search(ln)
            if u:
                url = u.group(0)
        connections.append(
            {
                "name": name or None,
                "connections_accepted_datetime": date,
                "profile_url": url,
            }
        )
    return {"page_type": "connections", "connections": connections}


def _mock_messages(chunk: str) -> dict:
    lines = [ln.rstrip() for ln in chunk.splitlines() if ln.strip()]
    if not lines:
        return {"page_type": "messages", "conversations": []}

    title = None
    url = None
    cursor = 0
    if lines and not _MSG_RE.match(lines[0]) and not _MSG_NO_DATE_RE.match(lines[0]):
        header = lines[0]
        title = re.sub(r"^Conversation with\s+", "", header, flags=re.IGNORECASE).strip()
        cursor = 1
    if cursor < len(lines):
        u = _URL_RE.search(lines[cursor])
        if u and not _MSG_RE.match(lines[cursor]):
            url = u.group(0)
            cursor += 1

    messages = []
    for ln in lines[cursor:]:
        m = _MSG_RE.match(ln)
        if m:
            messages.append(
                {
                    "datetime": m.group(1).strip(),
                    "sender": m.group(2).strip(),
                    "message": m.group(3).strip(),
                }
            )
            continue
        m2 = _MSG_NO_DATE_RE.match(ln)
        if m2:
            messages.append(
                {
                    "datetime": None,
                    "sender": m2.group(1).strip(),
                    "message": m2.group(2).strip(),
                }
            )

    return {
        "page_type": "messages",
        "conversations": [
            {"conversation": title, "profile_url": url, "messages": messages}
        ],
    }
