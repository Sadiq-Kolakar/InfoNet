# INFONET

**College Information Management System powered by a Knowledge Graph**

INFONET is a web-based information platform for Siddaganga Institute of Technology (SIT), Tumakuru. It organizes institutional information into a connected knowledge graph, making college information easier to explore and understand.

## Features

- **Institution Overview** — Explore institutional information and departments.
- **People Directory** — Browse faculty and other institutional people.
- **Academic Information** — View academic calendar and available programs.
- **Laboratories and Departments** — Explore institutional entities and their relationships.
- **Interactive Knowledge Graph** — Visualize connected entities and relationships.
- **Data Quality** — Expose dataset quality information and known limitations.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | Neo4j AuraDB |
| Graph Visualization | Cytoscape.js |

## Repository Structure

```text
InfoNet/
├── backend/       # FastAPI backend and tests
├── frontend/      # React frontend
├── .gitignore
└── README.md
```

## Prerequisites

- Python 3.11 or later
- Node.js and npm
- A Neo4j 5+ database containing the INFONET dataset

## Local Development

### 1. Clone the repository

```bash
git clone https://github.com/Sadiq-Kolakar/InfoNet.git
cd InfoNet
```

### 2. Configure the backend

```bash
cd backend
py -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -e ".[dev]"
```

Copy the environment template:

```powershell
Copy-Item .env.example .env
```

Edit `.env` with your Neo4j connection details. Never commit this file or share its credentials.

### 3. Start the backend

From the `backend/` directory:

```bash
uvicorn infonet_api.app:app --host 127.0.0.1 --port 8000 --reload
```

API documentation is available at:

`http://127.0.0.1:8000/docs`

### 4. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite.

## Testing

Backend:

```bash
cd backend
pytest
```

Frontend:

```bash
cd frontend
npm test
```

## Environment Variables

Backend configuration is documented in [`backend/.env.example`](backend/.env.example).

For deployment, configure the required environment variables in the hosting provider's environment settings rather than committing secrets.

## Deployment

The planned deployment architecture is:

- Frontend: Vercel
- Backend: Render
- Graph database: Neo4j AuraDB

## Project Scope

INFONET is an academic project focused on organizing and exploring publicly available institutional information. Dataset coverage and accuracy depend on available sources and verification.

---

**INFONET — Connecting institutional information.**