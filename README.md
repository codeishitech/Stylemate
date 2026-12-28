# Stylemate

> **From Inspiration to Your Wardrobe.**  
> AI-powered fashion discovery and visual similarity search platform (portfolio MVP in active development).

---

## Project Status

**Current Milestone:** M0 — Repository hygiene, architecture log, and baseline setup.

What exists today:
- Working starter **FastAPI** backend (`backend/main.py`) with `/` and `/health` endpoints.
- Static HTML/CSS/JavaScript frontend prototype (`frontend/`) verifying backend connectivity.
- Initial **Supabase PostgreSQL + `pgvector`** schema (`backend/db/schema.sql`) with separate embedding tables for benchmarking (`512-d` and `768-d`) and Row Level Security enabled.
- Architecture & technology decision log ([DECISIONS.md](DECISIONS.md)).

Not implemented yet: React/Vite/Tailwind frontend migration, backend config/testing, dataset ingestion, model benchmarking, visual search, outfit ranking, containerization, and deployment.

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

## Documentation
- [DECISIONS.md](DECISIONS.md) — Architecture decisions, trade-offs, and free-tier verification notes.
