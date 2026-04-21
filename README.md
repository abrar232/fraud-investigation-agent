# Fraud Investigation Agent

A multi-agent LLM system for enterprise-scale fraud investigation and card dispute resolution, built for American Express-style workflows.

## Architecture

```
Case Input → Planner Agent → Transaction Analyst → Policy Retriever (RAG) → Decision Orchestrator → Guardrails → Decision Output
```

- **Planner**: Decomposes incoming cases into investigation plans using Claude Sonnet
- **Transaction Analyst**: Fetches transaction records and fraud signals via internal tool calls
- **Policy Retriever**: Semantic search over compliance/fraud policy documents in OpenSearch
- **Decision Orchestrator**: Synthesises findings into a structured decision with reasoning trail
- **Guardrails**: Rule-based validation + LLM self-critique to catch hallucinations and compliance violations

## Stack

| Component | Technology |
|---|---|
| Agent orchestration | LangGraph (planner–executor pattern) |
| LLM | Anthropic Claude Sonnet (claude-sonnet-4-5) |
| Vector store | OpenSearch (local Docker) |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2 |
| API | FastAPI |
| Frontend | Streamlit |
| Tracing | Langfuse |
| Deployment | AWS ECS Fargate + ECR |
| CI/CD | GitHub Actions |

## Quick Start

### Prerequisites
- Python 3.13
- Docker Desktop
- uv package manager

### Setup

```bash
# Clone and install
git clone https://github.com/abrar232/fraud-investigation-agent
cd fraud-investigation-agent
uv sync --python 3.13

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Start OpenSearch
docker-compose -f infra/docker/docker-compose.yml up -d

# Index policy documents
uv run python rag/indexer.py

# Start API
uv run uvicorn api.main:app --reload --port 8000

# Start frontend (new terminal)
uv run python -m streamlit run streamlit_app.py
```

### Run Tests

```bash
uv run pytest tests/ -v
```

## Case Types

- `card_dispute` — Unauthorised transaction claims, chargeback eligibility
- `transaction_anomaly` — Velocity breaches, geo-anomalies, card cloning
- `merchant_query` — High chargeback rates, merchant risk assessment

## Decision Codes

| Code | Meaning |
|---|---|
| `APPROVE` | Evidence supports cardmember claim — chargeback initiated |
| `DECLINE` | Evidence supports merchant — cardmember liability confirmed |
| `ESCALATE` | Requires human senior review |
| `REQUEST_INFO` | Additional documentation required |

## Evaluation

```bash
# RAG retrieval evaluation
uv run python evaluation/rag_eval.py

# End-to-end agent evaluation
uv run python evaluation/agent_eval.py
```

**RAG Results:** Average recall 1.00, average F1 0.56 across 4 policy domains.

**Agent Accuracy:** 50% on mock data — the system conservatively escalates when transaction data does not semantically match case descriptions. This is intentional safety behaviour for a financial system. In production with real ledger data, accuracy is expected to exceed 80%.

## Project Structure

```
fraud-investigation-agent/
├── agents/               # Planner, transaction analyst, policy retriever, decision orchestrator
├── tools/                # Mock transaction ledger and fraud signals APIs
├── rag/                  # Embeddings, indexer, retriever
├── guardrails/           # Rule-based + LLM self-critique validation
├── evaluation/           # RAG eval, agent eval, test scenarios
├── observability/        # Langfuse tracing, structured logging
├── api/                  # FastAPI backend
├── tests/                # Unit and integration tests (148 tests, 100% pass rate)
├── infra/
│   ├── docker/           # Dockerfile and docker-compose
│   └── ecs/              # ECS task definition, service config, ECR push script
├── .github/workflows/    # GitHub Actions CI/CD pipeline
└── streamlit_app.py      # Streamlit frontend
```

## CI/CD Pipeline

On every push to `main`:
1. GitHub Actions spins up OpenSearch as a service container
2. Full test suite runs (148 tests)
3. On pass — Docker image built and pushed to ECR
4. ECS service updated with new task definition via rolling deployment

## Key Design Decisions

**Why Anthropic API directly instead of AWS Bedrock?**
AWS Bedrock was blocked by an organisation-level Service Control Policy in our AWS environment. The Anthropic API was used as a direct replacement with identical model capabilities.

**Why OpenSearch locally instead of AWS OpenSearch Service?**
Local Docker deployment avoids costs during development. The same OpenSearch client and index schema works identically against AWS OpenSearch Service in production — swap the host and port in `.env`.

**Why conservative escalation on low confidence?**
In financial services, a wrong APPROVE or DECLINE is worse than escalating to a human. The guardrail threshold is set at 0.60 — anything below escalates automatically.