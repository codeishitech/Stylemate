# Stylemate

> **From Inspiration to Your Wardrobe.**  
> AI-powered fashion discovery and visual similarity search platform (portfolio MVP in active development).

---

## Project Status

**Current Milestone:** M2 complete (React/Vite/Tailwind foundation connected to FastAPI); preparing **M3 — Curated Catalogue & DB Read Path**.

What exists today:
- Working **FastAPI** backend (`backend/main.py`) with typed `pydantic-settings` config (`backend/app/core/config.py`), env-driven CORS, and 5 passing `pytest` tests (`backend/tests/test_health.py`).
- **React + TypeScript + Vite + Tailwind CSS** frontend (`frontend/`) with typed health-check service (`src/services/api.ts`).
- Initial **Supabase PostgreSQL + `pgvector`** schema (`backend/db/schema.sql`) with separate embedding tables (`512-d` and `768-d`) and Row Level Security enabled.
- Architecture & technology decision log ([DECISIONS.md](DECISIONS.md)) and archived initial blueprint ([docs/BLUEPRINT.md](docs/BLUEPRINT.md)).

Not implemented yet: dataset ingestion, catalogue API/UI, model benchmarking, visual search, outfit ranking, containerization, and deployment.

---

## Provisional Technology Stack

| Layer | Technology | Status |
|---|---|---|
| Frontend | React + TypeScript + Vite + Tailwind CSS | Planned (M2) |
| Backend | Python + FastAPI | Starter active |
| Database | Supabase PostgreSQL + `pgvector` (HNSW) | Schema ready |
| Image Storage | Supabase Storage (`product-images` bucket) | Bucket created |
| ML Experimentation | Google Colab / Kaggle (FashionCLIP & FashionSigLIP) | Planned (M4) |
| Inference Runtime | Pretrained fashion encoders (ONNX Runtime under evaluation) | Under evaluation (M4–M5) |
| Containerization | Docker & Docker Compose (backend) | Planned (M7) |
| Hosting | Vercel (frontend native); backend host TBD after resource tests | Under evaluation (M7) |

See [DECISIONS.md](DECISIONS.md) for rationale, verified free-tier limits, alternatives considered, and reconsideration criteria.

---

## Repository Structure

```text
stylemate/
├── backend/
│   ├── db/schema.sql        # Supabase PostgreSQL + pgvector + RLS schema
│   ├── .env.example         # Environment variable template (never commit .env)
│   ├── main.py              # Starter FastAPI app
│   └── requirements.txt     # Lightweight API dependencies
├── frontend/                # Current static prototype (migrates to Vite + React in M2)
├── DECISIONS.md             # Architecture Decision Records (ADRs)
└── README.md
```

---

## Running Locally (Current Baseline)

### Backend
From `D:\stylemate\backend`:

```powershell
.\venv\Scripts\python.exe -m uvicorn main:app --reload
```

- API root: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`
- Interactive docs (Swagger): `http://127.0.0.1:8000/docs`

### Frontend (current static prototype)
Open `frontend/index.html` in a browser (with the backend running) and click **Connect to Stylemate**.

---

## Environment & Security Rules
- Never commit `.env` files, API keys, or `SUPABASE_SERVICE_ROLE_KEY`.
- Keep local development lightweight — run PyTorch/model-weight downloads in Google Colab or Kaggle rather than locally.
- Add dependencies only when the corresponding milestone requires them.

## Dataset Attribution & Licensing Notice

Stylemate's planned demo catalogue uses a small, curated subset (500–1,000 items) of **Fashion Product Images (Small)** by **Param Aggarwal** (`paramaggarwal/fashion-product-images-small`) on Kaggle.

- **License & Copyright Caveat:** Although the Kaggle listing carries an **MIT License** (covering the uploader's compilation and CSV packaging), the underlying product photographs originate from third-party commercial sources (**Myntra** / respective brands and photographers).
- **Usage Scope:** Used strictly for **non-commercial, educational, and portfolio demonstration** purposes. No raw dataset files are committed to this repository, and the dataset is **not** redistributed for commercial use.
- **Commercial Transition:** Before any commercial release, all demo data and images must be replaced with properly licensed assets or approved affiliate/product feeds.

## Documentation
- [DECISIONS.md](DECISIONS.md) — Architecture decisions, trade-offs, and free-tier verification notes.
- [docs/BLUEPRINT.md](docs/BLUEPRINT.md) — Original project blueprint (PRD, initial architecture, roadmap).
