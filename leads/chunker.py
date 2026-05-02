import re

CONNECTIONS_PER_CHUNK = 8

_CONVERSATION_SEPARATOR = re.compile(r"^\s*={3,}\s*$", re.MULTILINE)


def chunk_connections(text: str, per_chunk: int = CONNECTIONS_PER_CHUNK) -> list[str]:
    """Split a connections page into chunks of N record blocks each.

    Records are assumed to be separated by one or more blank lines.
    """
    blocks = [b.strip() for b in re.split(r"\n\s*\n+", text) if b.strip()]
    if not blocks:
        return []
    chunks = []
    for i in range(0, len(blocks), per_chunk):
        chunks.append("\n\n".join(blocks[i : i + per_chunk]))
    return chunks


def chunk_messages(text: str) -> list[str]:
    """Split a messages page into one chunk per conversation.

    Conversations in the input are separated by a line of '===' or
    longer. Empty segments are dropped.
    """
    parts = _CONVERSATION_SEPARATOR.split(text)
    return [p.strip() for p in parts if p.strip()]
