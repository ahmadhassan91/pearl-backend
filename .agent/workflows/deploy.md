---
description: How to deploy CITE Drop-Off POC
---

## Prerequisites
- Heroku CLI installed and logged in
- Netlify CLI installed and logged in (or use manual deploy)
- Python 3.12+
- Node.js 18+

## Backend Deployment (Heroku)

1. **Prepare Backend**
   - Ensure `Procfile` exists in `apps/api`:
     ```
     web: uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
   - Ensure `requirements.txt` is up to date:
     ```bash
     cd apps/api
     pip freeze > requirements.txt
     ```
   - Commit changes:
     ```bash
     git add .
     git commit -m "Prepare for deployment"
     ```

2. **Create Heroku App**
   ```bash
   heroku create cite-dropoff-api
   ```

3. **Add Postgres Database**
// turbo
   ```bash
   heroku addons:create heroku-postgresql:mini -a cite-dropoff-api
   ```

4. **Deploy Code**
   ```bash
   git push heroku main
   ```
   *Note: If `apps/api` is a subdirectory, you might need `git subtree push --prefix apps/api heroku main` or configure Heroku to look in the subdir.* 
   *Better approach for monorepo*: Use `git subtree push`.
   ```bash
   git subtree push --prefix apps/api heroku main
   ```

5. **Seed Data (Remote)**
   - Run the seeder script against the remote DB:
     ```bash
     heroku run python3 ../../scripts/seed_lata_db.py -a cite-dropoff-api
     ```
     *Note: We might need to adjust the seeder to run within the Heroku environment or run it locally pointing to the remote DB URL.*
   
   *Alternative (Local Seed -> Remote)*:
   - Get the remote DB URL:
     ```bash
     heroku config:get DATABASE_URL -a cite-dropoff-api
     ```
   - Run seeder locally with remote URL:
     ```bash
     DATABASE_URL=<remote_url> python3 scripts/seed_lata_db.py
     ```

## Frontend Deployment (Netlify)

1. **Build Frontend**
   - Update `.env.production` in `apps/web` with the new Heroku API URL:
     ```
     VITE_API_URL=https://cite-dropoff-api.herokuapp.com
     ```
   - Build:
     ```bash
     cd apps/web
     npm install
     npm run build
     ```

2. **Deploy**
   ```bash
   netlify deploy --prod --dir=dist
   ```
