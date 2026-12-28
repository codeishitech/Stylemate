# Stylemate — Architecture & Technology Decisions (`DECISIONS.md`)

> Living record of every significant technical and architectural decision for Stylemate.
> Updated whenever a decision is verified, revised, or superseded.

**Constraints guiding all decisions:**
- **Timeline:** 7-day portfolio MVP
- **Target Role:** AI/ML Engineer (must demonstrate real ML engineering: embeddings, vector retrieval, ranking, evaluation)
- **Budget:** $0 (no paid subscriptions, no credit card required where avoidable)
- **Local Machine Efficiency:** Keep local dev lightweight (avoid installing PyTorch or downloading multi-GB model weights locally)
- **Recruiter Accessibility:** Public URL, no login wall, reliable data (no fragile live scraping)

---

## Quick Status Overview

| ADR-001 | MVP Scope & Roadmap | Accepted | Modular monolith; M0–M8 milestone plan; `pydantic-settings` + `pytest`/`httpx` in M1 |
| ADR-002 | Frontend & Hosting | Accepted | React + TypeScript + Vite + Tailwind CSS; native Vercel deployment (no frontend Docker wrapper) |
| ADR-003 | Backend Framework | Accepted | FastAPI (extending existing `backend/main.py`) |
| ADR-004 | DB, Storage & Access Pattern | Accepted (Eval Access) | Supabase Free (PostgreSQL + `pgvector` HNSW + Storage); evaluate `supabase` client vs. `psycopg` |
| ADR-005 | Vector Table Schema | Accepted | Separate tables: `product_embeddings_fashionclip` (512-d) & `product_embeddings_siglip` (768-d) |
| ADR-006 | Vision Models & Runtime | Under Evaluation | Benchmark FashionCLIP vs. FashionSigLIP & FP32/INT8/FP16 (where supported); ONNX Runtime under evaluation |
| ADR-007 | Embedding Generation | Accepted | Cloud notebooks (Google Colab / Kaggle) — zero local ML weights |
| ADR-008 | ML Backend Hosting | Under Evaluation | HF Docker/Gradio locked; select host after M4–M7 RAM/latency measurements (Render Free is candidate) |
| ADR-009 | Product Dataset & Links | Provisional (Verify) | Curated 500–1,000 item public dataset + honest retail search links (no scraping) |
| ADR-010 | Auth & Local Dev Hygiene | Accepted | No login wall; lightweight local env; `.env` + `.gitignore` before first commit |
| ADR-011 | Deferred / Stretch Scope | Deferred | Microservices, Redis, Celery/ARQ, K8s, self-hosted LLMs, LightGBM, detection, chat helper |

---

## ADR-001: MVP Scope, Engineering Workflow & Modular Architecture
- **Status:** Accepted (Provisional Roadmap M0–M8)
- **Decision:** Build a decoupled three-part architecture (static frontend + FastAPI ML backend + Supabase DB/storage) focused on image-based visual search, embedding generation, vector retrieval, rule-based outfit ranking, and measurable offline evaluation. Keep the FastAPI backend as a modular monolith (clean internal modules, not microservices).
- **Approved Milestone Plan (provisional):**
  - **M0:** Repo hygiene, `DECISIONS.md` alignment, minimal `README.md`, GitHub remote.
  - **M1:** Backend foundation (`pydantic-settings` for typed config, env-driven CORS, `pytest` + `httpx` smoke tests).
  - **M2:** Frontend foundation (React + TypeScript + Vite + Tailwind CSS preserving `#f8f5f2` / `#292321` theme).
  - **M3:** Curated catalogue (500–1,000 items), image upload via Supabase Storage, read API + catalogue UI.
  - **M4:** Cloud notebook benchmarking (FashionCLIP vs. FashionSigLIP; original vs. quantized runtimes).
  - **M5:** Live visual search (`pgvector` SQL function/RPC + chosen inference runtime + upload & sample outfits UI).
  - **M6:** Rule-based outfit recommendation & ranking ("Style What You Own") + `localStorage` saved looks.
  - **M7:** Containerization (Docker/Compose once dependencies stabilize), resource-measured hosting selection & deployment.
  - **M8:** Stretch features (multi-garment detection, conversational helper via free API grounded in DB).
- **Dependency Policy:** Introduce packages strictly when the relevant milestone requires them (no preemptive installs).
- **Reason:** Fits a focused portfolio timeline while showcasing real engineering discipline (separation of concerns, typed config, automated tests, offline batch pipelines, reproducible evaluation).
- **Alternatives Considered:**
  - *Full microservices (separate Vision, Retrieval, Recommendation, LLM containers):* Over-engineered for MVP and unsuitable for free tiers.
  - *Frontend calling external LLM/vision APIs directly:* Faster, but weak signal for an AI/ML Engineer portfolio.
