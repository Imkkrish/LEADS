# LEADS — Local-LLM extractor for LinkedIn page text

A small POC that extracts structured JSON from LinkedIn page text (Connections + Messages) using a local 4-bit Phi-3 Mini via Ollama. Runs in ~2–4 GB RAM, deterministic output, validated against a Pydantic schema.

## Layout

```
leads/        runner, prompts, schemas, chunker, validator, extractor, CLI
samples/      sample input + expected output for both page types
tests/        pytest suite (offline-by-default via mock runner)
```

## Setup

### 1. Install Ollama and pull the model

```bash
brew install ollama        # macOS — see ollama.com for Linux/Windows
ollama serve &             # background daemon
ollama pull phi3:mini      # ~2.3 GB Q4 quant
```

### 2. Install Python deps

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Run the samples

```bash
# Connections page
python -m leads.cli --type connections --input samples/connections_sample.txt

# Messages page
python -m leads.cli --type messages --input samples/messages_sample.txt
```

Output is pretty-printed JSON to stdout. Add `--out path.json` to write to file. Add `--model phi3:mini` (or any other Ollama tag) to swap models.

## Run without Ollama (offline mock mode)

The runner has a deterministic regex-based mock used by the test suite. It also lets you exercise the CLI without any LLM:

```bash
LEADS_MOCK=1 python -m leads.cli --type connections --input samples/connections_sample.txt
LEADS_MOCK=1 python -m leads.cli --type messages    --input samples/messages_sample.txt
```

Mock output for the bundled samples matches `samples/*_expected.json` exactly.

## Tests

```bash
# Default: offline (mock runner)
pytest tests/

# With a real Ollama daemon and phi3:mini pulled:
LEADS_MOCK= pytest tests/
```

The mock-mode tests assert full JSON equality against the expected fixtures. The schema-shape and missing-field tests pass under either runner.

## Output schemas

**Connections:**
```json
{
  "page_type": "connections",
  "connections": [
    {"name": "string|null", "connections_accepted_datetime": "string|null", "profile_url": "string|null"}
  ]
}
```

**Messages:**
```json
{
  "page_type": "messages",
  "conversations": [
    {
      "conversation": "string|null",
      "profile_url": "string|null",
      "messages": [{"sender": "string|null", "message": "string|null", "datetime": "string|null"}]
    }
  ]
}
```

## How determinism is enforced

| Concern | Mitigation |
|---|---|
| Model emits prose around JSON | Ollama `format="json"` constrained decoding |
| Same input → different output | `temperature=0`, `num_ctx=4096` |
| Hallucinated keys | Pydantic `extra="ignore"` strips unknown fields |
| Hallucinated values | Prompt rule: *"If a field is not literally present, return null. Do not invent."* |
| JSON parse failure | One retry with stricter suffix; raises `ValidationFailure` after second failure |

## Extending to a new page type

1. Add a Pydantic model in [leads/schemas.py](leads/schemas.py)
2. Add a prompt template + `render_*` helper in [leads/prompts.py](leads/prompts.py)
3. Add a chunker in [leads/chunker.py](leads/chunker.py)
4. Wire a new `extract_*` function in [leads/extractor.py](leads/extractor.py)
5. Add `--type` choice in [leads/cli.py](leads/cli.py) and a sample under [samples/](samples/)

## Known limits (POC scope)

- No dedup if the same record appears twice across overlapping chunks.
- Datetime strings are preserved verbatim; no ISO-8601 normalization.
- No substring-match anti-hallucination guard (planned next).
- HTML → text preprocessing is the caller's responsibility — this tool eats plain text.
- The mock runner is heuristic regex, not an LLM — sample fixtures were designed to round-trip cleanly through it; arbitrary new inputs need real Ollama.
