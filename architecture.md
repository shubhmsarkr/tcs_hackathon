Intelligent Branch Service Load and Customer Experience Optimizer — architecture.md

1. System Overview

This application is an AI-driven decision-support and workflow platform for bank branch networks. Rather than displaying passive historical wait times, it connects customer intake, short-term load forecasting, and one-click operational interventions into a closed loop:

Smart Gatekeeper (/kiosk): Captures a customer's request in plain language, classifies intent and complexity via LLM + rule guardrails, and routes them to either Digital Self-Service (QR Deflection), VIP / Complex Fast-Track, Nearby Low-Load Branch Redirection, or the Standard Queue.

Crystal Ball (Load Predictor): Trains a lightweight regression model on anonymized historical visit logs (branch_data.csv) and live counter state to forecast branch queue load and wait times across the next 2 hours (in 30-minute intervals).

Action Button (/manager): Combines live queue telemetry, 2-hour load forecasts, and NLP-extracted customer feedback themes to generate plain-English bottleneck explanations and one-click actions (staff reallocation, kiosk deflection, priority desk activation) that immediately recalculate projected wait times. Includes a Disruption Simulator to test peak surges and staff shortages live.

+-----------------------+          POST /kiosk/triage           +---------------------------+
|   Customer Kiosk UI   | ------------------------------------> |      FastAPI Backend      |
|  React JS (/kiosk)    | <---- QR / VIP / Redirect / Token --- |  (/backend/api & /db)     |
+-----------------------+                                       +-------------+-------------+
                                                                              |
                                                                Reads/Writes  |  Calls
                                                                SQLite State  |  ML + LLM
                                                                              v
+-----------------------+      GET /manager/dashboard (3s)      +-------------+-------------+
| Manager Command UI    | <------------------------------------ |   AI Engine (/backend/ai) |
| React JS (/manager)   | ---- POST /apply-action & /simulate ->|  - RF Load Forecaster     |
+-----------------------+                                       |  - Gemini Triage & Advisor|
                                                                |  - DEMO_MODE Fallback     |
                                                                +---------------------------+

2. Tech Stack & Design Guardrails

Core Stack

Frontend: React 18 (JavaScript only — .jsx / .js, no TypeScript), Vite, Tailwind CSS, react-router-dom, recharts (forecast charts), lucide-react (icons), qrcode.react (deflection QR codes).

Backend: Python 3.10+, FastAPI, Uvicorn, Pydantic v2, SQLite (sqlite3 / SQLAlchemy lightweight layer) seeded from CSV.

AI / ML: pandas, numpy, scikit-learn (RandomForestRegressor), google-genai (Gemini API with strict JSON schema output).

Live Sync Strategy: 3-second polling (setInterval) from /manager to GET /api/v1/manager/dashboard/{branch_id} (simpler and more reliable on hackathon Wi-Fi than WebSockets).

Deployment Targets: Vercel (Frontend) + Render or Azure Container Apps (Backend).

Strict UI & Code Guardrails

No Emojis: Do not use emojis anywhere in UI labels, buttons, alerts, or API text strings. Use lucide-react icons and structured status badges instead.

No Purple / Indigo Palettes: Use an authoritative, high-contrast banking operations palette defined as CSS variables in frontend/src/index.css:

Primary Dark Header / Sidebar: #0F172A (Deep Slate Navy)

Canvas Background: #F8FAFC (Cool Off-White)

Card Surface: #FFFFFF with 1px solid #E2E8F0 border

Primary Action Accent: #EA580C (Operational Amber-Orange; hover #C2410C)

Status Indicators: Normal #15803D (Green), Elevated #B45309 (Amber), Critical #B91C1C (Red)

Explicit States: Every view and button calling the API must render clear loading, error, and empty states.

Naming Conventions:

Python files, functions, variables, DB columns, CSV headers, and JSON keys: snake_case.

React components: PascalCase.jsx; JS hooks/utils: camelCase.js.

