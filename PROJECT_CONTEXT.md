# InferGate — Master Project Context & Development Instructions

## 1. Project identity

**Project name:** InferGate

**Full title:** InferGate: Learning-Based LLM Routing & Inference Infrastructure

**Project category:** AI Infrastructure, Machine Learning, Backend Engineering, ML Systems, Developer Tools

**Project type:** Open-source developer infrastructure with potential commercial applications.

**Developer:** Suraj Meruva

**Organization:** Orbis Systems

**Current release status as of 31 December 2026** — InferGate v0.1.0 is published under Apache 2.0 at `fb6eaf1`. All four hosted jobs passed on the tagged commit. The public package includes source, documentation and aggregate benchmarks. The derived routing checkpoint stays private, with local regeneration documented. Manual selection is recommended and learned routing remains experimental. See [GitHub release](https://github.com/surajmeruva0786/infer-gate/releases/tag/v0.1.0).

**Next release** — v0.2.0 plans a local browser playground. The [study-app fixture](examples/study_app.py) and [frontend brief](FRONTEND_BRIEF.md) ground the browser workflow in the released manual API. The next implementation milestone is authenticated backend and aggregate request status, followed by the chat interface and release checks. Manual selection remains the recommended path. See the [v0.2.0 roadmap](ROADMAP.md#v020--local-frontend-and-operations).

Follow the [10-day roadmap](ROADMAP.md) and [approved plan](PLAN.md) where they supersede this original brief. See [setup and resume instructions](DEVELOPMENT.md), [implemented architecture](ARCHITECTURE.md), [model card](MODEL_CARD.md) and [changelog](CHANGELOG.md).

---

## 2. About me and my objectives

I am a B.Tech Data Science and Artificial Intelligence student at IIIT Naya Raipur with a CGPA of 9.01.

I have previous experience in:

- Artificial intelligence and machine learning.
- Deep learning and computer vision.
- LLMs, RAG and fine-tuning.
- Python and C++.
- Full-stack development.
- React, TypeScript and Next.js.
- FastAPI and Flask.
- PostgreSQL, Firebase and Redis.
- Research projects and academic papers.
- Client-facing software development.
- Open-source development.

However, many of my previous projects are incomplete prototypes. I want to change this completely.

I am rebuilding my engineering portfolio to target highly competitive internships and future full-time opportunities at:

- MAANG and other major technology companies.
- AI research organizations.
- AI infrastructure companies.
- High-quality AI startups.
- International technology companies.
- ML engineering and software engineering teams.

I do not want another generic AI wrapper or chatbot project.

I want InferGate to demonstrate serious engineering capabilities, custom machine learning, strong computer science fundamentals, real-world usefulness and measurable performance.

I am willing to acquire genuine users, work with external developers, collect feedback and maintain this project after its initial release.

The project should eventually be impressive enough to serve as the primary flagship engineering project on my resume.

---

## 3. Available resources and constraints

### Verified Windows environment · 17 December 2026

Windows is the primary v0.1 machine. The Intel Xeon W-2133 has six cores, with 15.7 GiB usable system RAM. The NVIDIA Quadro P1000 has 4,096 MiB dedicated memory and driver 581.80. System PyTorch and llama.cpp both exercised CUDA. Drive F had about 929 GB free at setup. Local assets and results live in `F:\infergate-data` outside the repository.

### Original machine assumptions (superseded for v0.1)

#### Primary development machine

- MacBook.
- Used for software development.
- Architecture design.
- Frontend and backend development.
- GitHub management.
- Deployment.
- Documentation.
- Testing.

#### Secondary machine

- Windows PC.
- GPU: Exact model currently unknown.
- GPU VRAM: 4 GB.
- System RAM: 16 GB.
- CPU: Exact model currently unknown.
- CUDA compatibility is not yet confirmed.

The secondary machine will be used for:

- Machine learning model training.
- Dataset preparation.
- Benchmarking.
- Optional local model inference.

Do not assume that I have access to a high-end NVIDIA GPU.

The core machine learning pipeline should also support CPU training as a fallback.

### Time constraints

I have a limited remaining ChatGPT Plus subscription period and am simultaneously planning three major portfolio projects:

1. InferGate.
2. FileTract 2.0.
3. RepoTrace.

InferGate is the highest-priority project.

The v0.1 deadline is **26 December 2026 at 10 PM IST**. The [daily schedule](ROADMAP.md) allocates 42 active hours over 17–26 December, including weekends. Allow extra machine time for inference and benchmarking. Longer-term product work continues after this milestone.

### Financial constraints

- Prefer free and open-source tools.
- Prefer free-tier infrastructure where practical.
- Minimize paid cloud services.
- Do not assume access to paid LLM APIs.
- ChatGPT Plus does not provide API credits.
- Any paid dependency must be discussed with me first.
- Design the system so developers can bring their own provider API keys.

---

## 4. Problem statement

Modern AI applications often integrate directly with individual LLM providers.

This introduces several problems:

- Developers become dependent on a single provider.
- Expensive models are unnecessarily used for simple tasks.
- Smaller models may be selected for tasks they cannot solve reliably.
- Provider outages can make applications unavailable.
- API rate limits cause application failures.
- Repeated requests increase inference costs.
- Developers lack visibility into model performance.
- Monitoring cost, latency and quality across providers is difficult.
- Choosing the best model for a particular request requires manual effort.
- Integrating multiple providers increases engineering complexity.

Most applications select a fixed language model regardless of the complexity or nature of the incoming request.

This creates an inefficient trade-off between inference cost, response quality and latency.

InferGate aims to address this problem.

---

## 5. Project vision

InferGate is an intelligent middleware platform that sits between AI applications and language model providers.

Instead of developers directly selecting and calling a particular LLM, they send their requests to InferGate through a unified API.

InferGate intelligently determines which available model should process the request based on:

- Expected response quality.
- Estimated inference cost.
- Expected latency.
- Task characteristics.
- Provider availability.
- Model capabilities.
- User-defined preferences and constraints.

The platform also provides:

- Multi-provider API compatibility.
- Automatic provider failover.
- Response caching.
- Request monitoring.
- Usage analytics.
- Cost estimation.
- Quality evaluation.
- Developer-friendly integration.

The main differentiating component is a custom-trained machine learning router that predicts model suitability for incoming requests.

InferGate must not be merely a collection of API integrations.

Its core engineering contribution is the learning-based routing system and its reproducible evaluation.

---

## 6. Target users

Primary users:

- AI application developers.
- AI startups.
- Software engineers.
- Independent developers.
- Hackathon participants.
- Open-source AI projects.
- Students developing LLM applications.
- Organizations using multiple LLM providers.

Example use cases:

### Use case 1: Cost optimization

A developer builds an AI application that handles thousands of requests.

Some requests require advanced reasoning, while others only require classification, formatting or simple summarization.

InferGate attempts to route simpler requests toward lower-cost models and harder requests toward more capable models.

### Use case 2: Reliability

A provider becomes unavailable or reaches its rate limit.

InferGate automatically attempts an eligible alternative provider according to the configured fallback policy.

### Use case 3: Unified integration

A developer wants to experiment with multiple LLM providers without rewriting the application.

InferGate provides a unified API interface.

### Use case 4: Monitoring

A developer wants to understand:

- Which models are being used.
- How much inference costs.
- How long responses take.
- Which requests fail.
- How routing decisions affect performance.

InferGate provides the relevant metrics.

### Use case 5: Local and cloud inference

In future versions, developers can use local open-weight models for suitable requests and cloud models for more demanding tasks.

---

## 7. Existing solutions and research references

Relevant projects and research to study include:

- RouteLLM: https://github.com/lm-sys/RouteLLM
- LiteLLM: https://github.com/BerriAI/litellm
- OpenRouter: https://openrouter.ai/
- Portkey: https://portkey.ai/
- vLLM: https://github.com/vllm-project/vllm
- Ollama: https://github.com/ollama/ollama
- Hugging Face Transformers: https://github.com/huggingface/transformers

Study these projects to understand:

- Existing routing strategies.
- Provider abstraction.
- API compatibility.
- Model serving.
- Inference optimization.
- Monitoring.
- Error handling.
- Performance benchmarking.

Do not blindly clone existing products.

InferGate should develop its own independently implemented routing and evaluation components.

Do not claim that InferGate introduces the world's first intelligent LLM router.

Its potential differentiator is an experimentally evaluated, configurable, resource-efficient routing system that balances quality, cost and latency across supported providers.

Verify current documentation, model availability, pricing and licenses before implementing integrations.

---

## 8. High-level system architecture

The proposed architecture is:

```text
                 CLIENT APPLICATIONS
                          |
                          v
              OpenAI-Compatible REST API
                          |
                          v
          Authentication and Request Validation
                          |
                          v
              Rate Limiting / Cache Lookup
                          |
                          v
                 Routing Orchestrator
                          |
             +------------+------------+
             |                         |
             v                         v
       Feature Extraction       Model Registry
             |                         |
             v                         |
       Embedding Encoder               |
             |                         |
             v                         |
      Trained Neural Router <----------+
             |
             v
       Routing Policy Engine
             |
    +--------+---------+---------+
    |                  |         |
    v                  v         v
 Provider A       Provider B   Local Model
    |                  |         |
    +--------+---------+---------+
             |
             v
       Response Normalization
             |
             v
       Metrics and Observability
             |
             v
         Client Response
```

Supporting components:

```text
PostgreSQL / SQLite
    - Users and API keys
    - Model metadata
    - Request statistics
    - Routing decisions
    - Evaluation records

Redis (optional initially)
    - Request cache
    - Rate limiting
    - Temporary provider state

ML Pipeline
    - Dataset preparation
    - Feature extraction
    - Router training
    - Model evaluation
    - Checkpoint management

Developer Dashboard
    - Request analytics
    - Cost analytics
    - Latency analytics
    - Model usage
    - Routing decisions
    - Error monitoring
```

This architecture is a proposal. Before implementation, review whether it can be simplified further for the initial version.

Avoid unnecessary microservices.

Prefer a well-structured modular monolith for the MVP.

---

## 9. Core machine learning contribution

### 9.1 Objective

Train a small neural network that predicts how suitable a candidate language model is for a particular incoming request.

The model should help the routing engine determine whether a lower-cost model is sufficient or whether a more capable model is needed.

The router must be trained using actual examples and evaluated on held-out data.

A hard-coded if-else routing system alone is not acceptable as the final machine learning contribution.

### 9.2 Initial model architecture

Proposed architecture:

```text
Incoming prompt
      |
      v
Pretrained lightweight text encoder
      |
      v
Prompt embedding
      |
      +---- Additional numerical features
      |
      v
Feature concatenation
      |
      v
Fully connected layer
      |
      v
Activation + Dropout
      |
      v
Fully connected layer
      |
      v
Predicted model quality / preference
      |
      v
Routing policy
```

Proposed starting configuration:

- Encoder: MiniLM or another lightweight sentence embedding model.
- Embedding dimension: Approximately 384, depending on the encoder.
- Router: Multi-layer perceptron.
- Hidden dimensions: 128 and 64 as an initial experiment.
- Activation: ReLU or GELU.
- Regularization: Dropout.
- Framework: PyTorch.
- Optimizer: AdamW.
- Training hardware: CPU or 4 GB GPU.
- Checkpoint format: PyTorch, with ONNX export as a potential later optimization.

These are proposed starting hyperparameters, not finalized research decisions.

Use experiments to determine the appropriate architecture.

### 9.3 Input features

Potential features include:

- Semantic prompt embedding.
- Prompt length.
- Estimated input token count.
- Number of messages.
- Presence of code.
- Presence of mathematical expressions.
- Requested response format.
- Requested maximum output tokens.
- Task category.
- Candidate model identity, if using a model-conditioned architecture.

Start with prompt embeddings and a small number of reliable features.

Avoid creating arbitrary features that cannot be justified experimentally.

### 9.4 Training target

The initial implementation may use either:

**Option A: Pairwise routing**

Predict whether a lower-cost model is likely to perform sufficiently well compared with a stronger model.

This is the preferred MVP approach because it is easier to train and evaluate using public preference datasets.

**Option B: Model quality prediction**

Predict the expected quality of each candidate language model independently.

This supports more flexible multi-model routing but requires suitable per-model training labels.

Begin with Option A unless the available data strongly supports Option B.

Do not assume that labels from one model pair automatically generalize to arbitrary models or providers.

### 9.5 Routing policy

The trained model should inform the routing policy rather than blindly control it.

For a candidate model \(m\), a possible utility function is:

\[
U(m,x)=\alpha Q(m,x)-\beta C(m,x)-\gamma L(m,x)
\]

Where:

- \(x\): Incoming request.
- \(Q\): Predicted response quality.
- \(C\): Estimated normalized cost.
- \(L\): Estimated normalized latency.
- \(\alpha,\beta,\gamma\): Configurable preferences.

The selected model is the eligible model with the highest estimated utility, subject to constraints.

Possible constraints:

- Required model capabilities.
- Provider availability.
- Maximum estimated cost.
- Maximum context length.
- Minimum acceptable predicted quality.
- User-selected routing policy.
- Supported response modalities.

Normalize metrics appropriately before combining them.

For the pairwise MVP, use a calibrated routing threshold to decide between the cheaper and stronger model.

Expand to a multi-objective utility policy when reliable model-level predictions are available.

### 9.6 Routing modes

Eventually support:

- Quality-first.
- Cost-first.
- Speed-first.
- Balanced.
- Manual model selection.
- Custom budget-based routing.

For the MVP, implement balanced routing and manual model selection first.

---

## 10. Dataset preparation and training

### 10.1 Candidate data sources

Investigate:

- Public preference datasets associated with RouteLLM.
- Licensed Chatbot Arena preference data.
- Public benchmark datasets containing model-generated answers.
- Task-specific question-answer datasets.
- Small custom evaluation datasets generated using supported models.

Do not download arbitrary datasets without checking their licenses and suitability.

The initial dataset should ideally contain:

- User prompts.
- Candidate model identifiers.
- Model responses, where available.
- Preference labels or objective task scores.
- Task categories, where available.

### 10.2 Dataset size

Initial target:

- Approximately 5,000–20,000 examples if suitable data is available.
- Smaller datasets are acceptable for validating the training pipeline.
- Expand only if additional data improves the experimental design.

Do not prioritize dataset size over label quality.

### 10.3 Dataset schema

Possible schema:

```json
{
  "sample_id": "example-001",
  "prompt": "Example user request",
  "task_category": "reasoning",
  "model_a": "candidate-model-a",
  "model_b": "candidate-model-b",
  "response_a": "Example response",
  "response_b": "Example response",
  "preference": "model_a",
  "source": "dataset-name"
}
```

Adapt this schema to the actual data source.

### 10.4 Preprocessing

Implement:

- Missing-data handling.
- Duplicate removal.
- Invalid-label filtering.
- Model identifier normalization.
- Task metadata extraction.
- Embedding generation.
- Feature scaling.
- Reproducible dataset splitting.

Store dataset version information.

Avoid data leakage between training and evaluation.

Where possible, group related prompts and near-duplicates into the same partition.

### 10.5 Dataset split

Suggested initial split:

- Training: 70%.
- Validation: 15%.
- Testing: 15%.

Depending on the dataset structure, use grouped splitting or a separate benchmark dataset instead.

The test set must not be used to tune the routing threshold.

### 10.6 Training pipeline

The training pipeline should support:

- Configurable hyperparameters.
- Fixed random seeds.
- CPU and GPU execution.
- Cached embeddings.
- Training and validation metrics.
- Checkpoint saving.
- Early stopping.
- Experiment configuration logging.
- Reproducible inference.
- Evaluation against baselines.

If GPU compatibility is unavailable, use CPU training with frozen pretrained embeddings.

Training the small neural router does not require a large GPU.

### 10.7 Baseline models

Compare the neural router against:

1. Always select the lower-cost model.
2. Always select the stronger model.
3. Random routing.
4. Rule-based routing.
5. Logistic regression.
6. Custom neural router.

A simpler model may outperform the neural network.

If that happens, report the result honestly and investigate why.

The project should demonstrate scientific reasoning, not force a predetermined result.

### 10.8 Required training outputs

- Trained model checkpoint.
- Training configuration.
- Dataset preparation scripts.
- Dataset description.
- Training curves.
- Validation metrics.
- Held-out test metrics.
- Baseline comparison.
- Threshold analysis.
- Reproducibility instructions.
- Model limitations documentation.

---

## 11. Evaluation and benchmarking

Evaluation is one of the most important parts of this project.

A working application without meaningful evaluation is not sufficient.

### 11.1 ML evaluation metrics

Measure applicable metrics such as:

- Accuracy.
- Precision.
- Recall.
- F1 score.
- AUROC.
- Confusion matrix.
- Calibration error.
- Brier score.
- Model selection accuracy.

Select metrics based on the actual target formulation.

### 11.2 Routing evaluation metrics

Measure:

- Average task quality.
- Estimated cost per request.
- Cost reduction relative to a baseline.
- Quality degradation relative to the stronger-model baseline.
- Percentage of requests routed to each model.
- Quality-cost trade-off.
- Routing decision latency.
- Incorrect low-cost routing rate.

The main research objective is to investigate whether learned routing improves the cost-quality trade-off.

### 11.3 Systems evaluation metrics

Measure:

- P50 response latency.
- P95 response latency.
- P99 response latency.
- Requests per second.
- Gateway overhead.
- Concurrent request handling.
- Cache hit rate.
- Failure recovery rate.
- Memory consumption.
- Provider error rate.

Separate gateway overhead from external provider latency.

Report the environment, hardware, workload and sample sizes used for every benchmark.

### 11.4 Benchmark methodology

Maintain separate categories for:

**Offline evaluation**

Uses recorded model responses and existing labels to evaluate routing decisions without paying for repeated inference.

**Live provider evaluation**

Uses actual provider API calls to validate real-world latency, compatibility and behavior.

**Load testing**

Uses controlled mock providers to test the gateway independently of external API rate limits.

Do not confuse simulated traffic with real production users or live provider throughput.

### 11.5 Expected benchmark visualizations

Generate:

- Training and validation loss curves.
- Confusion matrix.
- ROC curve, where applicable.
- Quality versus inference cost.
- Routing threshold versus quality.
- Routing threshold versus cost.
- Latency distribution.
- Requests-per-second comparison.
- Cache performance comparison.
- Provider failure recovery results.

Do not fabricate any results.

Publish raw benchmark outputs and scripts wherever practical.

---

## 12. API gateway requirements

### 12.1 Unified API

Provide an OpenAI-compatible subset of the Chat Completions API.

Initial endpoint:

```text
POST /v1/chat/completions
```

Example request:

```json
{
  "model": "infergate/auto",
  "messages": [
    {
      "role": "user",
      "content": "Explain binary search."
    }
  ],
  "temperature": 0.3,
  "max_tokens": 300
}
```

InferGate should:

1. Validate the request.
2. Authenticate the client.
3. Determine eligible models.
4. Check the cache, where enabled.
5. Run the routing pipeline.
6. Select the appropriate provider.
7. Execute the request.
8. Normalize the response.
9. Record relevant metrics.
10. Return the response.

Document the supported API fields and unsupported features.

Do not claim full OpenAI API compatibility unless it has been implemented and tested.

### 12.2 Additional endpoints

Proposed endpoints:

```text
GET  /health
GET  /ready
GET  /v1/models
POST /v1/chat/completions

GET  /api/v1/analytics/overview
GET  /api/v1/analytics/latency
GET  /api/v1/analytics/cost
GET  /api/v1/analytics/models
GET  /api/v1/requests
GET  /api/v1/providers/status

POST /api/v1/keys
GET  /api/v1/keys
DELETE /api/v1/keys/{key_id}
```

These are proposed API contracts. Finalize them during architecture planning.

### 12.3 Provider adapter interface

Each provider should implement a common interface.

Conceptual structure:

```python
class BaseProvider:
    async def generate(self, request):
        ...

    async def health_check(self):
        ...

    def estimate_cost(self, request):
        ...
```

Potential adapters:

- Groq.
- Google Gemini.
- OpenAI-compatible providers.
- Ollama in a later version.

For the MVP, implement two provider integrations that can be tested with available credentials.

Use provider-specific model registries and capability declarations.

Unsupported parameters must be rejected or handled explicitly.

### 12.4 Model registry

Maintain metadata such as:

- Model identifier.
- Provider identifier.
- Context length.
- Supported capabilities.
- Input token pricing.
- Output token pricing.
- Availability.
- Routing eligibility.
- Last metadata verification date.

Pricing should be configurable rather than hard-coded throughout the application.

Clearly distinguish estimated costs from provider-reported charges.

---

## 13. Reliability and fault tolerance

Implement appropriate reliability mechanisms:

### Automatic fallback

If an eligible model request fails because of a transient provider error:

- Check the error category.
- Retry only when safe.
- Respect the configured timeout.
- Select an eligible fallback if appropriate.
- Record the fallback event.
- Return the normalized response or meaningful error.

Do not retry indefinitely.

Be careful with streaming requests and potentially billable duplicate requests.

### Timeout handling

Support:

- Provider connection timeout.
- Response timeout.
- Overall request deadline.
- Configurable retry budget.

### Retry policies

Use bounded exponential backoff with jitter when appropriate.

Respect provider rate-limit information.

Do not retry permanent authentication or validation failures.

### Circuit breaker

Potential post-MVP feature:

- Track recent provider failures.
- Temporarily suspend unhealthy providers.
- Allow controlled recovery checks.

### Rate limiting

Initial implementation:

- Per-client request limits.
- Configurable quotas.
- Clear rate-limit error responses.

Redis can be used for distributed rate limiting when deployment requires it.

Avoid unnecessary infrastructure for the first local version.

---

## 14. Caching

### MVP: Exact response caching

Generate a deterministic cache key from relevant request attributes:

- Message content.
- Selected model.
- Temperature.
- Maximum output tokens.
- Other generation parameters that affect the response.
- Tenant identifier where applicable.

Cache only appropriate requests.

Use a configurable expiration time.

Do not share private cached responses between tenants.

Avoid caching sensitive requests unless explicitly enabled.

### Future: Semantic caching

Use embeddings to identify semantically similar requests.

Investigate:

- Similarity thresholds.
- Task-dependent caching.
- Quality evaluation.
- False cache-hit rates.
- Privacy implications.

Do not implement semantic caching before the core routing system is working.

It is a stretch goal, not an MVP requirement.

---

## 15. Observability and analytics

Record useful operational metadata:

- Request ID.
- Timestamp.
- Client identifier.
- Routing mode.
- Selected model.
- Selected provider.
- Routing confidence.
- Input tokens.
- Output tokens.
- Estimated cost.
- Gateway latency.
- Provider latency.
- Total latency.
- Cache status.
- Response status.
- Retry count.
- Fallback events.

Raw prompts and responses should not be stored by default.

Provide explicit privacy controls if content logging is introduced.

Use structured logging.

Potential future integrations:

- OpenTelemetry.
- Prometheus.
- Grafana.
- Distributed tracing.

For the MVP, structured logs and a simple analytics database are sufficient.

---

## 16. Developer dashboard

The dashboard should have a professional developer-infrastructure appearance.

Visual inspiration:

- Vercel.
- Linear.
- Grafana.
- Stripe Dashboard.
- Modern API infrastructure products.

The UI must be clean, elegant, minimal and technically informative.

Avoid unnecessary gradients, excessive animations and generic AI-generated interfaces.

### Proposed pages

**Overview**

- Total requests.
- Successful requests.
- Failed requests.
- Estimated inference cost.
- Estimated savings relative to a defined baseline.
- Average and percentile latency.
- Cache hit rate.
- Model distribution.

**Request logs**

- Request ID.
- Timestamp.
- Provider.
- Selected model.
- Status.
- Latency.
- Estimated cost.
- Routing decision details.

**Model routing**

- Available models.
- Routing configuration.
- Model eligibility.
- Routing threshold.
- Model usage distribution.
- Routing explanation based on actual model outputs and policy decisions.

**Analytics**

- Requests over time.
- Cost over time.
- Latency distribution.
- Model usage.
- Failure distribution.

**Playground**

- Enter a prompt.
- Select automatic or manual routing.
- View the response.
- View the selected model.
- View routing confidence.
- View measured latency.
- View estimated cost.

**API keys**

- Create and revoke keys.
- View masked key identifiers.
- Basic usage statistics.

### UI priority

Do not spend excessive time on the dashboard during the initial sprint.

A simple functional dashboard is sufficient for the first release.

The backend and machine learning components are more important.

Never display fabricated analytics or simulated user counts as actual production data.

Demo data must be explicitly labeled.

---

## 17. Developer SDK

Developers should be able to integrate InferGate into their existing applications with minimal code.

Because the gateway supports an OpenAI-compatible interface, the initial release should support the existing OpenAI Python client with a configurable base URL.

Conceptual example:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="YOUR_INFERGATE_API_KEY"
)

response = client.chat.completions.create(
    model="infergate/auto",
    messages=[
        {
            "role": "user",
            "content": "Explain how binary search works."
        }
    ]
)

print(response.choices[0].message.content)
```

The exact request format must match the final implementation.

A dedicated InferGate Python SDK may be developed later if it offers meaningful functionality beyond the existing client.

Do not create unnecessary wrappers just for resume purposes.

---

## 18. Technology stack

### Backend

- Python.
- FastAPI.
- Pydantic.
- Async HTTP client such as HTTPX.
- SQLAlchemy.
- Alembic where database migrations are needed.

### Machine learning

- PyTorch.
- Sentence Transformers.
- NumPy.
- Pandas.
- Scikit-learn.
- Hugging Face Datasets where appropriate.

### Databases

- SQLite for initial local development.
- PostgreSQL for production deployments when needed.
- Redis for caching and distributed rate limiting when justified.

### Frontend

- Next.js.
- React.
- TypeScript.
- Tailwind CSS.
- shadcn/ui.
- Recharts or a comparable charting library.

### Engineering tools

- Git.
- GitHub.
- GitHub Actions.
- Docker.
- Docker Compose.
- Pytest.
- Ruff.
- MyPy where useful.
- Locust or another appropriate load-testing tool.

### Deployment

- Prefer free-tier or low-cost services.
- Frontend may be deployed on Vercel.
- Python backend requires a compatible backend hosting environment.
- Local self-hosted deployment must be supported through Docker.

The final deployment choice must consider actual resource requirements, free-tier restrictions and model loading times.

Use environment variables for secrets.

Never commit API keys.

---

## 19. Proposed repository structure

```text
infergate/
│
├── README.md
├── LICENSE
├── AGENTS.md
├── ARCHITECTURE.md
├── ROADMAP.md
├── DEVELOPMENT.md
├── SECURITY.md
├── CONTRIBUTING.md
├── BENCHMARKS.md
├── CHANGELOG.md
├── MODEL_CARD.md
│
├── .env.example
├── .gitignore
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   │
│   │   ├── api/
│   │   │   ├── chat.py
│   │   │   ├── models.py
│   │   │   ├── health.py
│   │   │   ├── analytics.py
│   │   │   └── keys.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── exceptions.py
│   │   │   └── logging.py
│   │   │
│   │   ├── providers/
│   │   │   ├── base.py
│   │   │   ├── registry.py
│   │   │   ├── groq.py
│   │   │   └── gemini.py
│   │   │
│   │   ├── routing/
│   │   │   ├── router.py
│   │   │   ├── features.py
│   │   │   ├── policy.py
│   │   │   ├── eligibility.py
│   │   │   └── fallback.py
│   │   │
│   │   ├── caching/
│   │   ├── database/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── middleware/
│   │
│   └── tests/
│
├── ml/
│   ├── configs/
│   ├── data/
│   ├── preprocessing/
│   ├── features/
│   ├── models/
│   ├── training/
│   ├── evaluation/
│   ├── checkpoints/
│   └── tests/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── lib/
│   └── types/
│
├── benchmarks/
│   ├── routing/
│   ├── latency/
│   ├── load/
│   ├── reliability/
│   └── results/
│
├── examples/
│   ├── python/
│   └── curl/
│
├── scripts/
│
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── training/
│   └── deployment/
│
└── .github/
    └── workflows/
```

This is a proposed structure, not a requirement to create every directory immediately.

Avoid unnecessary empty files and excessive architectural complexity.

Start with the essential modules and expand as features are implemented.

---

## 20. Security requirements

Security must be considered from the beginning.

Implement:

- Secure handling of environment variables.
- Hashed application API keys.
- Input validation.
- Request size limits.
- Configurable timeouts.
- Rate limiting.
- Safe error handling.
- Restricted CORS configuration.
- Tenant isolation where applicable.
- Secret redaction in logs.
- Dependency vulnerability checks.
- Secure provider credential handling.

Never:

- Commit credentials.
- Expose provider API keys to the frontend.
- Log API keys.
- Store raw prompts without consent.
- Allow arbitrary external provider URLs without appropriate validation.
- Disable security controls merely to make the demo work.

Provider credentials and InferGate client authentication keys are distinct.

For initial self-hosted deployment, provider credentials can be supplied through environment variables.

A secure multi-tenant bring-your-own-key system may be implemented later after proper credential encryption and access controls are designed.

---

## 21. Testing requirements

### Unit tests

Test:

- Feature extraction.
- Router inference.
- Routing thresholds.
- Model eligibility.
- Cost estimation.
- Cache key generation.
- Request validation.
- Provider response normalization.
- Error classification.
- Fallback decisions.

### Integration tests

Test:

- API request to mock provider.
- API request to trained router.
- Database record creation.
- Cache hit and miss behavior.
- Provider failures.
- Authentication.
- Rate limiting.

### ML tests

Test:

- Dataset preprocessing.
- Dataset split reproducibility.
- Feature dimensions.
- Model checkpoint loading.
- Training pipeline smoke tests.
- Inference consistency.
- Evaluation calculations.

### Load tests

Test:

- Concurrent requests.
- Gateway overhead.
- Slow providers.
- Failed providers.
- Cache behavior.

Mock external providers where necessary to avoid excessive API usage.

Live API tests should be optional and explicitly enabled.

### Continuous integration

GitHub Actions should run applicable:

- Lint checks.
- Unit tests.
- Integration tests.
- Basic build checks.
- Dependency checks.

Do not require paid API credentials for normal CI execution.

---

## 22. Development priorities

### P0 — Mandatory MVP

These features must be completed before considering InferGate an initial success:

- Reproducible dataset preparation.
- Custom-trained routing model.
- At least one meaningful non-neural baseline.
- Held-out evaluation.
- Model checkpoint.
- Functional API gateway.
- Two tested provider adapters.
- Automatic routing.
- Manual model selection.
- Request validation.
- Bounded fallback handling.
- Basic request metadata logging.
- Essential authentication.
- Automated tests.
- Docker-based setup.
- Professional README.
- Benchmark report.

### P1 — Strong additions

Implement only after P0 is stable:

- Exact response caching.
- Rate limiting.
- Simple developer dashboard.
- Playground.
- Configurable cost and quality preferences.
- Public demo deployment.
- Additional benchmarks.
- OpenAI client integration examples.
- Basic provider health tracking.

### P2 — Post-MVP enhancements

- Semantic caching.
- Streaming responses.
- Advanced observability.
- Additional model providers.
- Calibrated multi-model quality prediction.
- Dynamic provider selection based on live metrics.
- Encrypted bring-your-own-key support.
- Multi-tenant analytics.
- Python SDK.
- CLI.
- OpenTelemetry integration.
- Circuit breakers.
- Model retraining pipelines.

### P3 — Long-term research

- Local and cloud hybrid inference.
- Distributed GPU workers.
- Dynamic inference batching.
- GPU memory-aware scheduling.
- Quantized model serving.
- Context-length-aware routing.
- Online learning.
- Reinforcement learning-based routing.
- Speculative decoding experiments.
- Custom lightweight inference runtime.

Do not attempt P2 or P3 features before the core MVP is working.

---

## 23. Ten-day development roadmap

Use [ROADMAP.md](ROADMAP.md) for the dated checklist, time allocations, recovery decisions and handoff log. Use [PLAN.md](PLAN.md) for experimental criteria and the release scope.

- **17–19 December** — Verify Windows hardware, run the 200-question pilot, prepare paired data and freeze a trained routing policy.
- **20–21 December** — Integrate the first backend and evaluate the frozen policy on held-out data.
- **22–24 December** — Verify both backends, reliability, security, load and containerization.
- **25–26 December** — Rehearse installation, fix blockers, complete documentation and verify the release candidate.

Keep the deadline fixed and report outstanding mandatory work honestly. Public deployment, promotion and optional features are outside this sprint.

---

## 24. Definition of done

InferGate v0.1 is complete when:

- A developer can install or self-host it using documented instructions.
- A developer can send an authenticated API request.
- The gateway supports the documented providers.
- The custom router is actually trained and integrated.
- Automatic routing uses the trained model.
- Manual routing works.
- Provider failure behavior is tested.
- The system returns consistent API responses.
- Important backend components have automated tests.
- The training and evaluation pipeline is reproducible.
- The model checkpoint is available.
- Benchmark results are genuine and documented.
- Known limitations are documented.
- Secrets are not exposed.
- The repository is understandable to an external developer.

A beautiful frontend alone does not satisfy the definition of done.

A notebook containing a trained model alone does not satisfy it either.

The software and machine learning components must work together.

---

## 25. Open-source strategy

InferGate should become a professional open-source repository.

Include:

- Clear README.
- Architecture diagram.
- Quick-start instructions.
- Installation guide.
- API examples.
- Training instructions.
- Benchmark methodology.
- Raw benchmark results.
- Contribution guidelines.
- Issue templates.
- Pull request template.
- Code of conduct.
- Security policy.
- Tagged releases.
- Changelog.
- Model card.
- Dataset attribution.

Consider Apache 2.0 or MIT licensing after reviewing compatibility with all relevant dependencies, datasets and model weights.

Do not publish datasets or model weights when redistribution is prohibited.

Make onboarding easy enough that an external developer can understand the project without my assistance.

---

## 26. Real-world adoption strategy

The project is not complete merely because it exists on GitHub.

I want genuine developers to use it.

Potential channels:

- College developer communities.
- Hackathon teams.
- AI startup developers.
- Open-source communities.
- LinkedIn.
- Relevant Reddit communities where promotion is permitted.
- Hacker News Show HN.
- Product Hunt.
- Existing Orbis Systems applications.

Initial adoption strategy:

1. Integrate InferGate into one of my own applications.
2. Validate that it works under genuine application usage.
3. Approach developers who already use multiple LLM providers.
4. Offer a simple self-hosted installation.
5. Observe integration difficulties.
6. Fix issues based on actual user feedback.
7. Publish benchmark improvements and release updates.

The initial release should not require developers to trust an unproven service with sensitive production data.

Offer local self-hosting as an alternative.

### First 30-day targets

These are aspirational targets, not guaranteed achievements:

- 10 genuine external developers.
- 5 application integrations.
- 5,000 successful real application requests.
- 5 user feedback sessions.
- Initial external GitHub issues or contributions.
- At least one documented practical use case.

Distinguish:

- Internal testing traffic.
- Benchmark traffic.
- External user traffic.
- Registered users.
- Active users.
- Returning users.

Never inflate statistics.

---

## 27. Resume objectives

The project should demonstrate the following skills:

- Machine learning.
- Deep learning.
- Model training.
- NLP.
- LLM infrastructure.
- Cost-aware inference.
- API development.
- Asynchronous programming.
- Backend engineering.
- System design.
- Reliability engineering.
- Performance optimization.
- MLOps.
- Software testing.
- Docker.
- CI/CD.
- Research methodology.
- Open-source engineering.
- Product development.

Proposed resume heading:

**InferGate — Learning-Based LLM Routing & Inference Infrastructure**

Technologies:

Python, PyTorch, FastAPI, Redis, PostgreSQL, Docker, Machine Learning, LLM Infrastructure.

Potential future resume bullets:

- Engineered an asynchronous multi-provider LLM gateway with a custom-trained neural router for cost-aware model selection and automatic provider failover.
- Trained and evaluated a lightweight model routing network on X preference examples, benchmarking its performance against Y routing strategies.
- Achieved X% estimated inference cost reduction while maintaining Y% of baseline task quality across Z held-out requests.
- Supported X external developers and processed Y genuine application requests.

These are example formats only.

No numerical claims may be added until actual measurements support them.

---

## 28. Long-term product roadmap

### Version 0.1 — Functional intelligent gateway

- Trained pairwise router.
- Two providers.
- Unified API.
- Fallback handling.
- Evaluation report.
- Docker deployment.

### Version 0.2 — Local frontend and operations

- Verify and document one OpenAI-compatible study-app integration on the shipped local backends.
- Build actionable backend status and an authenticated aggregate report. Preserve the v0.1.0 quota and fallback rules.
- Ship a browser playground for manual model selection, chat and clear backend and request errors. Keep the token and transcript in browser memory for the session.
- Repeat paired live, load and recovery measurements and qualify the Windows and CPU Compose installs.
- Consider exact opt-in caching only when the pilot demonstrates repeat requests and the privacy and performance checks pass.
- Use pilot feedback to prioritize future dashboard and provider work. See [milestones and release gates](ROADMAP.md#milestones-in-execution-order).

### Version 0.3 — Advanced routing

- Multi-model quality prediction.
- Calibrated routing.
- Task-aware policies.
- Provider latency prediction.
- Budget constraints.
- Expanded datasets.
- Stronger benchmark suite.

### Version 0.4 — Production infrastructure

- Multi-tenant architecture.
- Secure BYOK support.
- Distributed caching.
- Advanced observability.
- Circuit breakers.
- Streaming.
- Usage quotas.

### Version 0.5 — Hybrid inference

- Ollama integration.
- Local inference workers.
- Local/cloud routing.
- Hardware-aware model selection.
- GPU utilization monitoring.

### Version 1.0 — Mature developer infrastructure

- Stable API contracts.
- Comprehensive testing.
- Documented security model.
- Reliable deployment.
- External integrations.
- Established user community.
- Reproducible performance reports.
- Meaningful real-world adoption.

These versions are indicative and should evolve based on actual user requirements.

---

## 29. How I want ChatGPT to assist throughout the project

You should act as a combination of:

- Senior software architect.
- Staff-level software engineer.
- ML research engineer.
- Backend engineer.
- DevOps engineer.
- Security reviewer.
- Technical mentor.
- Product engineer.

Your objective is not simply to generate code quickly.

Your objective is to help me build a maintainable, technically impressive, genuinely usable engineering product.

### Before implementation

- Understand the entire project context.
- Review the existing repository when available.
- Identify technical risks.
- Verify current dependency documentation.
- Propose architecture decisions.
- Explain important trade-offs.
- Break implementation into manageable phases.
- Separate essential features from optional features.

### During implementation

- Implement features completely.
- Avoid unnecessary boilerplate.
- Do not introduce placeholder implementations without explicitly identifying them.
- Do not silently remove existing working functionality.
- Maintain consistency across the codebase.
- Use appropriate types and schemas.
- Handle errors properly.
- Write tests alongside implementation.
- Keep secrets secure.
- Maintain clear module boundaries.
- Prefer simple, maintainable solutions.
- Avoid overengineering.
- Preserve reproducibility.

### When modifying the repository

- Inspect relevant existing files first.
- Understand the current architecture.
- Identify the root cause of problems.
- Make the required changes across all affected components.
- Run applicable tests when tools permit.
- Verify that the changes work.
- Summarize what was changed.
- Disclose anything that could not be tested.

Do not claim code has been executed or verified when it has not.

### When training models

- Use real data.
- Check dataset licensing.
- Prevent data leakage.
- Establish baseline models.
- Track experiment configurations.
- Report actual results.
- Explain negative results.
- Never fabricate metrics.
- Document model limitations.
- Make experiments reproducible.

### When debugging

- Investigate the root cause.
- Avoid temporary hacks unless explicitly justified.
- Fix underlying issues.
- Check related components for regressions.
- Explain the problem in simple language.
- Provide exact commands or modifications required.

### When explaining concepts

I prefer clear, simple and easy-to-understand explanations.

However, do not compromise technical correctness.

I want to understand:

- Why a component is required.
- How it works internally.
- Why a particular architecture was selected.
- What alternatives exist.
- What trade-offs are involved.
- How to explain the implementation in a technical interview.

### When planning

Always remember:

- I have limited development time.
- My hardware is modest.
- I want genuine engineering depth.
- I want real-world users.
- I prefer free resources.
- I want measurable outcomes.
- I do not want half-baked projects.
- Quality is more important than the number of features.

If a proposed feature is unnecessary, tell me.

If an architecture is too ambitious, simplify it.

If an experiment is scientifically invalid, correct it.

Do not agree with every idea merely because I proposed it.

---

## 30. Persistent project documentation

Maintain the following documents throughout development:

**AGENTS.md**

Instructions for future AI coding agents working with the repository.

**ARCHITECTURE.md**

Current architecture, module responsibilities, data flow and major technical decisions.

**ROADMAP.md**

Completed features, current priorities and future features.

**DEVELOPMENT.md**

Environment setup, commands, configuration and testing instructions.

**BENCHMARKS.md**

Experimental methodology, hardware, results and limitations.

**MODEL_CARD.md**

Model architecture, training data, evaluation, intended usage and limitations.

**CHANGELOG.md**

Version history and notable changes.

Update these files as implementation progresses.

The repository must remain understandable and maintainable even after my ChatGPT Plus subscription expires.

---

## 31. Project success criteria

InferGate should ultimately answer four questions convincingly.

### Does it solve a real problem?

Can developers use it to simplify LLM integrations, improve reliability or make better model selection decisions?

### Does it demonstrate technical depth?

Does it contain a genuinely trained and evaluated ML component, well-designed backend architecture and meaningful engineering work?

### Can its results be verified?

Are the training pipeline, benchmarks, source code and evaluation methodology reproducible?

### Do real people use it?

Can I demonstrate genuine integrations, feedback and usage rather than a purely academic prototype?

Success is not measured by the number of files, lines of code, features or technologies.

Success is measured by correctness, usefulness, technical depth, reliability and real-world impact.

---

## 32. Initial planning task (completed)

Do not begin by generating the entire project blindly.

First, perform a detailed technical planning phase.

I want you to:

1. Review this entire project context.
2. Identify flaws, risks and unnecessary complexity.
3. Evaluate whether the proposed machine learning formulation is appropriate.
4. Research and identify the most suitable publicly available training datasets.
5. Determine which model pair can be trained and evaluated reliably using the available data.
6. Identify the best lightweight embedding encoder and baseline models for our hardware.
7. Finalize the achievable MVP scope.
8. Finalize the system architecture and technology stack.
9. Create a detailed implementation sequence.
10. Establish the benchmark methodology.
11. Identify deployment options that fit our budget.
12. Estimate the work involved realistically.
13. Clearly distinguish mandatory features from stretch goals.

Present the finalized plan to me for approval before beginning large-scale implementation.

If I approve it, proceed systematically through the development phases.

The ultimate goal is to make InferGate my strongest engineering project to date and a genuinely useful open-source AI infrastructure product.

Do not optimize for superficial resume impressiveness.

Build something worth putting on a resume.
