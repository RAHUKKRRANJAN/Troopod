# Troopod AI Landing Page Personalizer

## 1. Project Overview
Troopod AI Landing Page Personalizer is a full-stack application that analyzes an ad creative (upload or URL), scrapes a landing page, and produces an AI-personalized enhanced HTML version based on message match and CRO principles. The app shows side-by-side previews and lets users download or copy the personalized HTML.

## 2. Architecture Diagram (ASCII)
```
+----------------------+        +--------------------------+
|      React UI        |        |       FastAPI API        |
| (Vite + Tailwind)    | -----> | /api/personalize         |
| Upload/URL + Preview |        | /api/preview/{id}        |
+----------+-----------+        +-------------+------------+
           |                                  |
           |                                  |
           v                                  v
+----------------------+        +--------------------------+
|  OpenAI GPT-4o Vision|        |  Scraper + HTML Parser   |
| Ad analysis + CRO    |        | httpx + BS4 + lxml       |
+----------+-----------+        +-------------+------------+
           |                                  |
           +---------------+------------------+
                           v
                 +----------------------+
                 | Output Validator     |
                 | structure/hallucinations
                 +----------------------+
```

## 3. Prerequisites
- Node.js 20+
- Python 3.11+
- OpenAI API key with GPT-4o access
- Docker + Docker Compose (optional but recommended)

## 4. Quick Start (Docker Compose)
1. Clone this repository and open the root folder.
2. Create backend environment file:
   - Copy backend/.env.example to backend/.env
   - Add your OPENAI_API_KEY
3. Run:
```bash
docker compose up --build
```
4. Open:
- Frontend: http://localhost:3000
- Backend health: http://localhost:8000/api/health

If ports 3000 or 8000 are already in use, run with overrides:
```bash
# PowerShell
$env:BACKEND_PORT="8001"
$env:FRONTEND_PORT="3001"
docker compose up --build
```

## 5. Manual Setup
### Backend
```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# edit .env with your OPENAI_API_KEY
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend will run on http://localhost:5173 and proxy /api to backend.

## 6. Environment Variables
Backend .env variables:
- OPENAI_API_KEY: OpenAI API key
- OPENAI_MODEL: default gpt-4o
- MAX_IMAGE_SIZE_MB: upload limit, default 10
- SCRAPE_TIMEOUT_SECONDS: scraper timeout, default 15
- MAX_RETRIES: retry attempts, default 3
- CACHE_TTL_SECONDS: API cache TTL seconds, default 300
- CORS_ORIGINS: comma-separated origins
- UPLOAD_DIR: storage for preview files

Frontend:
- VITE_API_URL: backend base URL, default / in dev or provided in docker

## 7. How It Works
1. User enters landing page URL and ad input (file or URL).
2. Backend validates inputs and checks cache (URL + image hash).
3. AdAnalyzerAgent uses GPT-4o vision to extract messaging, CTA, tone, audience, palette, and benefits.
4. PageScraperAgent fetches HTML and extracts sections/headlines/CTAs/images.
5. CROPersonalizerAgent prompts GPT-4o to enhance existing HTML while preserving structure/scripts/navigation/legal blocks.
6. OutputValidatorAgent checks for hallucinations, missing structure, missing links/scripts, malformed HTML, and CTA quality.
7. Frontend renders insights and side-by-side preview; user can download/copy personalized HTML.

## 8. Hallucination Handling
- Prompt-level instruction forbids fake stats/placeholders.
- Output validator scans for placeholder text, fake phone patterns, fabricated large stats, and suspicious image references.
- If suspicious content appears, validator attempts cleanup/restoration and surfaces warnings in UI.

## 9. Broken UI Handling
- Validator restores missing head/body/nav/footer when missing.
- Missing scripts and links from original are re-injected.
- HTML is reparsed and prettified with BeautifulSoup.
- Frontend iframes use srcDoc with sandbox to avoid CORS rendering issues.
- UI includes fallback preview messaging.

## 10. Inconsistent Output Handling
- OpenAI calls run with low temperature (0.3).
- Strict JSON response_format is used.
- Pydantic validation enforces response schema.
- Retry with exponential backoff via tenacity.
- Cache ensures same URL + image input reuses stable output.

## 11. API Endpoints
- GET /api/health
  - Returns service status and UTC timestamp.
- POST /api/personalize
  - multipart/form-data:
    - landing_page_url (required)
    - ad_image (optional file)
    - ad_image_url (optional string)
  - Requires at least one ad source.
- POST /api/save-preview
  - body: { "html": "..." }
  - returns preview session id and URL.
- GET /api/preview/{session_id}
  - Returns saved personalized HTML.

## 12. Known Limitations
- Static scraping cannot render all JavaScript-heavy page content.
- Extremely large HTML pages are chunked and may be partially personalized.
- Some external assets in iframes may be blocked by the source site CSP/X-Frame-Options.
- AI output quality depends on image clarity and page quality.

## 13. Future Improvements
- Browser-based renderer (Playwright) for JS-heavy scraping.
- Rich diff visualizer at section and sentence level.
- Multi-variant personalization and A/B export.
- Authentication and persistent project history.
- Better semantic section alignment using DOM tree + embeddings.

## Deployment Notes (Vercel + Render/Railway)
### Frontend on Vercel
1. Import frontend folder as a Vercel project.
2. Build command: npm run build
3. Output directory: dist
4. Set env VITE_API_URL to your backend public URL.

### Backend on Render or Railway
1. Deploy backend folder as Python web service.
2. Start command: uvicorn main:app --host 0.0.0.0 --port $PORT
3. Add environment variables from backend/.env.example.
4. Ensure uploads directory is writable.

Live demo link: You can generate this after deployment by combining your Vercel URL and Render/Railway URL.