Environment variables: UPPER_SNAKE_CASE (zero hardcoded secrets).

3. Repository Structure & 4-Person Code Ownership

Each teammate owns specific folders so four parallel Antigravity (Hydrogen) sessions avoid overlapping file edits.

branch-optimizer/
├── architecture.md                         # FROZEN CONTRACT (All roles read; Person 4 updates on consensus)
├── .env.example                            # Template for required environment variables
├── data/
│   ├── generate_data.py                    # [Person 1] Synthetic multi-branch dataset generator
│   └── branch_data.csv                     # [Person 1] Generated anonymized dataset (300-600 rows)
├── backend/
│   ├── requirements.txt                    # [Person 1] Pinned Python dependencies
│   ├── main.py                             # [Person 1] FastAPI app entry, CORS, router mounting, DB seed
│   ├── config.py                           # [Person 1] Env loading (GEMINI_API_KEY, DEMO_MODE, FRONTEND_URL)
│   ├── db/
│   │   ├── database.py                     # [Person 1] SQLite connection & table initialization
│   │   └── state_store.py                  # [Person 1] Branch/counter state, queue updates, wait-time math, reset
│   ├── api/
│   │   ├── schemas.py                      # [Person 1] Pydantic v2 request/response models (matches Section 6)
│   │   ├── kiosk_routes.py                 # [Person 1] /api/v1/kiosk/* endpoints
│   │   └── manager_routes.py               # [Person 1] /api/v1/manager/* and /api/v1/branches endpoints
│   └── ai/
│       ├── forecaster.py                   # [Person 2] RandomForest 2-hour load & wait-time predictor
│       ├── triage_engine.py                # [Person 2] Customer request classifier + QR/VIP/Redirect logic
│       ├── advisor_engine.py               # [Person 2] Feedback theme extractor + plain-English action advisor
│       └── fallback_rules.py               # [Person 2] Deterministic offline/DEMO_MODE logic (zero API dependency)
├── frontend/
│   ├── package.json                        # [Person 4] Vite + React JS dependencies
│   ├── src/
│   │   ├── index.css                       # [Person 3 & 4] Tailwind + frozen CSS color variables
│   │   ├── App.jsx                         # [SHARED - FROZEN] Top nav + Routes (/kiosk, /manager)
│   │   ├── api/
│   │   │   └── client.js                   # [SHARED - FROZEN] Typed fetch wrappers for Section 6 endpoints
│   │   ├── pages/
│   │   │   ├── ManagerDashboard.jsx        # [Person 3] Main manager command center page
│   │   │   └── CustomerKiosk.jsx           # [Person 4] Customer token & smart gatekeeper page
│   │   └── components/
│   │       ├── manager/                    # [Person 3] ForecastChart, CounterGrid, ActionQueue, SimulatorBar
│   │       └── kiosk/                      # [Person 4] RequestForm, OutcomeCard, QRDeflectionModal, QuickPresets
└── tests/
    └── smoke_test.py                       # [Person 4] End-to-end API contract verification script

Role Ownership Matrix

Member

Owned Paths

Primary Deliverable

Person 1 (Data & Backend)

/data, /backend/api, /backend/db, /backend/main.py

Synthetic anonymized CSV, SQLite state store, wait-time math, FastAPI endpoints (with initial mocks in Hour 1).

Person 2 (AI Brain)

/backend/ai

RandomForestRegressor 2-hour forecaster, Gemini structured-JSON triage + manager advisor, and DEMO_MODE deterministic fallbacks.

Person 3 (Manager UI)

