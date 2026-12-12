# Real-Time Voice AI Agent (LiveKit Agents — Cloud API Pipeline)

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![LiveKit](https://img.shields.io/badge/Real--Time-LiveKit_Agents_1.5-00A8E8.svg)
![Deepgram](https://img.shields.io/badge/STT-Deepgram-13EF93.svg)
![ElevenLabs](https://img.shields.io/badge/TTS-ElevenLabs-000000.svg)
![Gemini](https://img.shields.io/badge/LLM-Google_Gemini-4285F4.svg)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)

A production-oriented **real-time outbound Voice AI Agent** built on **LiveKit Agents (`1.5+`)** using low-latency cloud speech and reasoning APIs (**Deepgram STT**, **Google Gemini LLM**, **ElevenLabs TTS**), **Silero VAD**, semantic turn detection, AI-Coustics noise cancellation, and deterministic tool-calling guardrails.

> Looking for the **100% local / offline** counterpart (Faster-Whisper STT + Piper TTS + Ollama with zero cloud API costs)? See [`local-livekit-plugins`](https://github.com/MohammedTahawy/local-livekit-plugins).

---

## Architecture

```mermaid
flowchart LR
    A[WebRTC / Telephony Audio] --> B[LiveKit Room + AI-Coustics Noise Cancellation]
    B --> C[Silero VAD + Turn Detector]
    C --> D[Deepgram Streaming STT]
    D --> E[Google Gemini LLM + Identity Guardrails]
    E -->|Tool Calls| F["@function_tool save_customer_data / EndCallTool"]
    E --> G[ElevenLabs Streaming TTS]
    G --> B
```

## Key Features
- **Full-Duplex Real-Time Voice Pipeline:** Orchestrates streaming speech-to-text (`Deepgram`), LLM reasoning (`Google Gemini`), and neural text-to-speech (`ElevenLabs`) over LiveKit WebRTC rooms with natural barge-in / interruption handling.
- **Audio Quality & Turn-Taking:** Integrates `Silero VAD`, LiveKit's multilingual turn-detector, `livekit-plugins-ai-coustics`, noise cancellation, and ambient `BackgroundAudioPlayer`.
- **Identity-Gated State Machine:** Enforces a strict verification gate (customer name + last 4 digits of National ID) before disclosing account details, handling 10 structured call branches (full/partial payment promises, disputes, callbacks, wrong numbers, third-party privacy protection, and escalation).
- **Structured Function Calling:** Logs verified call outcomes via `@function_tool` (`save_customer_data`) and gracefully terminates rooms via `EndCallTool`.
- **Automated Testing & Containerization:** Includes `pytest` async evaluation tests (`tests/`) and a production `Dockerfile`.

## Tech Stack
- **Voice Framework:** LiveKit Agents (`livekit-agents~=1.5`), WebRTC
- **Speech & Audio:** Deepgram (STT), ElevenLabs (TTS), Silero VAD, Turn Detector, AI-Coustics Noise Cancellation
- **LLM & Tooling:** Google Gemini, Python `asyncio`, `pytest-asyncio`, `ruff`, Docker

## Quick Start

```bash
git clone https://github.com/MohammedTahawy/livekit-voice-agent.git
cd livekit-voice-agent

# Install dependencies with uv
uv sync

# Configure API keys
cp .env.example .env.local

# Download VAD / turn-detector model weights
uv run python src/agent.py download-files

# Run in console or dev mode
uv run python src/agent.py console
uv run python src/agent.py dev
```

---
*Co-developed by [Mohamed Abdulhamid Tahawy](https://mohammedtahawy.github.io) (Cloud API pipeline alongside [local-livekit-plugins](https://github.com/MohammedTahawy/local-livekit-plugins)).*
