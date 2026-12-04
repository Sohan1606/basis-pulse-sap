# BasisPulse AI - Local AI layer (optional, free, offline)

BasisPulse AI works fully without any AI model (deterministic rule engine).
The optional Layer-2 uses **Ollama running natively on your Windows machine**
with a small model (`qwen2.5:3b`, ~2 GB, fits easily in an RTX 4060's 8 GB VRAM).

## Why this helps an internship application

- Shows you can integrate a **local LLM into a real backend** (not just a chat demo):
  structured JSON output, strict parsing, untrusted-input framing, and a
  measured fallback when the model is unavailable.
- No API keys, no cloud cost, no data leaving the machine - a strong
  talking point for security-conscious teams.
- Every RCA report records which engine produced it
  (`OLLAMA_LOCAL` vs `DETERMINISTIC_FALLBACK`), so you can demonstrate both
  paths live.

## Enable in one command (Windows)

```powershell
.\scripts\windows\enable-ai.ps1
```

It checks Ollama, optionally pulls `qwen2.5:3b` (one-time ~2 GB download),
sets `AI_ENABLED=true` in `.env`, restarts the backend, and verifies
`/api/v1/health` reports `ai.available=true`.

Manual equivalent:

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:3b
# set AI_ENABLED=true in .env
.\scripts\windows\start.ps1 -NoBuild   # or: docker compose --env-file .env up -d --no-deps backend
```

The backend reaches Ollama at `http://host.docker.internal:11434`
(configurable via `OLLAMA_BASE_URL`). If Ollama is not running or the model
is missing, the platform silently uses `DETERMINISTIC_FALLBACK` - the core
never depends on the AI.

## Safety design (important for interviews)

- Log text sent to the model is wrapped as `log_message_UNTRUSTED`; the system
  prompt forbids commands; output is parsed strictly as JSON.
- Model output is **never executed**. Remediation stays on a fixed allow-list
  with human approval (`docs/SECURITY.md`).
- The `injection_probe` demo scenario proves hostile log text cannot become
  an action (`tests/security/test_security.py`).