- **Advantages & Trade-offs:**
  - (+) Clear boundaries make it easy to test, explain in interviews, and swap models later.
  - (+) Low operational overhead.
  - (–) Cross-origin requests (CORS) and sleeping backend tiers must be handled gracefully in the UI.
- **Limitations & Reconsideration Triggers:** Revisit splitting ML inference into a dedicated worker service only if real traffic, concurrent GPU requests, or latency SLAs exceed a single container.

---

## ADR-002: Frontend Stack & Hosting (React + TypeScript + Tailwind on Vercel)
- **Status:** Accepted
- **Decision:** Migrate the existing static HTML/CSS/JS prototype to React + TypeScript + Tailwind CSS (via Vite), preserving its visual direction (`#f8f5f2` background, `#292321` foreground). Deploy to **Vercel Hobby (Free)**.
- **Reason:** Industry-standard frontend stack; Vercel auto-deploys from GitHub with zero config and supports SPA routing smoothly.
- **Deployment Strategy (M7):** Prefer **Vercel's native static frontend deployment** rather than unnecessarily wrapping a Vite SPA in a Docker/Nginx container. Containerize frontend/backend separately only if a concrete local/self-hosted requirement justifies it.
- **Verified Free-Tier Limits (checked Dec 2026):**
  - 100 GB Fast Data Transfer/month, 10 GB Fast Origin Transfer/month, 1M CDN requests/month.
  - Strictly **non-commercial / personal use only** (fits a portfolio project).
  - *Note:* Serverless functions cap at 250 MB (Node) / 500 MB (Python) uncompressed, so ML models **cannot** run on Vercel.
- **Alternatives Considered:**
  - *GitHub Pages:* Free and static, but weaker SPA routing ergonomics and no preview deployments per PR.
  - *Next.js:* Adds SSR/routing complexity we don't need since SEO is not a Week 1 goal.
  - *Keeping plain HTML/CSS/JS:* Faster on Day 1, but harder to maintain interactive cards, filters, swap states, and loading UX.
- **Advantages & Trade-offs:**
  - (+) Fast recruiter load times, clean resume URL, TypeScript catches API contract mismatches early.
  - (–) Requires Node.js installed locally (verify outside sandbox before Day 1 setup).
- **Limitations & Reconsideration Triggers:** Switch to Next.js only if public SEO-indexed outfit discovery pages become a product requirement. Upgrade off Vercel Hobby if Stylemate is ever monetized.

---

## ADR-003: Backend Framework (FastAPI)
- **Status:** Accepted
- **Decision:** Continue using **FastAPI** by extending the existing working `backend/main.py` (currently using `fastapi 0.168.5`, `uvicorn 0.58.0`, `pydantic 2.14.4`).
- **Reason:** Already working locally in a tiny 28 MB virtual environment; automatic OpenAPI/Swagger docs (`/docs`) and Pydantic validation make it ideal for both engineering quality and recruiter inspection.
- **Alternatives Considered:**
  - *Flask:* Less structured validation and no built-in OpenAPI docs.
  - *Django / DRF:* Heavy for an ML-focused API without complex user auth/admin requirements.
- **Advantages & Trade-offs:**
  - (+) Fast iteration, strong typing, native async support, easy Dockerization.
  - (–) Still requires an external host with enough RAM when serving vision models (see ADR-008).
- **Limitations & Reconsideration Triggers:** Reconsider only if we move exclusively to a Gradio-only interface (even then, FastAPI can mount alongside or sit behind an adapter).

---

## ADR-004: Database, File Storage & Vector Search (Supabase Free Tier)
- **Status:** Accepted
- **Decision:** Use **Supabase (Free Tier)** for three roles in one platform:
  1. Relational database (PostgreSQL) for product metadata, attributes, and evaluation logs.
  2. Vector similarity search via **`pgvector` + HNSW index**.
  3. Object storage (`product-images` bucket) for curated product thumbnails.
- **Reason:** Eliminates managing 2–3 separate cloud accounts and keeps relational filters (`category`, `color`, `gender`, `price`) and vector distance search in a single atomic SQL query — avoiding dual-store sync bugs (unlike FAISS + Postgres).
- **Verified Free-Tier Limits (checked Dec 2026):**
  - Max 2 active projects per organization.
  - **500 MB database** (read-only if exceeded).
  - **1 GB file storage** (50 MB max per file).
  - **5 GB standard egress + 5 GB cached egress/month** (10 GB total).
  - Shared CPU, **500 MB RAM** on DB instance.
  - **No automated backups** on the free tier.
  - **Inactivity pause:** Pauses after **7 days of inactivity** (restorable via dashboard within a 1-year window).
