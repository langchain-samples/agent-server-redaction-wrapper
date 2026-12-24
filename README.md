# Agent Server input redaction wrapper

Wrap an existing compiled Python LangGraph without editing the agent or its checked-in `langgraph.json`. The example uses a real Deep Agent, but the wrapper only relies on the compiled graph and its text-chat `messages` interface.

### Run the demo

Use Python 3.13 and uv. Set `OPENAI_API_KEY` for direct OpenAI access and optionally set `DEMO_MODEL` (default `gpt-6.1-sol`). For the [LangSmith LLM Gateway](https://docs.langchain.com/langsmith/llm-gateway-first-request), set `OPENAI_BASE_URL` to `https://gateway.smith.langchain.com/v1`, use your workspace-scoped LangSmith API key as `OPENAI_API_KEY`, and set `DEMO_MODEL` to an available Gateway model ID.

From this directory, generate the deployment config and start Agent Server:

```sh
uv run --no-project --python 3.13 python -m redaction_wrapper.configure langgraph.json
LANGSMITH_TRACING=false uv run --no-project --python 3.13 --with . \
  --with 'langgraph-cli[inmem]==0.4.43' --with 'langgraph-api==0.20.7' \
  --with 'langgraph==1.3.6' --with 'deepagents==0.7.56' \
  --with 'langchain-openai==1.8.11' langgraph dev --config langgraph.redacted.json \
  --no-browser --no-reload
```

In a second terminal, optionally run the smoke test:

```sh
uv run --no-project --python 3.13 python verify.py
```

It makes three live model calls: one threadless run and two turns on a new thread. It checks the returned redacted message history and successful model replies without requiring exact reply wording.

### Apply it in a deployment pipeline

1. Build the `agent-server-redaction-wrapper` wheel from this repo and make it available to your build, for example through a private package index. The example does not publish it to a package index.
2. In an application staging checkout, run `python -m redaction_wrapper.configure langgraph.json --wrapper-dependency 'agent-server-redaction-wrapper==0.1.0'` with the package installed in the build environment.
3. Deploy with the generated `langgraph.redacted.json` and `_langgraph_redaction.py` alongside the original app files. Use the generated config rather than the team's original config. Delete both generated files before regenerating.

The generator preserves graph IDs and other config settings. Each generated factory loads its own original `module:export` or `./file.py:export`, then adds it as a subgraph after the redaction node. Use a dotted module target for graphs that need package-relative imports. The app's original dependency and graph configuration files are not changed. The deployment pipeline is responsible for requiring the generated config rather than letting callers deploy the original one.

### Scope

Targets must export compiled Python `StateGraph` objects, not factories or JavaScript graphs. The outer graph only exposes `messages`; it does not preserve custom input or output fields, such as structured responses. The node rejects empty message input and non-text human messages. It recognizes one synthetic identifier format, so use synthetic data only.

The wrapper does not redact the raw request before Agent Server queues it or guarantee that raw input is absent from checkpoints, traces, or other storage. Streaming, existing checkpoints, and interrupt/resume are outside this example. `LANGSMITH_TRACING=false` disables SDK tracing, not Gateway tracing.
