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

| ID | Topic | Status | Summary |
|---|---|---|---|
| ADR-001 | MVP Scope & Architecture | Accepted | Focused visual-search + outfit-ranking MVP; decoupled frontend / ML API / DB |
| ADR-002 | Frontend & Hosting | Accepted | React + TypeScript + Tailwind CSS (Vite) on Vercel Hobby |
| ADR-003 | Backend Framework | Accepted | FastAPI (extending existing `backend/main.py`) |
| ADR-004 | Database, Storage & Vector Search | Accepted | Supabase Free Tier (PostgreSQL + `pgvector` HNSW + Storage) |
| ADR-005 | Vector Table Schema | Accepted | Separate `product_embeddings` table keyed by `model_name` |
| ADR-006 | Vision Models | Provisional (Benchmark) | `patrickjohncyh/fashion-clip` (512-d) vs. `Marqo/marqo-fashionSigLIP` (768-d) |
| ADR-007 | Embedding Generation | Accepted | Cloud notebooks (Google Colab / Kaggle) — zero local ML weights |
| ADR-008 | ML Backend Hosting | Provisional (Verify) | Verify HF Spaces free creation limits; fallback to Gradio ZeroGPU or ONNX on Render/Koyeb |
| ADR-009 | Product Dataset & Links | Provisional (Verify) | Curated 500–1,000 item public dataset + honest retail search links (no scraping) |
| ADR-010 | Auth & Local Dev Hygiene | Accepted | No login wall; lightweight local env; `.env` + `.gitignore` before first commit |
| ADR-011 | Deferred / Stretch Scope | Deferred | Garment detection, AI Fashion Buddy (free API), LightGBM, self-hosted LLMs |

---

## ADR-001: MVP Scope & Decoupled Modular Architecture
- **Status:** Accepted
- **Decision:** Build a decoupled three-part architecture (static frontend + FastAPI ML backend + Supabase DB/storage) focused on image-based visual search, embedding generation, vector retrieval, rule-based outfit ranking, and measurable offline evaluation. Keep the FastAPI backend as a modular monolith (clean internal modules, not microservices).
- **Reason:** Fits a 7-day timeline while still showcasing production ML patterns (separation of concerns, offline batch pipelines, reproducible evaluation).
- **Alternatives Considered:**
  - *Full microservices (separate Vision, Retrieval, Recommendation, LLM containers):* Over-engineered for 1 week and impossible to host cleanly on free tiers.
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
- **Limitations & Reconsideration Triggers:** Revisit a dedicated vector engine (Qdrant/FAISS) if the catalogue grows past ~500k–1M vectors or query latency/DB RAM becomes a bottleneck. Revisit Cloudflare R2 if image egress approaches 5 GB/month.

---

## ADR-005: Separate `product_embeddings` Table Keyed by Model
- **Status:** Accepted
- **Decision:** Store embeddings in a dedicated `product_embeddings` table (keyed by `product_id`, `model_name`, `embedding_type`) rather than as a column on `products`. Note: since `pgvector` indexes work best on fixed dimensions, use model-specific partial tables or separate vector columns/tables (e.g., `embeddings_fashionclip` at 512-d vs. `embeddings_fashionsiglip` at 768-d) if both models stay indexed simultaneously with HNSW.
- **Reason:** FashionCLIP (`512` dims) and FashionSigLIP (`768` dims) have **different vector sizes and incompatible vector spaces**. Separating them lets us benchmark both models cleanly on the exact same catalogue without altering product metadata.
- **Alternatives Considered:**
  - *Single `embedding` column on `products`:* Forces destructive migrations whenever changing models.
- **Advantages & Trade-offs:**
  - (+) Clean A/B benchmarking; treats embeddings as regenerable derived data.
  - (–) Slightly more careful SQL join and HNSW index setup.
- **Limitations & Reconsideration Triggers:** Simplify to a single active model table only after benchmarking completes and if free DB storage (500 MB) gets tight (500–1,000 items × 2 models is only a few MB, so easily fits).

---

## ADR-006: Pretrained Vision Models — Benchmark Before Selecting
- **Status:** Provisional (Benchmark in Day 3/4)
- **Decision:** Benchmark two open-weight fashion vision-language models on our curated dataset before committing to one for deployment:
  1. **`patrickjohncyh/fashion-clip`** — **MIT License**, ~150M params, **512-dim** embeddings (updated FashionCLIP 2.0 based on `laion/CLIP-ViT-B-32-laion2B-s34B-b79K`).
  2. **`Marqo/marqo-fashionSigLIP`** — **Apache 2.0 License**, ~203M params, **768-dim** embeddings (~600–800 MB FP32; requires `trust_remote_code=True` in `transformers` or `open_clip_torch`).