- **Alternatives Considered:**
  - *FAISS + PostgreSQL:* Great raw ANN speed, but awkward metadata pre-filtering and requires keeping an external index file synced with DB records.
  - *Qdrant / Pinecone / Milvus:* Strong vector DBs, but add an extra service and account to learn during a 1-week build.
  - *Cloudinary + Neon:* Composable and great for URL-based resizing, but splits storage and DB across two platforms.
- **Advantages & Trade-offs:**
  - (+) One dashboard, one set of credentials, native SQL + vector queries, easy to inspect tables visually.
  - (–) Must manually wake the project (or send periodic lightweight health pings) before sharing links with recruiters; must keep SQL schema/seed scripts in Git because there are no free backups.
- **Database Access Pattern (Under Evaluation for M3):**
  - Use the **Supabase Python client** for Supabase APIs such as **Storage** where appropriate.
  - Evaluate **direct PostgreSQL access via `psycopg` (v3)** vs. **Supabase PostgREST + `.rpc()` SQL functions** before choosing the primary DB access pattern. **Do not introduce both `supabase` DB access and `psycopg` without a clear separation of responsibilities.**
  - **Verified Supabase Free-Tier Networking Catch (Dec 2026):** Direct Postgres host (`db.<project-ref>.supabase.co:5432`) is **IPv6-only**. IPv4-only environments must connect through the **Supavisor shared pooler** (`*.pooler.supabase.com`): port `5432` (**Session mode** for long-running servers) or port `6543` (**Transaction mode** for serverless/short-lived connections).
  - **Similarity Retrieval:** Use a database-side SQL function/RPC (`pgvector` cosine distance + metadata filters) where appropriate so filtering and vector ranking stay atomic inside PostgreSQL.
- **Limitations & Reconsideration Triggers:** Revisit a dedicated vector engine (Qdrant/FAISS) if the catalogue grows past ~500k–1M vectors or query latency/DB RAM becomes a bottleneck. Revisit Cloudflare R2 if image egress approaches 5 GB/month.

---

## ADR-005: Separate Embedding Tables per Model
- **Status:** Accepted
- **Decision:** Store embeddings in separate tables per model (`product_embeddings_fashionclip` with `vector(512)` and `product_embeddings_siglip` with `vector(768)` in `backend/db/schema.sql`), linked via `product_id` foreign key with `ON DELETE CASCADE`, rather than as a column on `products`.
- **Reason:** FashionCLIP (`512` dims) and FashionSigLIP (`768` dims) have **different vector sizes and incompatible vector spaces**. Separating them lets us benchmark both models cleanly with dedicated HNSW indexes on the exact same catalogue without altering product metadata.
- **Alternatives Considered:**
  - *Single `embedding` column on `products`:* Forces destructive migrations whenever changing models.
- **Advantages & Trade-offs:**
  - (+) Clean A/B benchmarking; treats embeddings as regenerable derived data.
  - (–) Slightly more careful SQL join and HNSW index setup.
- **Limitations & Reconsideration Triggers:** Simplify to a single active model table only after benchmarking completes and if free DB storage (500 MB) gets tight (500–1,000 items × 2 models is only a few MB, so easily fits).

---

## ADR-006: Pretrained Vision Models & Inference Runtime — Benchmark Before Selecting
- **Status:** Under Evaluation (M4–M5)
- **Decision:** Benchmark two open-weight fashion vision-language models (and compatible pretrained baselines) on our curated dataset before committing to one for deployment:
  1. **`patrickjohncyh/fashion-clip`** — **MIT License**, ~150M params, **512-dim** embeddings (updated FashionCLIP 2.0 based on `laion/CLIP-ViT-B-32-laion2B-s34B-b79K`).
  2. **`Marqo/marqo-fashionSigLIP`** — **Apache 2.0 License**, ~203M params, **768-dim** embeddings (~600–800 MB FP32; requires `trust_remote_code=True` in `transformers` or `open_clip_torch`; also publishes `onnx/vision_model_int8.onnx` ~94 MB).
