# AI EduCareer Nexus

> End-to-end AI platform: classroom tracking → career placement

## Architecture Overview

```
Student → Smart Attendance (FaceNet) → Engagement Engine (CNN + MediaPipe + BERT)
       → Skill Profiling (K-Means + Classifiers) → Job Matching (Content-Based)
       → Career Recommendations
```

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Tailwind CSS + Recharts |
| Backend | FastAPI (Python 3.11) |
| AI/ML | PyTorch, TensorFlow, scikit-learn, HuggingFace |
| Database | PostgreSQL 15 + Redis 7 |
| DevOps | Docker, Docker Compose, GitHub Actions |

## Quick Start

### Prerequisites
- Docker & Docker Compose v2+
- 8GB RAM minimum (16GB recommended for ML models)
- CUDA GPU optional (CPU fallback supported)

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/ai-educareer-nexus.git
cd ai-educareer-nexus
cp .env.example .env
# Edit .env with your credentials
```

### 2. Launch with Docker Compose

```bash
docker-compose up --build -d
```

### 3. Initialize Database

```bash
docker-compose exec backend alembic upgrade head
docker-compose exec backend python scripts/seed_data.py
```

### 4. Access Applications

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| pgAdmin | http://localhost:5050 |
| Redis Commander | http://localhost:8081 |

## Folder Structure

```
ai-educareer-nexus/
├── backend/                    # FastAPI application
│   ├── app/
│   │   ├── api/routes/         # REST API endpoints
│   │   ├── core/               # Config, security, middleware
│   │   ├── db/                 # Database connection & session
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Business logic layer
│   │   │   ├── ai/             # AI model inference services
│   │   │   ├── auth/           # Authentication services
│   │   │   └── jobs/           # Job recommendation services
│   │   └── utils/              # Shared utilities
│   └── migrations/             # Alembic database migrations
├── frontend/                   # React application
│   └── src/
│       ├── components/         # Reusable UI components
│       ├── pages/              # Route pages
│       ├── contexts/           # React context providers
│       ├── hooks/              # Custom React hooks
│       └── services/           # API client services
├── ml/                         # Machine Learning modules
│   ├── models/
│   │   ├── attendance/         # Face recognition + liveness
│   │   ├── engagement/         # Emotion + attention + NLP
│   │   ├── skill_profiling/    # K-Means + skill classifier
│   │   └── job_matching/       # Content-based recommender
│   ├── training/               # Model training scripts
│   └── utils/                  # ML utilities
├── docker/                     # Dockerfile configs
├── scripts/                    # Utility scripts
└── sample_data/                # Test datasets
```

## Test Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@nexus.edu | Admin@123 |
| Teacher | teacher@nexus.edu | Teacher@123 |
| Student | student@nexus.edu | Student@123 |

## Deployment

See [docs/deployment.md](docs/deployment.md) for production deployment guide.