- **Important Verified Reality Check (Dec 2026):**
  - Hugging Face **Inference Providers** (`router.huggingface.co`) give **$0 monthly credits** on free accounts (`HTTP 402`).
  - `Marqo/marqo-fashionSigLIP` uses custom code (`trust_remote_code=True`) and is **not** usable out of the box via generic serverless router endpoints.
  - Therefore, **do not assume free hosted Hugging Face Inference API access** for either model.
- **Alternatives Considered:**
  - *Generic OpenAI CLIP (`ViT-B/32`):* Baseline option worth including in the benchmark notebook to show *why* fashion fine-tuning improves Recall@K.
  - *Training a custom model from scratch:* Out of scope for 1 week and unnecessary given strong pretrained fashion encoders.
- **Advantages & Trade-offs:**
  - (+) Both licenses (MIT / Apache 2.0) are permissive and portfolio-safe.
  - (+) Comparing them quantitatively (Recall@K, Precision@K, embedding time, RAM/disk footprint) gives strong AI/ML Engineer portfolio credibility.
  - (–) Running inference on a free server requires solving the hosting/RAM constraint (see ADR-008).
- **Limitations & Reconsideration Triggers:** If `marqo-fashionSigLIP` proves too slow or memory-heavy on free CPU hosting, select `fashion-clip` (or an INT8/FP16 ONNX-quantized vision encoder only, since text encoder isn't needed for pure image-to-image search).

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

## ADR-008: ML Backend Hosting Strategy (VERIFICATION REQUIRED)
- **Status:** Provisional — **must verify account permissions before building**
- **Decision:** Intended target is **Hugging Face Spaces** (`CPU basic`: 2 vCPU, 16 GB RAM, ephemeral disk, sleeps after 48h inactivity). However, **verification surfaced an important restriction:**
  - Per current Hugging Face Spaces docs (Dec 2026), **creating new Docker Spaces (and standard CPU Gradio Spaces) may require a Hugging Face PRO subscription ($9/mo)** on personal accounts.
  - Free personal accounts (verified email, >30 days old) are guaranteed access to **Static HTML Spaces** and up to **2 Gradio Spaces on ZeroGPU**.
- **Action Required (Day 1):** Log into your Hugging Face account and check which Space SDK/hardware options are unlocked at $0 before writing deployment code.
- **Pre-Planned $0 Fallbacks (if Docker Spaces require PRO):**
  1. **Fallback A — Gradio ZeroGPU Space (Free):** Host the vision encoder inside a Gradio Space on ZeroGPU (optionally exposing a clean API via Gradio client/HTTP or `gr.mount_gradio_app`). Best ML performance and $0.
  2. **Fallback B — Render or Koyeb Free Tier (512 MB RAM, no card) + Quantized ONNX Vision Encoder:** Export *only* the image encoder (e.g., `fashion-clip` vision encoder is ~353 MB FP32, ~90–100 MB quantized INT8 in ONNX Runtime without PyTorch!) so FastAPI stays comfortably under 512 MB RAM. Cold starts: Render sleeps after 15 min, Koyeb after 1 hr.
  3. **Fallback C — Oracle Cloud Always Free / Google Cloud Run:** More RAM, but requires a credit card for identity verification (avoid unless user opts in).
- **Advantages & Trade-offs:**
  - (+) Verifying early prevents losing Day 6–7 to an unexpected paywall.
  - (–) Cold starts (~30–60s) on any $0 sleeping host require clear UX messaging ("Waking up AI engine...").
- **Limitations & Reconsideration Triggers:** Choose the final hosting path immediately after checking the HF dashboard on Day 1.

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
- **Status:** Deferred (Post-MVP or Day 6 Stretch)
- **Deferred items:**
  - **Multi-garment detection/segmentation** (e.g., YOLO/Fashionpedia/Grounding DINO): Stretch goal after single-item visual search + evaluation are complete.
  - **AI Fashion Buddy (LLM chat):** Do *not* self-host Qwen on free tiers. Stretch goal via free-tier external API (e.g., Gemini API or Groq) grounded in real Postgres query results.
  - **LightGBM personalized ranking:** Requires real user interaction logs (`impression`, `click`, `swap`, `save`), which don't exist at launch. We will design our ranking interface cleanly and optionally log interactions so ML ranking can slot in later.
  - **Virtual try-on / full digital wardrobe:** Out of scope for 7-day MVP.