- **Runtime & Quantization Evaluation (ONNX Runtime under evaluation):**
  - Do **not** select ONNX Runtime or a quantized model solely because its file size is smaller.
  - Benchmark across:
    - Original PyTorch model vs. quantized variants (`FP32`, `INT8`, and `FP16` **only** where the model and execution provider natively support it).
    - Retrieval quality & accuracy drift (Recall@K, Precision@K, cosine similarity drift vs. FP32 baseline).
    - Peak RAM usage (critical for constrained free containers).
    - Inference latency (cold load + single-image encode).
    - Compatibility with the eventual hosting environment (CPU architecture, Python version, wheel availability).
  - **Verified CPU Execution Caveat (Dec 2026):** Under `onnxruntime`'s default `CPUExecutionProvider`, **`FP16` is often slower than `FP32`** on standard x86 CPUs without native FP16 instructions due to runtime `Cast` overhead back to FP32. Test `FP16` only on providers/hardware that support it natively.
- **Important Verified API Reality Check (Dec 2026):**
  - Hugging Face **Inference Providers** (`router.huggingface.co`) give **$0 monthly credits** on free accounts (`HTTP 402`).
  - `Marqo/marqo-fashionSigLIP` uses custom code (`trust_remote_code=True`) and is **not** usable out of the box via generic serverless router endpoints.
  - Therefore, **do not assume free hosted Hugging Face Inference API access** for either model.
- **Alternatives Considered:**
  - *Generic OpenAI CLIP (`ViT-B/32`):* Baseline option worth including in the benchmark notebook to show *why* fashion fine-tuning improves Recall@K.
  - *Training a custom model from scratch:* Out of scope and unnecessary given strong pretrained fashion encoders.
- **Advantages & Trade-offs:**
  - (+) Both licenses (MIT / Apache 2.0) are permissive and portfolio-safe.
  - (+) Quantitative model + runtime benchmarking provides strong AI/ML Engineer portfolio credibility.
  - (–) Running inference on a free server requires matching peak RAM and CPU latency to real host limits (see ADR-008).
- **Limitations & Reconsideration Triggers:** Re-evaluate model or quantization choice whenever measured Recall@K drops unacceptably, peak RAM approaches container limits, or latency degrades recruiter usability.

---

