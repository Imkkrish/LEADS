from .chunker import chunk_connections, chunk_messages
from .prompts import render_connections, render_messages
from .runner import DEFAULT_MODEL, run
from .schemas import ConnectionsPage, MessagesPage
from .validator import ValidationFailure, parse


def _extract_chunk(prompt_fn, model_cls, chunk: str, model: str):
    raw = run(prompt_fn(chunk, retry=False), model=model)
    try:
        return parse(raw, model_cls)
    except ValidationFailure:
        raw = run(prompt_fn(chunk, retry=True), model=model)
        return parse(raw, model_cls)


def extract_connections(text: str, model: str = DEFAULT_MODEL) -> dict:
    chunks = chunk_connections(text)
    all_connections = []
    for chunk in chunks:
        page = _extract_chunk(render_connections, ConnectionsPage, chunk, model)
        all_connections.extend(page.connections)
    merged = ConnectionsPage(connections=all_connections)
    return merged.model_dump()


def extract_messages(text: str, model: str = DEFAULT_MODEL) -> dict:
    chunks = chunk_messages(text)
    all_conversations = []
    for chunk in chunks:
        page = _extract_chunk(render_messages, MessagesPage, chunk, model)
        all_conversations.extend(page.conversations)
    merged = MessagesPage(conversations=all_conversations)
    return merged.model_dump()
