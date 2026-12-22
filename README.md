# Agentic AI Cloud Agent

A small rule-based assistant built with FastAPI and PostgreSQL. The browser chat interface can use three tools:

1. **Calculator** — addition, subtraction, multiplication and division.
2. **Save Note** — stores a note in PostgreSQL.
3. **Retrieve Notes** — displays notes saved in PostgreSQL.

Successful tool operations are recorded in the `agent_history` table.

> **Project scope:** This is a simple rule-based agent. It uses basic instruction matching and is not connected to an LLM API or local language model.

## Project files

- `main.py` — FastAPI routes, calculator and PostgreSQL operations.
- `index.html` — browser chat interface.
- `requirements.txt` — Python dependencies.
- `.env.example` — environment-variable template without real credentials.
- `sql/schema.sql` — database table definitions.
- `deploy/` — example Nginx and systemd configuration files.

## Requirements

- Python 3.10 or later
- PostgreSQL
- A PostgreSQL database and application login role

## Setup

### 1. Create the database

Create a PostgreSQL database named `agentic_ai` and an application login role named `agentic_app`. Give that role the required database and schema permissions. Use a strong password and do not use the PostgreSQL superuser for the application.

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python packages

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure the environment file

```bash
cp .env.example .env
nano .env
chmod 600 .env
```

Enter your own database password in `.env`. Never commit this file to GitHub.

### 5. Run the application

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

The application creates the `notes` and `agent_history` tables at startup if they do not already exist.

## Routes

| Route | Purpose |
|---|---|
| `/` | Chat interface |
| `/health` | Application and database health |
| `/docs` | Interactive FastAPI documentation |
| `POST /tools/calculate` | Calculator tool |
| `POST /notes` | Save a note |
| `GET /notes` | Retrieve saved notes |
| `GET /history` | View recent tool execution history |

## Example API requests

### Calculator

```bash
curl -X POST http://127.0.0.1:8000/tools/calculate \
  -H "Content-Type: application/json" \
  -d '{"operation":"add","a":25,"b":15}'
```

### Save a note

```bash
curl -X POST http://127.0.0.1:8000/notes \
  -H "Content-Type: application/json" \
  -d '{"content":"My project note"}'
```

### Retrieve notes and tool history

```bash
curl http://127.0.0.1:8000/notes
curl http://127.0.0.1:8000/history
```

## AWS deployment notes

For the EC2 deployment, run Uvicorn on `127.0.0.1:8000` and use Nginx as the public reverse proxy. Keep PostgreSQL bound to localhost. Do not add public inbound rules for ports `8000` or `5432`. Restrict SSH port `22` to the administrator's IP address in the AWS security group.

The `/history` endpoint in this simple student implementation does not include user authentication. Do not expose sensitive data through this endpoint on a public production service.

## GitHub safety checklist

- Commit `.env.example`, not `.env`.
- Never upload AWS `.pem` private keys.
- Never upload database dumps or backups containing real data.
- Never place passwords, API keys or access tokens in source code.
- Check `git status` before pushing the project.
