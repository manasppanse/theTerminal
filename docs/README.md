<meta name="ai-usage" content="no-training">

![theTerminal Logo](images/theTerminal_logo.png)

# Project Report for theTerminal

## I. Introduction & Purpose

`theTerminal` is a stateless, command-line interface designed for one-shot retrieval-augmented question answering. It is fully responsible for retrieving candidate documents from an external archive backend, validating them locally, and then submitting the validated corpus to a local LLM through Ollama for inference.

The motivation for this project was answering a simple question: _Can the retrieved evidence alone guarantee a trustworthy model output ?_ While traditional RAG systems often rely on relevance as a proxy for accuracy, this explores a Verification-first RAG architecture. In this, data integrity is part of the underlying pipeline rather than assumed at a model level.

The system is intentionally constrained in scope:

1. Support one-shot archive querying with fine-grained control over evidence handling.
2. Avoid a persistent state.
3. Ensure explicit control over which evidence is passed to the model.

## II. System Overview & Architecture

```mermaid
flowchart LR
    U[👤 User] --> C[🖥️ CLI]

    C --> S[🔎 theArchives API]
    S --> R[📄 Raw Document Bytes]

    R --> V[🛡️ SHA-256 Verification Gate]

    V -->|PASS| E[✅ Verified Evidence]
    V -->|FAIL| X[⛔ Abort]

    E --> L[🧠 Ollama LLM]
    L --> O[📤 Response]
    O --> C
```

The system consists of four runtime components:

- CLI: Command orchestration and terminal output.
- theArchives: The external backend for search and raw document retrieval.
- Verification: SHA-256-based document validation.
- Ollama: Local LLM inference server.

> [!NOTE]
> This repository contains the CLI and its integration logic only. `theArchives` remains an external dependency. This system enforces strict separation between the retrieval and inference layers, ensuring that the model receives only the verified evidence.

## III. Execution Flow

### `ask`

```bash
uv run theterminal ask "What happened recently between US and Iran ?"
```

1. Validate and normalize the query.
2. Request candidate hits from `/vectors/query`.
3. Normalize search hits and deduplicate document identifiers.
4. Fetch raw bytes from `/raw/{doc_id}`.
5. Validate each document before corpus construction.
6. Submit the accepted corpus to Ollama.
7. Render the answer and optional source identifiers (if enabled).

### End-to-End Pipeline

```mermaid
sequenceDiagram
    participant U as User
    participant C as CLI
    participant A as theArchives
    participant V as Verification
    participant O as Ollama

    U ->> C: ask "query"
    C ->> A: GET /vectors/query?q=...&limit=...
    A -->> C: candidate hits
    loop each unique doc_id
        C ->> A: GET /raw/{doc_id}
        A -->> C: raw bytes
        C ->> V: verify SHA-256(doc) == doc_id
        V -->> C: accept or reject
    end
    C ->> O: prompt with accepted corpus
    O -->> C: answer
    C -->> U: rendered output
```

### `doctor`

```bash
uv run theterminal doctor
```

The `doctor` command verifies all requirements like archive reachability, authentication behaviour, `/health` API, `/vectors/query` compatibility, API key matching, Ollama reachability, and model availability.

## IV. Evaluation & Behavior

| Current Behaviour                                      | Fallback Behaviour                                     |
| ------------------------------------------------------ | ------------------------------------------------------ |
| One-shot querying through `ask`.                       | Empty queries are rejected.                            |
| Provide diagnosis through `doctor`.                    | Archive and Ollama failures surface as command errors. |
| Normalizes variable vector-search response shapes.     | Unsupported API response shapes fail fast.             |
| Validates document deterministically before inference. | Validation failure triggers a tamper alert and exits.  |

## V. Challenges & Limitations

1. Live execution depends on a compatible archive deployment like `theArchives`, which is not included in the repository.
2. The current stateless design does not support multi-turn conversations.
3. Client code must handle inconsistent vector response shapes.
4. CLI does not persist sessions or cache previously retrieved documents.

## VI. Future Work

1. Adding multi-turn interactions with bounded context management.
2. Caching of previously validated documents for faster response times.
3. Improve handling of large or overlapping evidence sets.

## VII. Conclusion

Overall, `theTerminal` successfully implements a very compact verification-first RAG pipeline around an external archive service & a local LLM runtime. Its main contribution is to treat evidence validation as a system requirement rather than an informal prompt constraint.

## VIII. References

- [Technical Documentation](README.md)
- [Ask Command](../src/theterminal/commands/ask.py)
- [Doctor Command](../src/theterminal/commands/doctor.py)
- [Archive API Layer](../src/theterminal/api.py)
- [Verification Layer](../src/theterminal/verify.py)
- [LLM Layer](../src/theterminal/llm.py)