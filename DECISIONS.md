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
| ADR-004 | DB, Storage & Access Pattern | Accepted | Supabase Free + **Supabase Python client only** (PostgREST, `.rpc()` pgvector, Storage); no `psycopg` for MVP |
| ADR-005 | Vector Table Schema | Accepted | Separate tables: `product_embeddings_fashionclip` (512-d) & `product_embeddings_siglip` (768-d) |
| ADR-006 | Vision Models & Runtime | **Accepted** | **`Marqo/marqo-fashionSigLIP` (768-d)** + **ONNX Runtime INT8** (`206.8 MB` RSS, `150.6 ms` p50, `0.9883` cos vs FP32) |
| ADR-007 | Embedding Generation | Accepted | Cloud notebooks (Google Colab / Kaggle) — zero local ML weights |
| ADR-008 | ML Backend Hosting | **Accepted (Verify Live)** | **Render Free** (512 MB RAM, no card) validated by `206.8 MB` INT8 RSS; Docker & live RAM check in M7 |
| ADR-009 | Product Dataset & Links | Accepted (Non-Commercial) | 680 curated items; high-res `fashion-product-images-dataset` resized to `600×800` (Colab/Kaggle only) |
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
- **Database Access Pattern (Locked for MVP):**
  - Use the **`supabase` Python client** as the **only** primary database and storage client:
    - PostgREST API for PostgreSQL table reads/filters (`products`).
    - `.rpc()` calls for database-side SQL/`pgvector` similarity retrieval functions.
    - Storage API for uploading/referencing thumbnails in the `product-images` bucket.
  - **Do NOT introduce `psycopg` for the MVP.**
  - **Rationale:** One client, one credential model, HTTPS-only communication (avoids Supabase Free Tier's IPv6-only direct Postgres host and Supavisor pooler setup/URL-encoding complexity), and keeps `backend/venv` and future containers lean.
  - **Trade-offs:**
    - (+) Zero pooler/connection-lifecycle plumbing; works identically from local Windows, Colab, and container hosts.
    - (–) Less flexible than direct SQL for complex multi-statement transactions, bulk `COPY` loads, or arbitrary ad-hoc joins (handled via curated SQL RPC functions instead).
  - **Reference Note (if reconsidering later):** Direct Postgres host (`db.<project-ref>.supabase.co:5432`) is **IPv6-only** on Supabase Free Tier; any future `psycopg` adoption from IPv4 networks must use the **Supavisor shared pooler** (`*.pooler.supabase.com`: port `5432` Session mode or port `6543` Transaction mode).
- **Limitations & Reconsideration Triggers:**
  - Introduce `psycopg` (with clear boundary separation from Storage) only if we hit concrete needs that PostgREST + `.rpc()` cannot handle cleanly (e.g., complex multi-table ACID transactions or high-throughput bulk ingestion).
  - Revisit a dedicated vector engine (Qdrant/FAISS) if the catalogue grows past ~500k–1M vectors or query latency/DB RAM becomes a bottleneck. Revisit Cloudflare R2 if image egress approaches 5 GB/month.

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

## ADR-006: Pretrained Vision Models & Inference Runtime — Selected via M4 Benchmark
- **Status:** Accepted (Benchmarked Dec 31, 2026 in `notebooks/02_benchmark_models.ipynb`)
- **Decision:** Select **`Marqo/marqo-fashionSigLIP`** (`768`-d, **Apache 2.0 License**) served via **`onnxruntime` (`CPUExecutionProvider`)** using the published **`onnx/vision_model_int8.onnx`** (`89.6 MB`).
- **Measured Retrieval Benchmark (Leave-One-Out on 680 `600×800` Supabase products):**
  - **Article Type match:**
    - `patrickjohncyh/fashion-clip` (`512`-d): Recall@1 `0.8132`, Recall@5 `0.9471`, Precision@5 `0.7412`, MRR `0.8689`
    - **`Marqo/marqo-fashionSigLIP` (`768`-d):** Recall@1 **`0.8265`**, Recall@5 **`0.9529`**, Precision@5 **`0.7488`**, MRR **`0.8785`**
  - **Article Type + Base Colour match:**
    - `patrickjohncyh/fashion-clip` (`512`-d): Recall@1 `0.2912`, Recall@5 **`0.5809`**, Precision@5 `0.2303`, MRR `0.3978`
    - **`Marqo/marqo-fashionSigLIP` (`768`-d):** Recall@1 **`0.2971`**, Recall@5 `0.5779`, Precision@5 **`0.2312`**, MRR **`0.4034`**
- **Measured CPU Serving Runtime Benchmark (Isolated Subprocesses, 40-image sample):**
  - `SigLIP PyTorch FP32 (CPU)`: Artifact `~780 MB`, Peak RSS **`1673.1 MB`**, Latency `228.0 ms` p50 / `238.0 ms` p95 → *exceeds 512 MB free-tier container*.
  - `SigLIP ONNX FP32 (CPU)`: Artifact `354.5 MB`, Peak RSS **`677.6 MB`**, Latency `201.6 ms` p50 / `213.3 ms` p95 → *exceeds 512 MB free-tier container*.
  - **`SigLIP ONNX INT8 (CPU)`:** Artifact **`89.6 MB`**, Peak RSS **`206.8 MB`**, Latency **`150.6 ms` p50 / `157.7 ms` p95**, Mean Cosine Similarity vs. FP32 **`0.9883`** (min `0.9747`) → *fits 512 MB RAM with ~300 MB headroom for FastAPI + OS, 34% faster than PyTorch CPU, minimal accuracy drift*.
- **Important Verified API Reality Check (Dec 2026):**
  - Hugging Face **Inference Providers** (`router.huggingface.co`) give **$0 monthly credits** on free accounts (`HTTP 402`).
  - `Marqo/marqo-fashionSigLIP` uses custom code (`trust_remote_code=True`) and is **not** usable out of the box via generic serverless router endpoints.
- **Alternatives Considered:**
  - *`patrickjohncyh/fashion-clip`:* Strong runner-up (embeddings already stored in `product_embeddings_fashionclip`), slightly lower Recall@1/MRR on our catalogue.
  - *PyTorch FP32 / ONNX FP32 serving:* Both exceeded 512 MB RSS in isolated CPU benchmarks.
- **Advantages & Trade-offs:**
  - (+) Empirically justified model + runtime choice: **8× lower RAM** than PyTorch CPU, **34% lower latency**, **0.9883 cosine fidelity**, permissive **Apache 2.0** license.
  - (–) Query-time image encoding uses INT8 while offline catalogue embeddings are FP32 (verified `0.9883` cosine alignment; cross-precision retrieval works cleanly with normalized vectors).
- **Limitations & Reconsideration Triggers:** Re-evaluate if live user-uploaded street/mirror photos show domain-gap issues (would motivate garment cropping/detection in M8) or if container RSS approaches 450 MB under FastAPI load.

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
- **Status:** Accepted (Verify live container RSS in M7)
- **Verified Platform Checks (Dec 2026):**
  - **Hugging Face Spaces (user's new free account):** Both **Docker** and **Gradio** Spaces are locked behind paid plans — only **Static HTML Spaces** are free.
  - **Koyeb:** New accounts now require paid plans / credit card verification.
  - **Render Free Tier:** Verified **no credit card required**, **512 MB RAM**, ~0.1 CPU, **750 hrs/month**, Docker & Python native runtimes, 5 GB egress/month; spins down after **15 min** of inactivity (~30–60s cold start), ephemeral disk.
  - **Oracle Cloud Always Free / Google Cloud Run:** More RAM, but require a credit card for identity verification.
- **Decision:** Target **Render Free (512 MB RAM, Docker)** for the FastAPI + ONNX Runtime INT8 backend, validated by M4's measured **`206.8 MB` peak RSS** (vs. `1673.1 MB` PyTorch and `677.6 MB` ONNX FP32). Introduce **Docker and Docker Compose in M7** once dependencies stabilize, keeping backend containerization separate from Vercel's native frontend deployment.
- **Advantages & Trade-offs:**
  - (+) True **$0 budget, no credit card**, real live ML inference in production.
  - (–) 15-min idle sleep introduces ~30–60s cold starts requiring clear loading UX ("Waking up AI engine...").
- **Limitations & Reconsideration Triggers:** Re-evaluate hosting in M7 if full FastAPI + ONNX container RSS exceeds ~450 MB under load.

---

## ADR-009: Product Catalogue Dataset, Storage Pipeline & Shopping Links
- **Status:** Accepted — **strictly non-commercial portfolio use only**
- **Decision:**
  - Do **not** live-scrape Myntra, Meesho, or Flipkart (no free public API, fragile anti-bot blocks, ToS violations).
  - Use a **curated, balanced subset of 680 products** initially seeded from `paramaggarwal/fashion-product-images-small` metadata (`styles.csv`).
  - **Image resolution update (Dec 30, 2026):** The `Small` dataset stores tiny **`60×80` px** thumbnails (~1.2 KB each), which appeared blurry on cards and hurt visual encoder inputs. Upgraded the existing 680 image objects in place using Kaggle's full-resolution sibling **`paramaggarwal/fashion-product-images-dataset`** resized to crisp **`600×800` px JPEG (quality `85`)** with `?v=2` cache-busting on `image_url`.
  - Download, filter, and preprocess images **exclusively in Google Colab or Kaggle Notebooks** (never store the raw ~44k-image dataset locally).
  - Upload **resized thumbnails** to the Supabase Storage `product-images` bucket and insert cleaned product metadata into PostgreSQL (`products` table).
  - Never commit raw dataset files or images to GitHub.
  - Generate **transparent smart search links** on product cards (e.g., *"Search similar on Myntra / Flipkart"* built from title/color/article type query) rather than fake or broken direct product URLs.
- **Dataset Schema Verification (checked Dec 2026):**
  - ~44,000–44,400 `.jpg` images mapped by product ID (`images/<id>.jpg`).
  - `styles.csv` contains **10 columns:** `id`, `gender`, `masterCategory`, `subCategory`, `articleType`, `baseColour`, `season`, `year`, `usage`, `productDisplayName`.
  - **Schema mapping note:** `styles.csv` does **not** include `brand` or `price_inr`. Leave `price_inr` and `brand` nullable (do **not** fabricate fake prices silently; if adding demo pricing for budget testing later, label it explicitly as estimated/synthetic).
- **Licensing & Redistribution Verification (checked Dec 2026):**
  - Kaggle lists `paramaggarwal/fashion-product-images-small` under the **MIT License**.
  - **Critical copyright caveat:** The MIT License applies to the uploader's *compilation, CSV structuring, and packaging* — it does **not** waive third-party copyright over the underlying product photographs, which were originally sourced/scraped from **Myntra** (and respective brands/photographers).
  - **Therefore:**
    - Treat this strictly as a **non-commercial educational/portfolio demonstration**.
    - Do **not** redistribute the dataset or reuse these images in any commercial product/storefront.
    - Include explicit dataset attribution and this copyright notice in `README.md`.
    - Keep the hosted subset small (500–1,000 resized thumbnails) and respect takedown requests immediately if received.
  - *Other datasets reviewed:* **Fashionpedia** (annotations CC BY 4.0; images subject to Flickr/Unsplash licenses); **DeepFashion / DeepFashion2** (strictly non-commercial research only).
- **Alternatives Considered:**
  - *Live scraping Myntra/Flipkart:* Breaks reliably on CAPTCHAs/HTML changes; violates ToS.
  - *Manually curating 50–100 live product URLs:* Great for live links, too small for meaningful visual similarity retrieval.
  - *Self-shot or licensed stock fashion catalogue:* Cleanest IP rights, but impractical to assemble 500–1,000 labeled garments during a short MVP.
- **Advantages & Trade-offs:**
  - (+) Reliable demo, instant thumbnail loading via Supabase Storage, zero 404 product links, zero local disk bloat.
  - (+) Decoupled `products` schema allows swapping in official affiliate/product feeds later without rewriting ML retrieval code.
  - (–) Images carry third-party copyright restrictions (non-commercial demo only); no real live inventory/pricing.
- **Limitations & Reconsideration Triggers:** Replace the entire dataset with an approved affiliate/product API feed or properly licensed/consented photography before any commercial launch, public dataset redistribution, or monetization. Revisit subset size (500 vs. 1,000) if Supabase Storage (1 GB) or egress (5 GB/mo) usage becomes meaningful (1,000 resized JPEG thumbnails at ~25–50 KB each is only ~25–50 MB).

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
