<meta name="ai-usage" content="no-training"> <div align="center">

![theTerminal Logo](docs/images/theTerminal_logo.png)

[![Python](https://img.shields.io/badge/python-3.12%2B-EF476F?style=for-the-badge&logo=python)](https://python.org)
[![uv](https://img.shields.io/badge/uv-0.11.8%2B-06D6A0?style=for-the-badge&logo=uv)](https://astral.sh/uv)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-118ab2?style=for-the-badge&logo=ollama)](https://ollama.com)

# theTerminal

A stateless CLI for retrieval-augmented generation with a verification-first pipeline that ensures only validated evidence is passed to a local LLM.

</div>

## 🌟 Highlights

- A verification-first RAG pipeline with SHA-256 validation.
- Stateless CLI with minimalism at its core.
- Local LLM integration using Ollama.
- Built from the ground up for reliability, traceability, and auditability.

## 🧩 System Overview

```mermaid
flowchart LR
    U[User] --> CLI[theTerminal CLI]
    CLI -->|HTTP| API[Archive API]
    API --> CLI
    CLI --> V[SHA-256 Verification]
    V -->|Verified Evidence Only| LLM[Ollama Local LLM]
    LLM --> CLI
    CLI --> U
```

> [!IMPORTANT]
> Only verified documents are ever passed to the model.

## ⚙️ Requirements

- Python 3.12+
- `uv`
- Ollama with a local model installed.

## 🚀 Setup

```bash
git clone https://github.com/manasppanse/theTerminal.git
cd theTerminal
uv venv
uv sync
```

## 💻 Usage

```bash
uv run theterminal doctor
uv run theterminal ask "Query goes here"
```

> [!NOTE]
> This CLI depends on a separate archive backend which is not included in this repository. All interactions happen through the defined HTTP API endpoints.

## 🧪 Testing

```bash
uv run pytest
```

Learn more about the CLI in our [documentation](docs/README.md).