/frontend/src/pages/ManagerDashboard.jsx, /frontend/src/components/manager/*

Branch switcher, KPI strip, 2-hour forecast chart, R/Y/G counter cards, explainable AI action cards with one-click Apply, and Simulate Disruption bar.

Person 4 (Kiosk & Pitch)

/frontend/src/pages/CustomerKiosk.jsx, /frontend/src/components/kiosk/*, /tests, root setup

Interactive customer triage UI (with QR code, VIP pass, nearby branch card, and judge quick-fill presets), deployment, smoke tests, and pitch deck.

4. Data Schema & Branch Topology

4.1 Synthetic Network Topology (3 Branches)

branch_id

branch_name

distance_from_main_km

Default Demo State

BR_01

MG Road Main Branch

0.0

Overloaded (High KYC/Passbook queue, idle Cash counter, VIP waiting)

BR_02

Tech Park Express Branch

2.1

Low Load (Ideal target for customer redirection)

BR_03

West Market Branch

3.8

Moderate Load (Balanced staffing)

4.2 Standardized Counters per Branch

counter_id

counter_name

service_categories

Default avg_service_mins

CTR_1

Cash & Teller

["CASH_DEPOSIT_WITHDRAWAL"]

4.5

CTR_2

General Enquiries

["ACCOUNT_ENQUIRY", "PASSBOOK_CHEQUE"]

5.0

CTR_3

KYC & Documentation

["KYC_UPDATE"]

8.5

CTR_4

Loans & Priority Desk

["LOAN_WEALTH", "FRAUD_DISPUTE"]

15.0

4.3 Historical Dataset Schema (data/branch_data.csv)

Generate 400–600 rows covering 14 days (9:00 AM to 5:00 PM) with realistic lunch surges (1:00 PM–3:00 PM), Monday peaks, and occasional staff drops.

Column

Type

Example / Allowed Values

Privacy / Preprocessing Rule

visit_id

string

VIS_0001

Unique sequential ID

timestamp

ISO-8601 string

2026-12-08T13:30:00

Cleaned to 30-min buckets for forecasting

branch_id

string

BR_01, BR_02, BR_03

Exact branch code

customer_id

string

CUST_042

Anonymized (no names, phone numbers, or account numbers)

customer_tier

string

REGULAR, SENIOR, VIP

Drives priority routing

service_category

string

KYC_UPDATE, PASSBOOK_CHEQUE, ACCOUNT_ENQUIRY, CASH_DEPOSIT_WITHDRAWAL, LOAN_WEALTH, FRAUD_DISPUTE

Grouped standardized categories

digitally_resolvable

boolean

true / false

true for routine KYC phone/address, passbook, cheque book, statements

appointment_booked

boolean

true / false

Models scheduled vs walk-in traffic

staff_on_duty

integer

4 to 8

Total active staff at that hour

wait_time_mins

integer

3 to 58

Target variable for forecasting

service_duration_mins

integer

2 to 25

Actual counter handling duration

feedback_rating

integer

1 to 5

CSAT proxy

feedback_comment

string

"KYC counter scanner was slow and line did not move for 30 mins"

Unstructured text analyzed by advisor_engine.py

4.4 Deterministic Wait-Time Formula (Shared by Backend & AI)

To ensure the Manager Dashboard's Before -> After impact is mathematically consistent and predictable during the demo, compute counter wait time as:

effective_service_mins = base_service_mins * slowdown_multiplier  # 1.0 normal, 1.4 if scanner/system degraded
estimated_wait_mins = round((queue_length * effective_service_mins) / max(active_staff, 1))

Counter status thresholds:

GREEN (NORMAL): estimated_wait_mins < 12

YELLOW (ELEVATED): 12 <= estimated_wait_mins < 25

RED (CRITICAL): estimated_wait_mins >= 25

5. AI / ML Pipeline Specifications (/backend/ai)

5.1 Module A: 2-Hour Load Forecaster (forecaster.py)

Model: sklearn.ensemble.RandomForestRegressor(n_estimators=50, random_state=42) trained once on FastAPI startup using data/branch_data.csv (fast training under 1 second).

Features: branch_code, day_of_week, hour, minute_bucket (0 or 30), staff_on_duty, appointment_count.

Output: Four future 30-minute slots (+30m, +60m, +90m, +120m) containing predicted_visitors, predicted_wait_mins, and pressure_level (NORMAL, ELEVATED, CRITICAL).

Live Adjustment: Applies live disruption state (surge_delta, staff_delta, and applied mitigation actions) directly to the forecast inputs so clicking Apply Action or Simulate Disruption visibly shifts the 2-hour curve.

5.2 Module B: Smart Gatekeeper Triage (triage_engine.py)

Input: Customer free-text query, customer_tier, branch_id, and live wait times across all 3 branches.

Decision Priority:

If service_category is LOAN_WEALTH or FRAUD_DISPUTE, OR customer_tier == "VIP" with complex request -> VIP_FAST_TRACK (route directly to CTR_4).

Else if request is digitally resolvable (address/mobile update, statement, cheque book, passbook, balance check) AND current counter wait > 10 mins -> DIGITAL_DEFLECT (issue deep-link QR payload + estimated time saved; do not increment physical queue).

Else if target counter wait at current branch > 25 mins AND another branch within 5 km has wait < 12 mins -> REDIRECT_BRANCH (offer slot at BR_02 with distance & wait comparison).

Otherwise -> STANDARD_QUEUE (issue token and increment target counter queue_length by 1).

LLM + Fallback: Calls Gemini API with structured JSON output (12s timeout). If DEMO_MODE=true or the API call fails/times out, seamlessly routes through fallback_rules.py using deterministic keyword classification and crisp templated explanations.

5.3 Module C: Explainable Bottleneck & Action Advisor (advisor_engine.py)

Input: Current branch counter states, 2-hour forecast peaks, and the last 10 feedback_comment strings with feedback_rating <= 3.

Output:

feedback_themes: 2–3 concise root causes extracted from comments (e.g., "Slow biometric/KYC scanner at Counter 3", "Routine passbook visitors blocking general queue").

recommendations: Ranked list of 1–3 concrete actions with action_type, title, plain_english_reason, impact_summary, and projected_wait_reduction_mins:

REALLOCATE_STAFF: Triggered when any counter is RED and another counter has active_staff >= 1 and queue_length <= 3.

TRIGGER_DIGITAL_DEFLECTION: Triggered when CTR_2 or CTR_3 has > 8 routine visitors (deflects ~40% of routine queue via lobby kiosk/SMS).

OPEN_PRIORITY_DESK: Triggered when CTR_4 wait > 15 mins or VIP queue >= 2.

6. Frozen REST API Contracts (v1)

Base URL (Local): http://localhost:8000 Content-Type: application/json CORS Allowed Origins: http://localhost:5173, http://127.0.0.1:5173, and FRONTEND_URL env var.

Standard Error Format

{
  "error": true,
  "code": "BRANCH_NOT_FOUND",
  "message": "Branch BR_99 does not exist."
}

6.1 GET /api/v1/health

Health check and active AI mode verification.

Response 200 OK:

{
  "status": "ok",
  "demo_mode": false,
  "model_loaded": true,
  "active_branches": 3
}

6.2 GET /api/v1/branches

Returns summary cards for all branches (used by branch switcher and redirection lookups).

Response 200 OK:

{
  "branches": [
    {
      "branch_id": "BR_01",
      "branch_name": "MG Road Main Branch",
      "distance_km": 0.0,
      "avg_wait_mins": 38,
      "total_waiting": 34,
      "active_staff": 5,
      "status": "CRITICAL"
    },
    {
      "branch_id": "BR_02",
      "branch_name": "Tech Park Express Branch",
      "distance_km": 2.1,
      "avg_wait_mins": 6,
      "total_waiting": 5,
      "active_staff": 5,
      "status": "NORMAL"
    }
  ]
}

6.3 POST /api/v1/kiosk/triage

Called by Customer Kiosk (/kiosk). Classifies the visitor's request, updates live queue state if a physical token is issued, and returns the routing decision.

Request Body:

{
  "branch_id": "BR_01",
  "customer_tier": "REGULAR",
  "request_text": "I want to update my mobile number and request a new cheque book"
}

Response 200 OK (Example A — Digital Deflection):

{
  "triage_id": "TRG_1042",
  "branch_id": "BR_01",
  "decision": "DIGITAL_DEFLECT",
  "detected_service": "KYC_UPDATE",
  "digitally_resolvable": true,
  "token_number": null,
  "assigned_counter_id": null,
  "current_branch_wait_mins": 42,
  "estimated_resolution_mins": 2,
  "headline": "Skip the 42-minute queue — complete this on your phone in 2 minutes",
  "reasoning": "Mobile number and cheque book requests are self-service enabled. Deflecting this visit avoids a 16-person queue at Counter 3.",
  "qr_payload": "[https://bank-selfservice.demo/quick-action?service=KYC_UPDATE&ref=TRG_1042](https://bank-selfservice.demo/quick-action?service=KYC_UPDATE&ref=TRG_1042)",
  "redirect_branch": null,
  "queue_updated": false
}

Response 200 OK (Example B — VIP Fast-Track):

{
  "triage_id": "TRG_1043",
  "branch_id": "BR_01",
  "decision": "VIP_FAST_TRACK",
  "detected_service": "LOAN_WEALTH",
  "digitally_resolvable": false,
  "token_number": "VIP-07",
  "assigned_counter_id": "CTR_4",
  "current_branch_wait_mins": 5,
  "estimated_resolution_mins": 5,
  "headline": "Priority Fast-Track Token Issued: VIP-07",
  "reasoning": "High-value loan advisory requires specialist handling and has been routed directly to the Priority Desk (Counter 4) ahead of routine queues.",
  "qr_payload": null,
  "redirect_branch": null,
  "queue_updated": true
}

Response 200 OK (Example C — Nearby Branch Redirect):

{
  "triage_id": "TRG_1044",
  "branch_id": "BR_01",
  "decision": "REDIRECT_BRANCH",
  "detected_service": "CASH_DEPOSIT_WITHDRAWAL",
  "digitally_resolvable": false,
  "token_number": "A-41",
  "assigned_counter_id": "CTR_1",
  "current_branch_wait_mins": 34,
  "estimated_resolution_mins": 6,
  "headline": "Faster service available 2.1 km away (6 min wait)",
  "reasoning": "MG Road Main Branch has a 34-minute cash queue. Tech Park Express Branch currently has a 6-minute wait with open tellers.",
  "qr_payload": null,
  "redirect_branch": {
    "branch_id": "BR_02",
    "branch_name": "Tech Park Express Branch",
    "distance_km": 2.1,
    "wait_mins": 6
  },
  "queue_updated": true
}

(For STANDARD_QUEUE, decision is "STANDARD_QUEUE", token_number is populated e.g. "G-22", qr_payload and redirect_branch are null, and queue_updated is true.)

6.4 GET /api/v1/manager/dashboard/{branch_id}

Polled every 3 seconds by Manager Command Center (/manager). Returns complete live operational state, 2-hour load forecast, feedback root causes, and actionable recommendations.

Response 200 OK:

{
  "branch_id": "BR_01",
  "branch_name": "MG Road Main Branch",
  "last_updated": "2026-12-14T13:45:10Z",
  "active_scenarios": ["LUNCH_SURGE"],
  "kpis": {
    "avg_wait_mins": 38,
    "predicted_peak_wait_mins": 52,
    "total_waiting": 34,
    "active_staff": 5,
    "digital_deflections_today": 19,
    "vip_waiting": 3,
    "branch_status": "CRITICAL"
  },
  "counters": [
    {
      "counter_id": "CTR_1",
      "counter_name": "Cash & Teller",
      "active_staff": 2,
      "queue_length": 2,
      "estimated_wait_mins": 5,
      "status": "GREEN",
      "digitally_resolvable_count": 0
    },
    {
      "counter_id": "CTR_2",
      "counter_name": "General Enquiries",
      "active_staff": 1,
      "queue_length": 11,
      "estimated_wait_mins": 28,
      "status": "RED",
      "digitally_resolvable_count": 8
    },
    {
      "counter_id": "CTR_3",
      "counter_name": "KYC & Documentation",
      "active_staff": 1,
      "queue_length": 17,
      "estimated_wait_mins": 48,
      "status": "RED",
      "digitally_resolvable_count": 11
    },
    {
      "counter_id": "CTR_4",
      "counter_name": "Loans & Priority Desk",
      "active_staff": 1,
      "queue_length": 4,
      "estimated_wait_mins": 22,
      "status": "YELLOW",
      "digitally_resolvable_count": 0
    }
  ],
  "forecast_2h": [
    { "time_label": "+30m", "predicted_visitors": 42, "predicted_wait_mins": 44, "pressure_level": "CRITICAL" },
    { "time_label": "+60m", "predicted_visitors": 49, "predicted_wait_mins": 52, "pressure_level": "CRITICAL" },
    { "time_label": "+90m", "predicted_visitors": 38, "predicted_wait_mins": 36, "pressure_level": "CRITICAL" },
    { "time_label": "+120m", "predicted_visitors": 24, "predicted_wait_mins": 19, "pressure_level": "ELEVATED" }
  ],
  "feedback_insights": {
    "negative_comment_count": 7,
    "themes": [
      {
        "theme": "Slow KYC Document Scanner at Counter 3",
        "mentions": 4,
        "severity": "HIGH",
        "sample_quote": "Counter 3 scanner froze twice while waiting 35 minutes."
      },
      {
        "theme": "Routine Passbook & Phone Updates Blocking Queue",
        "mentions": 3,
        "severity": "MEDIUM",
        "sample_quote": "Too many people waiting just for passbook printing."
      }
    ]
  },
  "recommendations": [
    {
      "action_id": "ACT_REALLOC_CTR1_CTR3",
      "action_type": "REALLOCATE_STAFF",
      "priority": "HIGH",
      "title": "Move 1 Staff Member from Cash (CTR_1) to KYC (CTR_3)",
      "plain_english_reason": "Counter 1 has 2 staff serving only 2 visitors (5 min wait), while Counter 3 has 17 visitors (48 min wait) and 4 recent complaints about slow processing.",
      "projected_wait_before_mins": 48,
      "projected_wait_after_mins": 21,
      "params": {
        "from_counter_id": "CTR_1",
        "to_counter_id": "CTR_3",
        "staff_count": 1
      },
      "applied": false
    },
    {
      "action_id": "ACT_DEFLECT_CTR2_CTR3",
      "action_type": "TRIGGER_DIGITAL_DEFLECTION",
      "priority": "HIGH",
      "title": "Activate Digital Kiosk Deflection for Routine KYC & Passbook Visits",
      "plain_english_reason": "19 waiting visitors across Counters 2 and 3 have digitally resolvable requests (mobile updates, passbooks, cheque books).",
      "projected_wait_before_mins": 38,
      "projected_wait_after_mins": 19,
      "params": {
        "target_counter_ids": ["CTR_2", "CTR_3"],
        "deflect_ratio": 0.5
      },
      "applied": false
    }
  ],
  "recent_kiosk_events": [
    {
      "triage_id": "TRG_1043",
      "timestamp": "13:44:50",
      "decision": "VIP_FAST_TRACK",
      "detected_service": "LOAN_WEALTH",
      "token_number": "VIP-07"
    }
  ]
}

6.5 POST /api/v1/manager/apply-action

Applies a recommended intervention and returns immediate before/after impact metrics.

Request Body:

{
  "branch_id": "BR_01",
  "action_id": "ACT_REALLOC_CTR1_CTR3",
  "action_type": "REALLOCATE_STAFF",
  "params": {
    "from_counter_id": "CTR_1",
    "to_counter_id": "CTR_3",
    "staff_count": 1
  }
}

Response 200 OK:

{
  "applied": true,
  "action_id": "ACT_REALLOC_CTR1_CTR3",
  "summary": "Moved 1 staff member from Cash & Teller to KYC & Documentation.",
  "avg_wait_before_mins": 38,
  "avg_wait_after_mins": 24,
  "wait_reduction_mins": 14
}

6.6 POST /api/v1/manager/simulate

Triggers synthetic disruption scenarios (or resets the branch to baseline) for live judging demos.

Request Body:

{
  "branch_id": "BR_01",
  "scenario": "LUNCH_SURGE"
}

Allowed scenario enum values:

LUNCH_SURGE: Adds +12 routine visitors across CTR_2 and CTR_3, +3 visitors to CTR_1.

STAFF_SHORTAGE: Removes 1 staff member from CTR_3 or CTR_2 (min 1 total across branch) and shifts 2-hour forecast upward.

SCANNER_SLOWDOWN: Sets slowdown_multiplier = 1.4 on CTR_3 and injects a negative scanner feedback comment.

RESET: Restores all branches and counters to the clean initial demo snapshot.

Response 200 OK:

{
  "branch_id": "BR_01",
  "scenario_applied": "LUNCH_SURGE",
  "message": "Simulated post-lunch surge (+15 incoming visitors).",
  "new_avg_wait_mins": 49
}

7. Local Setup, Environment & Verification

7.1 Environment Variables (.env.example)

# Backend
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
DEMO_MODE=false
FRONTEND_URL=http://localhost:5173

# Frontend (frontend/.env)
VITE_API_BASE_URL=http://localhost:8000

7.2 Run Commands

# 1. Generate synthetic dataset (Person 1)
python data/generate_data.py

# 2. Start Backend (from repo root or /backend)
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 3. Start Frontend (in a second terminal)
cd frontend
npm install
npm run dev

7.3 Contract Verification Commands

# Health check
curl -s http://localhost:8000/api/v1/health

# Test Smart Gatekeeper (Digital Deflection)
curl -s -X POST http://localhost:8000/api/v1/kiosk/triage \
  -H "Content-Type: application/json" \
  -d '{"branch_id":"BR_01","customer_tier":"REGULAR","request_text":"I need to update my phone number"}'

# Test Manager Dashboard
curl -s http://localhost:8000/api/v1/manager/dashboard/BR_01

# Test Disruption Simulator + Reset
curl -s -X POST http://localhost:8000/api/v1/manager/simulate \
  -H "Content-Type: application/json" \
  -d '{"branch_id":"BR_01","scenario":"LUNCH_SURGE"}'

8. Live Judging Demo Script (3 Minutes)

Open Two Tabs Side-by-Side (or Dual Screen): /kiosk on one side, /manager (viewing BR_01 — MG Road Main Branch) on the other.

Show the Problem & Prediction: Point out BR_01 showing high wait times at Counter 3 (RED), idle staff at Counter 1 (GREEN), extracted customer feedback about the slow scanner, and the 2-hour forecast climbing to 52 minutes.

Trigger Smart Gatekeeper (Digital Deflection): On /kiosk, click preset "Update mobile number & cheque book". AI returns a QR Code to finish in 2 minutes—manager's Digital Deflections Today increments without adding to the physical line.

Trigger Smart Gatekeeper (VIP Fast-Track): On /kiosk, select VIP and type "Need ₹50 Lakh business loan advisory". AI issues VIP-07 straight to Counter 4 and it appears live in /manager within 3 seconds.

Apply One-Click Action: On /manager, click Apply on "Move 1 Staff Member from Cash to KYC" and "Activate Digital Kiosk Deflection". Show wait time and the 2-hour forecast curve drop live.

Stress Test: Click Simulate Lunch Surge or Staff Shortage to prove the AI recalculates dynamically, then hit Reset for the next judge.