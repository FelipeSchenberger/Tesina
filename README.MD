## Backend

```bash
docker compose up -d                    # PostgreSQL
cd backend
python -m poetry run uvicorn app.main:app --reload --port 8000
# → http://localhost:8000/docs
```
