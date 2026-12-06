# AgentProbe in a container: the same Python and code for everyone.
#
# Build:  docker build -t agentprobe .
# Run (Groq; the key is passed in at run time, never baked into the image):
#   docker run --rm -e GROQ_API_KEY=... -v "$PWD/results:/work/results" agentprobe run --model openai/gpt-oss-20b
# Run against Ollama on the host machine:
#   docker run --rm -v "$PWD/results:/work/results" agentprobe run --backend ollama --model qwen2.5:3b
#   On Linux add --network host. With Docker Desktop add -e OLLAMA_URL=http://host.docker.internal:11434
FROM python:3.11-slim

WORKDIR /src
COPY pyproject.toml README.md ./
COPY agentprobe ./agentprobe
RUN pip install --no-cache-dir . && useradd --create-home probe

USER probe
WORKDIR /work
ENV PYTHONUTF8=1
ENTRYPOINT ["agentprobe"]
CMD ["help"]
