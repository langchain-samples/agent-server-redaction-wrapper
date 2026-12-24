# Local Agent Server input redaction demo

Save `agent.py`, `wrapper.py`, `langgraph.json`, and `verify.py` in one directory. Use Python 3.13 and uv. Set `OPENAI_API_KEY` in your environment for direct OpenAI access and optionally set `DEMO_MODEL` to a chat model you can use (default `gpt-6.1-sol`).

For the [LangSmith LLM Gateway](https://docs.langchain.com/langsmith/llm-gateway-first-request), set `OPENAI_BASE_URL` to `https://gateway.smith.langchain.com/v1`, use your workspace-scoped LangSmith API key as `OPENAI_API_KEY`, and set `DEMO_MODEL` to a model ID listed by the gateway for your workspace.

From the demo directory:

```sh
LANGSMITH_TRACING=false uv run --no-project --python 3.13 \
  --with 'langgraph-cli[inmem]==0.4.43' --with 'langgraph-api==0.20.7' \
  --with 'langgraph==1.3.6' --with 'deepagents==0.7.56' \
  --with 'langchain-openai==1.8.11' langgraph dev --no-browser --no-reload
```

In a second terminal, optionally run the smoke test from the same directory:

```sh
uv run --no-project --python 3.13 python verify.py
```

`agent.py` exports a real Python Deep Agent created with `create_deep_agent()`. `langgraph.json` registers the wrapper factory instead of the agent directly. The wrapper redacts text locally before handing the messages to the unchanged agent. The smoke test makes three live model calls: one threadless run and two turns on a new thread. It checks the returned message history and a nonempty model reply, not the exact reply wording.

Use synthetic input only. The regex covers one identifier format in text messages. The wrapper does not redact the run request before queueing or guarantee that raw input is absent from checkpoints, traces, or other storage. It does not test streaming, existing checkpoints, or interrupt/resume. `LANGSMITH_TRACING=false` disables SDK tracing, not gateway-side tracing.
