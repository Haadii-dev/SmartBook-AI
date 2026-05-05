# SmartBook AI

**Intelligent Scheduling & Booking Platform with AI-Powered Optimisation**

A full-stack SaaS-style platform that uses constraint-based AI to automatically generate optimised schedules for multi-venue activity providers — balancing staff availability, venue capacity, compliance requirements, and dynamic pricing in real time.

![Node.js](https://img.shields.io/badge/Node.js-18+-339933?logo=node.js&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerised-2496ED?logo=docker&logoColor=white)
![Stripe](https://img.shields.io/badge/Stripe-Payments-635BFF?logo=stripe&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-15%20passed-10b981)

---

## What This Project Demonstrates

| Capability | Implementation |
|---|---|
| **AI Scheduling (Genetic Algorithm)** | Multi-constraint optimisation allocating staff to sessions based on DBS compliance, qualifications, availability, and cost efficiency |
| **Venue Clustering (K-Means)** | Groups venues by geographic proximity and capacity for efficient staff allocation across sites |
| **Dynamic Pricing** | Rule-based engine adjusting prices based on demand, time-to-session, and peak periods |
| **Payment Integration** | Stripe Checkout with webhook handling for secure booking payments |
| **REST API with Auth** | Express.js API with JWT authentication and role-based access control |
| **Containerisation** | Docker Compose setup for backend, database, and AI service |
| **Testing** | 15 unit tests covering clustering, scheduling, and pricing logic |

---

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Client /      │────▶│   Express.js     │────▶│  PostgreSQL     │
│   Mobile App    │◀────│   REST API       │◀────│  Database       │
└─────────────────┘     └───────┬──────────┘     └─────────────────┘
                                │
                        ┌───────▼──────────┐
                        │  Python AI       │
                        │  Scheduling      │
                        │  Engine          │
                        │  ┌────────────┐  │
                        │  │ K-Means    │  │
                        │  │ Clustering │  │
                        │  ├────────────┤  │
                        │  │ Genetic    │  │
                        │  │ Algorithm  │  │
                        │  ├────────────┤  │
                        │  │ Dynamic    │  │
                        │  │ Pricing    │  │
                        │  └────────────┘  │
                        └──────────────────┘
                                │
                        ┌───────▼──────────┐
                        │  Stripe          │
                        │  Payments API    │
                        └──────────────────┘
```

---

## AI Scheduling Engine

The scheduling engine solves a multi-constraint optimisation problem using a genetic algorithm.

**Inputs:** Available staff (with qualifications, DBS status, availability), venues (capacity, location), sessions to schedule (activity type, age group, required staff ratio), and existing constraints.

**Process:**
1. **Venue Clustering (K-Means)** — Groups venues by capacity and geographic proximity to minimise travel time for staff across sites
2. **Schedule Optimisation (Genetic Algorithm)** — Evolves a population of candidate schedules over multiple generations, evaluating each against hard constraints (DBS compliance, staff ratios, no double-booking) and soft constraints (qualification matching, cost efficiency, balanced workload)
3. **Dynamic Pricing** — Adjusts session pricing based on demand, capacity utilisation, and time-to-session

### Example Output: Schedule Generation

The genetic algorithm produced an optimised schedule with **fitness score 153.03** and **zero constraint violations**:

```json
{
  "fitness": 153.03,
  "total_assignments": 5,
  "violations": [],
  "by_day": {
    "MONDAY": [
      { "session": "Morning Sports", "staff": "Charlie", "time": "9:00-12:00", "venue_cluster": 0 },
      { "session": "Morning Sports", "staff": "Alice", "time": "9:00-12:00", "venue_cluster": 0 },
      { "session": "Afternoon Arts", "staff": "Diana", "time": "13:00-16:00", "venue_cluster": 0 }
    ],
    "TUESDAY": [
      { "session": "Tuesday Swimming", "staff": "Charlie", "time": "10:00-12:00", "venue_cluster": 1 },
      { "session": "Tuesday Swimming", "staff": "Bob", "time": "10:00-12:00", "venue_cluster": 1 }
    ]
  },
  "by_staff": {
    "Alice":   { "dbs_cleared": true, "total_sessions": 1 },
    "Bob":     { "dbs_cleared": true, "total_sessions": 1 },
    "Charlie": { "dbs_cleared": true, "total_sessions": 2 },
    "Diana":   { "dbs_cleared": true, "total_sessions": 1 }
  }
}
```

All staff are DBS-cleared, minimum staff ratios are met, no double-bookings, and qualifications match session requirements.

### Example Output: Venue Clustering (K=3)

K-Means grouped 6 venues into 3 geographically coherent clusters:

```json
{
  "num_clusters": 3,
  "total_venues": 6,
  "clusters": [
    {
      "cluster_id": 0,
      "total_capacity": 75,
      "centroid": { "lat": 53.4, "lng": -2.16 },
      "venues": ["South Hall", "East Sports"]
    },
    {
      "cluster_id": 1,
      "total_capacity": 55,
      "centroid": { "lat": 53.475, "lng": -2.235 },
      "venues": ["North Park", "North Hall"]
    },
    {
      "cluster_id": 2,
      "total_capacity": 35,
      "centroid": { "lat": 53.4, "lng": -2.15 },
      "venues": ["South Centre", "East Pavilion"]
    }
  ]
}
```

North Park and North Hall correctly cluster together (both at ~53.47°N), while southern and eastern venues form separate clusters.

### Example Output: Dynamic Pricing

High demand (22/25 booked), last-minute booking (1 day before), peak period:

```json
{
  "final_price": 53.19,
  "base_price": 30,
  "factors": {
    "demand": 1.182,
    "time": 1.2,
    "peak": 1.25
  },
  "explanation": "Price adjusted for: high demand, last-minute booking, peak period"
}
```

Price increased from £30 base to £53.19 due to three compounding factors.

### Example Output: Booking

```json
{
  "message": "Booking confirmed (demo mode — no payment required)",
  "booking": {
    "id": "book_1777996492495",
    "status": "confirmed"
  }
}
```

In production, this redirects to Stripe Checkout. In demo mode, bookings auto-confirm.

---

## Tests

15 unit tests covering all three AI modules — clustering, scheduling, and pricing:

![Tests](docs/tests-passing.png)

---

## Quick Start

### Prerequisites
- Node.js 18+
- Python 3.11+
- Docker (optional, for containerised deployment)

### Run Locally

**Terminal 1 — AI Engine:**
```bash
cd ai-engine
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py              # Runs on port 5000
```

**Terminal 2 — Backend API:**
```bash
cd backend
npm install
cp ../.env.example .env    # Edit Stripe keys if needed
npm run dev                # Runs on port 3000
```

**Terminal 3 — Test it:**
```bash
# Health check
curl http://localhost:3000/health
curl http://localhost:5000/health

# Register and login
curl -X POST http://localhost:3000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Test","email":"test@example.com","password":"pass123","role":"admin"}'

# Generate optimised schedule
curl -X POST http://localhost:3000/api/schedule/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"staff":[...],"sessions":[...],"config":{"generations":150}}'
```

### Run with Docker

```bash
cd docker
docker-compose up --build
```

### Run Tests

```bash
cd ai-engine
python -m pytest tests/ -v
```

---

## API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/register` | No | Register a new user |
| POST | `/api/auth/login` | No | Login and receive JWT |
| GET | `/api/sessions` | No | List available sessions |
| GET | `/api/sessions/:id` | No | Get session details |
| POST | `/api/bookings` | JWT | Create a booking (triggers Stripe) |
| POST | `/api/bookings/webhook` | Stripe | Payment confirmation webhook |
| GET | `/api/bookings` | JWT | List user's bookings |
| POST | `/api/schedule/generate` | Admin | Generate optimised schedule (GA) |
| POST | `/api/schedule/cluster-venues` | Admin | Cluster venues (K-Means) |
| POST | `/api/schedule/pricing` | JWT | Calculate dynamic pricing |

---

## Project Structure

```
smartbook-ai/
├── backend/                    # Express.js REST API
│   ├── src/
│   │   ├── server.js           # Entry point
│   │   ├── middleware/
│   │   │   └── authMiddleware.js  # JWT auth & RBAC
│   │   └── routes/
│   │       ├── auth.js         # Registration & login
│   │       ├── bookings.js     # Stripe payments & bookings
│   │       ├── sessions.js     # Session management
│   │       └── schedule.js     # AI engine proxy
│   └── package.json
├── ai-engine/                  # Python AI scheduling engine
│   ├── scheduling/
│   │   ├── clustering.py       # K-Means venue clustering
│   │   ├── genetic.py          # Genetic algorithm optimiser
│   │   └── pricing.py          # Dynamic pricing engine
│   ├── tests/
│   │   └── test_scheduling.py  # 15 unit tests
│   ├── app.py                  # Flask API wrapper
│   └── requirements.txt
├── docker/
│   ├── docker-compose.yml
│   ├── Dockerfile.api
│   └── Dockerfile.ai
├── docs/                       # Sample API outputs
│   ├── schedule-output.json
│   ├── clustering-output.json
│   ├── pricing-output.json
│   └── booking-output.json
└── README.md
```

---

## Tech Stack

**Backend:** Node.js, Express.js, JWT, Stripe SDK, Axios
**AI Engine:** Python, Flask, Scikit-learn (K-Means), Genetic Algorithm (custom), NumPy
**Database:** PostgreSQL
**Infrastructure:** Docker, Docker Compose
**Testing:** Pytest

---

## License

MIT