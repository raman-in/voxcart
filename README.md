# VoxCart — Smart In-Store Voice Shopping Assistant

Gemini Live (Speech-to-Speech) powered voice assistant for physical retail stores.  
Customers scan a QR code, open a browser or mobile session, and speak their needs. The agent discovers products, checks live inventory, guides to aisle/shelf, and creates time-limited reservations — all grounded in backend data.

## Architecture

- **Backend**: FastAPI WebSocket server  
  Bridges browser/mobile ↔ Gemini Live API (`google-genai` SDK)  
  Registers retail tools as Function Declarations  
  Strict grounding: all prices, stock, and locations come from mock DB

- **Web Frontend** (`frontend/`): React + `useGeminiLive` hook  
  Full conversation panel, product grid, reservations

- **Mobile UI** (`voxcart-mobile/`): Phone-style React interface  
  QR scan splash → voice session → product cards + reservations  
  Designed for demo (Chrome device toolbar or real phone)

## Quick Start

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set GEMINI_API_KEY or GOOGLE_CLOUD_PROJECT
uvicorn main:app --reload --port 8080
```

### 2. Web Frontend

```bash
cd frontend
npm install
npm start
```
Open http://localhost:3000

### 3. Mobile UI (demo)

```bash
cd voxcart-mobile
npm install
npm start
```
Open http://localhost:3001  
Use Chrome device toolbar for a phone frame.

## Tools

- `search_products` — search by category or list all products
- `compare_products` — side-by-side comparison
- `check_store_inventory` — live stock at a branch
- `get_product_location` — aisle and shelf location
- `get_store_offers` — current offers for a category
- `reserve_product` — place a time-limited hold (requires customer name)

## Guardrails

- Never invents products, prices, or stock — all answers come from tool results.
- Reservations require a customer name and recheck inventory.
- No payment handling — only time-limited holds.
- Duplicate reservations for the same product + name are blocked.
- Session can be closed by voice (“please close the session”) or button.

## Project Structure

```
voxcart/
├── backend/          # FastAPI + Gemini Live WebSocket
│   ├── main.py
│   ├── tools.py
│   └── mock_db.py
├── frontend/         # React web UI (port 3000)
└── voxcart-mobile/   # Phone-style React UI (port 3001)
```

## Environment Variables (backend/.env)

| Variable | Required | Description |
|----------|----------|-------------|
| `GEMINI_API_KEY` | Optional | AI Studio key (fallback) |
| `GOOGLE_CLOUD_PROJECT` | Optional | Vertex AI project ID |
| `GOOGLE_CLOUD_LOCATION` | Optional | e.g. `us-central1` or `global` |
| `MODEL` | Optional | Live model name |

## Demo Flow

1. Start backend + mobile UI.
2. Open mobile UI → QR scan splash appears.
3. Click **Start Voice**.
4. Ask for products, location, or reservation.
5. Reservation card appears with reference.
6. Say “please close the session” or click End Session.