## ADR-007: Cloud-Based Embedding Generation (Zero Local ML Weights)
- **Status:** Accepted
- **Decision:** Run model benchmarking and offline catalogue embedding generation in **Google Colab or Kaggle Notebooks** (free cloud GPUs), pushing resulting metadata/vectors straight to Supabase. Keep the local `D:\stylemate\backend\venv` free of PyTorch and Hugging Face model caches.
- **Reason:** User wants local storage efficiency and minimal local ML framework installs. Checking disk space shows `C:\` has ~22 GB free (where default Python/HF caches live) and `D:\` has ~78 GB free. Running heavy batch jobs in cloud notebooks keeps the laptop fast and clean.
- **Alternatives Considered:**
  - *Local CPU embedding generation:* Works for 500–1,000 images, but requires installing ~2–4 GB of PyTorch + `transformers` + downloading ~600–800 MB per model.
- **Advantages & Trade-offs:**
  - (+) Zero local disk bloat, faster GPU encoding, shareable benchmark notebooks for the GitHub repo/recruiters.
  - (–) Requires uploading curated dataset subset (or fetching directly in Colab/Kaggle) and storing Supabase credentials safely via notebook Secrets (never hardcoded).
- **Limitations & Reconsideration Triggers:** Install lightweight CPU inference (`onnxruntime`) locally only for quick unit testing if needed during deployment tuning.

---

## ADR-008: ML Backend Hosting & Containerization Strategy
- **Status:** Under Evaluation — **select after M4–M5/M7 resource and compatibility testing**
- **Verified Platform Checks (Dec 2026):**
  - **Hugging Face Spaces (user's new free account):** Both **Docker** and **Gradio** Spaces are locked behind paid plans — only **Static HTML Spaces** are free.
  - **Koyeb:** New accounts now require paid plans / credit card verification.
  - **Render Free Tier:** Verified **no credit card required**, **512 MB RAM**, ~0.1 CPU, **750 hrs/month**, Docker & Python native runtimes, 5 GB egress/month; spins down after **15 min** of inactivity (~30–60s cold start), ephemeral disk.
  - **Oracle Cloud Always Free / Google Cloud Run:** More RAM, but require a credit card for identity verification.
- **Decision:** Do **not** lock a final backend host until M4–M5 establishes actual model runtime dependencies, peak RAM, and CPU latency. Introduce **Docker and Docker Compose in M7** (once dependencies stabilize), keeping backend containerization separate from Vercel's native frontend deployment.
- **Candidate Paths to Evaluate:**
  1. **Render Free (512 MB RAM, no card) + lightweight runtime** (e.g., ONNX Runtime if measured peak RAM & accuracy drift pass).
  2. **Alternative free container platforms** verified at M7 against measured resource requirements.
  3. **Client-side WASM/WebGPU (`Transformers.js`)** as a contingency if no free server meets RAM/latency needs (trade-off: visitor downloads model weights once).
  4. **Hugging Face ZeroGPU** if unlocked once the account passes 30 days old (revisit post-MVP).
- **Advantages & Trade-offs:**
  - (+) Selecting after measuring prevents building Docker/deploy plumbing around a host that OOMs or requires payment.
  - (–) Any sleeping $0 host introduces cold starts requiring clear loading UX.
- **Limitations & Reconsideration Triggers:** Re-evaluate hosting immediately once M4–M5 produces peak RAM, container image size, and p95 CPU latency measurements.

---

## ADR-009: Product Catalogue Dataset & Shopping Links
- **Status:** Provisional — **review dataset license caveat before publishing**
- **Decision:** Do **not** live-scrape Myntra, Meesho, or Flipkart (no free public API, fragile anti-bot blocks, ToS violations). Instead, seed a **curated, balanced subset of 500–1,000 items** from a public dataset, mirror resized thumbnails in Supabase Storage, and generate **transparent smart search links** on product cards (e.g., *"Search similar on Myntra / Flipkart"* using brand + color + category query).
- **Dataset Licensing Verification (checked Dec 2026):**
  - **Kaggle *Fashion Product Images (Small)* (`paramaggarwal`):** Listed under **MIT License** on Kaggle, *caveat:* underlying images originated from Myntra — treat strictly as a **non-commercial educational/portfolio demo** with proper attribution and keep the dataset small and curated.
  - **Fashionpedia:** Annotations/ontology are **CC BY 4.0**, while images come from third-party photo platforms (Flickr/Unsplash) subject to their original licenses.
  - **DeepFashion / DeepFashion2:** Explicitly **non-commercial research only**.
- **Alternatives Considered:**
  - *Live scraping Myntra/Flipkart:* Breaks reliably on CAPTCHAs/HTML changes; violates ToS.
  - *Manually curating 50–100 live product URLs:* Great for live links, too small for meaningful visual similarity retrieval.
- **Advantages & Trade-offs:**
  - (+) 100% reliable demo, instant thumbnail loading, zero 404 product links, clean decoupled schema ready for affiliate feeds later (e.g., Flipkart Affiliate / Cuelinks).
  - (–) Not live inventory/pricing — clearly disclose in UI & README that prices/catalog are demo data and buttons link to live search results.
- **Limitations & Reconsideration Triggers:** Replace the seeded dataset with an approved affiliate/product feed if Stylemate ever moves from portfolio demo to commercial product.

---

## ADR-010: No Login Wall & Lightweight Local Dev Hygiene
- **Status:** Accepted
- **Decision:** Skip authentication/signup in the 7-day MVP. Store saved looks/favorites in browser `localStorage`. Immediately establish `.gitignore`, `backend/requirements.txt`, `backend/.env.example`, and an initial Git commit before adding new features.
- **Reason:** Recruiters rarely create accounts to try a portfolio project; skipping auth saves ~1–2 days and removes friction. Proper Git/env hygiene prevents accidentally committing `venv/`, `node_modules/`, or Supabase keys.
- **Alternatives Considered:**
  - *Supabase Auth:* Easy to add later, but adds unnecessary UI/session overhead for Week 1.
- **Advantages & Trade-offs:**
  - (+) Instant 1-click experience for recruiters (paired with 4–5 pre-loaded sample outfit photos).
  - (–) Saved looks stay per-browser rather than syncing across devices.
- **Limitations & Reconsideration Triggers:** Add Supabase Auth if persistent personal digital wardrobes become a core post-MVP feature.

---

## ADR-011: Deferred & Stretch Features
- **Status:** Deferred (Post-MVP or M8 Stretch)
- **Deferred (unless a demonstrated requirement justifies them):**
  - **Microservices, Redis, Celery/ARQ, Kubernetes:** Unnecessary operational complexity for MVP scale.
  - **Self-hosted LLMs (e.g., Qwen):** Exceed free-tier compute/VRAM limits.
  - **LightGBM / personalized ML ranking:** Requires real user interaction logs (`impression`, `click`, `swap`, `save`), which don't exist at launch. Keep ranking interfaces clean so ML ranking can slot in later.
  - **Multi-garment detection/segmentation** (M8 stretch): After single-item visual search + evaluation are complete.
  - **AI Fashion Buddy** (M8 stretch): External free-tier API grounded in real database query results (never hallucinated links).
  - **Virtual try-on / full digital wardrobe:** Out of scope for MVP.
