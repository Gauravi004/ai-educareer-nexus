# Deployment Guide — AI EduCareer Nexus

## Prerequisites

- Ubuntu 22.04+ server (min 8GB RAM, 4 vCPUs)
- Docker Engine 24+ and Docker Compose v2+
- Domain name with DNS pointed to server
- SSL certificate (via Certbot/Let's Encrypt)

---

## 1. Server Setup

```bash
# Install Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt-get install docker-compose-plugin

# Clone repository
git clone https://github.com/your-org/ai-educareer-nexus.git
cd ai-educareer-nexus
```

## 2. Environment Configuration

```bash
cp .env.example .env

# Edit with production values
nano .env

# Critical settings to change:
# SECRET_KEY=<generate with: openssl rand -hex 32>
# POSTGRES_PASSWORD=<strong-password>
# CORS_ORIGINS=https://yourdomain.com
# MODEL_DEVICE=cuda  # if GPU available
```

## 3. Train ML Models

```bash
# Run model training (one-time setup)
docker-compose run --rm backend python ml/training/train_skill_models.py
```

## 4. Start Services

```bash
# Production mode (no dev tools)
docker-compose up -d

# Initialize database
docker-compose exec backend alembic upgrade head

# Seed initial data
docker-compose exec backend python scripts/seed_data.py

# Seed job listings
docker-compose exec backend python -c "
import asyncio
from scripts.seed_data import seed
asyncio.run(seed())
"
```

## 5. Nginx Reverse Proxy

```nginx
# /etc/nginx/sites-available/nexus
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Backend API
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        client_max_body_size 15M;
    }

    # WebSocket
    location /ws/ {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/nexus /etc/nginx/sites-enabled/
sudo certbot --nginx -d yourdomain.com
sudo nginx -t && sudo nginx -s reload
```

## 6. GPU Support (Optional)

```bash
# Install NVIDIA Container Toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list \
  | sudo tee /etc/apt/sources.list.d/nvidia-docker.list
sudo apt-get update && sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker

# Update .env
MODEL_DEVICE=cuda

# Add to docker-compose.yml backend service:
# deploy:
#   resources:
#     reservations:
#       devices:
#         - driver: nvidia
#           count: 1
#           capabilities: [gpu]
```

## 7. Monitoring

```bash
# View logs
docker-compose logs -f backend
docker-compose logs -f ml_worker

# Celery monitoring (Flower)
docker-compose --profile dev up flower
# Visit http://localhost:5555

# Database admin
docker-compose --profile dev up pgadmin
# Visit http://localhost:5050
```

## 8. Updating

```bash
git pull origin main
docker-compose pull
docker-compose up -d --no-deps --build backend frontend
docker-compose exec backend alembic upgrade head
```

## 9. Backup

```bash
# Database backup
docker-compose exec postgres pg_dump -U nexus_user nexus_db > backup_$(date +%Y%m%d).sql

# Restore
cat backup.sql | docker-compose exec -T postgres psql -U nexus_user nexus_db
```

---

## Architecture Diagram

```
Internet → Nginx (SSL) → Frontend (React :3000)
                       → Backend API (FastAPI :8000)
                           → PostgreSQL :5432
                           → Redis :6379
                           → ML Worker (Celery)
                               → Model files (/models/)
                               → Uploaded files (/uploads/)
```

## Performance Tuning

| Service | Recommendation |
|---------|---------------|
| PostgreSQL | Set `shared_buffers=2GB`, `effective_cache_size=6GB` |
| Redis | Enable AOF persistence for data durability |
| Uvicorn | Use `--workers 4` for multi-core in production |
| ML Models | Use CUDA GPU for 10x faster inference |
| Face Recognition | Cache embeddings in Redis for repeated lookups |
