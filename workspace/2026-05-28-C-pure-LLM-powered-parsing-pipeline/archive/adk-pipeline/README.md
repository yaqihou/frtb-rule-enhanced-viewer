# Archived ADK Pipeline

This folder preserves the abandoned ADK/LiteLLM runtime experiment.

Reason for archival:

- Framework runtime behavior was less stable than the project needs.
- Live parsing required too much endpoint/runtime-specific debugging.
- The active Stage 2 direction is now agent plus coding-harness orchestration, with repo code limited to deterministic task generation, provenance linking, merge, validation, and comparison.

Archived files:

- `adk_runtime.py.txt`
- `test_adk_runtime.py.txt`

Do not import these files from active source or tests.
