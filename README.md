# VoxCart — Smart In-Store Voice Shopping Assistant

Gemini Live (Speech-to-Speech) powered voice assistant for physical retail stores.  
Customers scan a QR code, open a browser session, and speak their needs. The agent discovers products, checks live inventory, guides to aisle/shelf, and creates time-limited reservations — all grounded in backend data.

## Architecture

- **Frontend**: React + `useGeminiLive` hook  
  Browser mic → 16 kHz PCM → WebSocket → Backend  
  Backend → 24 kHz PCM → Speakers + UI tool results

- **Backend**: FastAPI WebSocket server  
  Bridges browser ↔ Gemini Live API (`google-genai` SDK)  
  Registers 6 retail tools as Function Declarations  
  Strict grounding: all prices, stock, and locations come from mock DB

- **Tools**: `search_products`, `compare_products`, `check_store_inventory`,  
  `get_product_location`, `get_store_offers`, `reserve_product`

## Quick Start

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=your_key
uvicorn main:app --reload --port 8080
```

### 2. Frontend

```bash
cd frontend
npm install
npm start
```

Open http://localhost:3000, click **Start Voice Session**, and speak.

### 3. Environment

| Variable | Required | Description |
|----------|----------|-------------|
| `GEMINI_API_KEY` | Yes | From Google AI Studio |
| `MODEL` | No | Default: `gemini-2.5-flash-native-audio-preview-09-2025` |

## Guardrails

- Never invents products, prices, or stock — all answers come from tool results.
- Reservations require explicit confirmation and recheck inventory.
- No payment handling — only time-limited holds + POS handoff.
- Human escalation supported via conversation.

## Deployment (Cloud Run)

```bash
# Backend
gcloud run deploy voxcart-backend --source backend --allow-unauthenticated

# Frontend (static)
npm run build
# Deploy build/ to Firebase Hosting, Cloud Storage, or any static host
```

## Project Structure

```
voxcart/
├── backend/
│   ├── main.py          # FastAPI + Gemini Live WebSocket
│   ├── tools.py         # Function declarations + executor
│   ├── mock_db.py       # Catalogue, inventory, locations, reservations
│   └── requirements.txt
└── frontend/
    └── src/
        ├── useGeminiLive.js   # Bidirectional audio hook
        └── App.js             # UI
```

## Notes

- Audio format: Input 16-bit PCM 16 kHz mono; Output 24 kHz.
- Native VAD and interruption handling are provided by Gemini Live.
- For production: replace mock DB with real PIM/POS/ERP APIs, add auth, and use ephemeral tokens for client-side Live API if desired.
