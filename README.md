# Agent Tool Runner

> **In one sentence:** This is a website where a person types a request, a Python backend chooses a small tool to run, and the website shows and saves the result.

New to the project? Read this README from top to bottom. It starts with the big picture, follows one request through the code, and then explains what each project file is for.

**Interactive architecture overview:** [Open this project in GitDiagram](https://gitdiagram.com/muasyasila/agent-tool-runner2). The diagram below is a project-specific guide checked against the source code.

## 1. The big picture

The project has two main programs:

1. **Frontend:** the website in the browser. It is built with React and JavaScript.
2. **Backend:** the API server. It is built with Python and FastAPI.

The website sends messages to the backend over HTTP. The backend decides which tool should handle a message, runs that tool, stores the result, and sends the answer back.

```mermaid
flowchart TD
    U[Person using browser] -->|types a prompt| APP[frontend/src/App.jsx]
    ENTRY[frontend/src/main.jsx] -->|starts and displays| APP
    APP -->|POST /api/run| API[backend/main.py]
    APP -->|GET /api/history| API
    APP -->|GET /api/runs/id| API
    API -->|run_agent prompt| AGENT[backend/agent.py]
    AGENT -->|if AI enabled| GROQCLIENT[backend/groq_agent.py]
    GROQCLIENT -.->|tool choice request| GROQ[Groq service]
    AGENT -->|otherwise use rules; then execute| DISPATCH[execute_tool in backend/tools.py]
    DISPATCH --> CALC[Safe calculator]
    DISPATCH --> TIME[Current time]
    DISPATCH --> ECHO[Echo text]
    API -->|save, list, or find a run| DBHELP[backend/database.py]
    DBHELP <--> DB[(SQLite or PostgreSQL)]
    API -->|JSON response| APP
```

### A baby-simple analogy

Think of the app like a little kitchen:

- The **website** is the order counter. You tell it what you want.
- The **API** is the person who takes your order into the kitchen.
- The **agent** is the cook who decides which station can do the job.
- The **tools** are the stations: calculator, clock, and repeat-my-words.
- The **database** is the notebook where the kitchen writes down each order and answer.
- **Groq AI** is an optional helper the cook can ask for advice. The kitchen can still work without it.

## 2. Follow one request through the files

Let us follow the prompt:

```text
What is 15 percent of 200?
```

### Step 1: The browser starts the React app

`frontend/index.html` contains an empty element named `root`. Vite loads `frontend/src/main.jsx`, and `main.jsx` mounts the React app into that element.

`frontend/src/main.jsx` imports `App` from `frontend/src/App.jsx` and imports the styles from `frontend/src/index.css`. Think of `main.jsx` as the front door that starts the website.

### Step 2: The user submits the prompt

`frontend/src/App.jsx` owns the screen and its temporary state: the text in the prompt box, whether a request is loading, the current result, history, and any error message.

When the user presses **Run Agent**, the `runAgent` function sends this JSON to the backend:

```json
{"prompt":"What is 15 percent of 200?"}
```

It sends the request to `POST /api/run`. The backend address comes from `VITE_API_URL`. If that setting is missing, the frontend uses `http://localhost:8000`.

### Step 3: FastAPI receives and checks the request

`backend/main.py` defines the FastAPI application and its URLs, which are also called **routes** or **endpoints**.

The `/api/run` route expects a `RunRequest`. Its `prompt: str` field tells Pydantic, the validation library used by FastAPI, that the request needs a text prompt. The route then calls `run_agent` from `backend/agent.py`.

### Step 4: The agent chooses a tool

`backend/agent.py` is the coordinator. It looks at `USE_AI`:

- If `USE_AI=true`, it tries `run_ai_agent` from `backend/groq_agent.py`.
- If AI is off or does not return a usable choice, it calls `parse_user_intent`, the built-in pattern-matching function in `agent.py`.

For this example, the built-in parser recognizes “15 percent of 200” and chooses the calculator. It turns the words into calculator arguments similar to `15% of 200`.

The rule-based parser is a small set of patterns, not a general language model. It can only recognize the kinds of wording its rules cover.

### Step 5: The chosen tool does its job

The agent passes the tool name and its arguments to `execute_tool` in `backend/tools.py`. This function is a **dispatcher**: it looks at the tool name and sends the work to the matching function.

For a calculation, `safe_calculate` converts supported symbols and percentage wording into a math expression, parses it into a Python syntax tree, and evaluates only the numeric values and math operators the code allows. It does not use unrestricted Python `eval`.

In this example, the calculator returns `30`.

### Step 6: The agent makes an execution trace

Before returning, `run_agent` builds a trace describing the important steps:

1. How the tool was chosen (AI or rule-based), which tool was selected, and its arguments.
2. Which tool ran, the result, and whether it succeeded.

The trace is useful for understanding how the app reached its answer. It is not a recording of every line of Python execution.

### Step 7: The API saves the run

Back in `backend/main.py`, the `/api/run` route passes the prompt, answer, selected tool, success flag, and trace to `save_run` in `backend/database.py`.

`database.py` uses SQLAlchemy to store these values in a table named `runs`. By default, the table is in a local SQLite database. The API then sends the result, run ID, and timestamp back as JSON.

### Step 8: The website displays the answer and refreshes history

`App.jsx` reads the response JSON, displays the answer, tool name, and trace, and calls its history-loading function again. That function requests `GET /api/history` so the newest run appears in the list.

Clicking a history item sends `GET /api/runs/{id}`. The backend looks up that run and returns its full saved details, including the trace.

## 3. What each project file does

### Frontend: the website

| File | What is inside | How it connects |
|---|---|---|
| `frontend/index.html` | The basic HTML page, including the `root` element and page title. | The browser loads this page first; it points Vite to `src/main.jsx`. |
| `frontend/src/main.jsx` | Starts React, loads `App`, and loads the CSS. | Connects the HTML page to the main screen. |
| `frontend/src/App.jsx` | The screen, prompt form, API calls, history list, result display, execution trace, and About dialog. It calls `/api/run`, `/api/history`, and `/api/runs/{id}`. | This is where most website behavior lives. It talks to the backend using `fetch`. |
| `frontend/src/index.css` | Colors, spacing, layout, buttons, result cards, history, and small-screen styling. | `main.jsx` imports it so the browser applies these styles. |
| `frontend/vite.config.js` | Tells Vite to use its React plugin. | Vite uses it during local development and when building the website. |
| `frontend/package.json` | Lists JavaScript packages and commands such as `npm run dev` and `npm run build`. | npm reads it to install packages and run the frontend. |
| `frontend/package-lock.json` | Records the exact package versions npm installed. | Helps keep installs consistent across computers and deployments. |
| `frontend/.env.example` | Example `VITE_API_URL` setting for a local backend. | Copy it to `frontend/.env` if you need to change the backend address. |

### Backend: the API, agent, tools, and database

| File | What is inside | How it connects |
|---|---|---|
| `backend/main.py` | Creates the FastAPI app, enables CORS, defines the request model and API endpoints, initializes the database at startup, and connects routes to the agent and database helpers. | The frontend's HTTP requests enter here. |
| `backend/agent.py` | The built-in prompt parser and `run_agent`, which selects the AI or rule-based path, executes a tool, and creates the trace. | Calls `groq_agent.py` when requested and calls `execute_tool` in `tools.py`. |
| `backend/groq_agent.py` | Sends the prompt to Groq and asks for a JSON tool choice. It checks that the returned tool is one of the supported tools. | Used only when AI is enabled. If it cannot return a usable choice, the agent falls back to its rules. |
| `backend/tools.py` | The tool dispatcher, safe math calculator, current-time function, and echo function. | The agent calls `execute_tool`; the dispatcher chooses the correct tool function. |
| `backend/database.py` | Reads the database URL, creates the SQLAlchemy engine and `Run` table model, opens and closes sessions, and saves or retrieves runs. | The API uses these helpers to persist history and load run details. |
| `backend/requirements.txt` | Pinned Python packages: FastAPI, Uvicorn, SQLAlchemy, dotenv, HTTPX, and PostgreSQL's `psycopg` driver. | pip installs these packages so the backend imports and runs correctly. |
| `backend/runtime.txt` | Declares the Python 3.11 runtime for platforms that use this file. | Helps a hosting platform choose a Python version. |
| `backend/Dockerfile` | Instructions to build a container: choose Python, install requirements, copy backend code, and start Uvicorn. | Used by Docker and the example Render configuration to run the API. |

### Root-level setup and deployment files

| File | What is inside | How it connects |
|---|---|---|
| `.env.example` | Example backend settings for AI, the Groq key, and the database URL. | Copy to `.env` for local use and fill in values. Never commit real secrets. |
| `.gitignore` | Files Git should ignore, such as virtual environments, local `.env` files, SQLite databases, and generated frontend files. | Keeps local-only or generated files out of normal Git changes. |
| `docker-compose.yml` | A Docker Compose service that builds and runs the backend on port 8000, with AI disabled and a SQLite URL. | `docker compose up --build` starts the API. It does not start the frontend. |
| `render.yaml` | An example Render web service definition for the backend Docker container and its environment variables. | Helps configure a hosted backend; it is not the Vercel frontend setup. |
| `README.md` | This guide. | Explains how the pieces fit together and how to run the project. |

### Files and folders created by tools

These are not application source code. They are created locally when you install, run, or build the project:

| Generated item | Meaning |
|---|---|
| `backend/.venv/` | Python's private environment and installed backend packages. Create it by following the local setup instructions. |
| `backend/agent_runs.db` | Local SQLite database file. The database code creates the `runs` table in the configured database. |
| `frontend/node_modules/` | Installed JavaScript packages. Created by `npm install`. |
| `frontend/dist/` | Built website files. Created by `npm run build`; Vercel serves this output. |

You normally do not edit these generated folders or database files by hand.

## 4. How the frontend and backend speak

The frontend and backend are separate programs. They exchange JSON through HTTP requests.

### Submit a prompt

```http
POST /api/run
Content-Type: application/json
```

```json
{"prompt":"What is 15 percent of 200?"}
```

The response contains fields like:

```json
{
  "success": true,
  "final_response": "30",
  "tool_used": "calculator",
  "user_prompt": "What is 15 percent of 200?",
  "ai_mode": false,
  "trace": [],
  "id": 1,
  "timestamp": "..."
}
```

The actual `trace` contains the two step objects described above. It is shown as an empty list here to keep the example small.

### Other API routes

| Method and path | What it does | Used by the website? |
|---|---|---|
| `GET /` | Says the API is running and points to `/docs`. | No; useful as a simple check. |
| `GET /health` | Returns a health status. | Not by the current UI; useful for checking the backend. |
| `GET /api/tools` | Lists calculator, time, and echo. | Not currently called by `App.jsx`. |
| `POST /api/run` | Runs a prompt, saves its result, and returns it. | Yes; called when the form is submitted. |
| `GET /api/history?limit=20` | Returns recent runs (20 by default). | Yes; fills the history list. |
| `GET /api/runs/{id}` | Returns a saved run and its trace, or a 404 if it does not exist. | Yes; called when a history item is clicked. |

You can open `http://127.0.0.1:8000/docs` while the backend is running to try these API routes using FastAPI's interactive documentation.

## 5. Run the full project locally

### What you need

- Python 3.11
- Node.js 18 or newer
- npm, which is installed with Node.js

The backend and website are separate programs, so keep **two terminals** open.

### Terminal 1: start the backend

Open PowerShell in the project folder, then run:

```powershell
cd .\backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///./agent_runs.db"
$env:USE_AI = "false"
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

In simple terms: create a Python room for this project, install its packages, choose a local database, and start the API. Leave this terminal running.

If PowerShell says scripts are disabled during activation, run this in the same terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Check that the backend is alive at http://127.0.0.1:8000/health. Its interactive API documentation is at http://127.0.0.1:8000/docs.

### Terminal 2: start the website

Open a second PowerShell window in the project folder:

```powershell
cd .\frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open http://127.0.0.1:5173 in your browser. Try:

- `What is 15 percent of 200?`
- `Add 5 and 7 then multiply by 2`
- `What time is it?`
- `Say hello`

To stop a program, go to its terminal and press `Ctrl+C`.

## 6. Optional: turn on Groq AI

The app does not need AI to run. The built-in rule-based parser works without a key.

To use Groq, put the following in the backend terminal **before starting Uvicorn**:

```powershell
$env:USE_AI = "true"
$env:GROQ_API_KEY = "your-real-key"
```

Keep the key private. Do not paste it into source files or commit it to GitHub. `groq_agent.py` sends the prompt to Groq and expects a JSON choice of calculator, time, or echo. If there is no key, the request fails, or the choice is invalid, `agent.py` uses the rule-based parser instead.

## 7. Where the run history is stored

`database.py` reads `DATABASE_URL` when the backend starts.

- **Local default:** SQLite, which stores data in a file and does not need a separate database server.
- **Hosted app:** PostgreSQL is a better choice when the host provides a persistent database.

Example PostgreSQL URL:

```text
postgresql+psycopg://USERNAME:PASSWORD@HOST:5432/DATABASE
```

The database contains a `runs` table. Each row represents one submitted prompt and includes the response, chosen tool, success status, trace, and creation time.

## 8. Deploying the two parts

The website and API are separate deploys. The browser visits the website, and the website needs the public URL of the backend API.

1. **Deploy the backend** using the `backend/Dockerfile`, for example as a Render web service. Configure a persistent PostgreSQL database if run history must survive restarts.
2. **Deploy the frontend** to Vercel. Set its **Root Directory** to `frontend`, framework to **Vite**, build command to `npm run build`, and output directory to `dist`.
3. Add `VITE_API_URL` to Vercel's environment variables. Its value should be the backend's public base URL, such as `https://your-backend.example.com` (do not add `/api/run`).
4. Redeploy after changing frontend environment variables. Vite inserts `VITE_API_URL` into the website when it builds.
5. Open the Vercel site and submit a prompt. If Vercel itself displays `404 NOT_FOUND`, first check the Vercel root directory is `frontend`.

The included `docker-compose.yml` starts only the API backend. It does not run or deploy the React website.

## 9. A few useful words

| Word | Meaning in this project |
|---|---|
| **Frontend** | The part people see and click: the browser website. |
| **Backend** | The server-side Python program that receives and handles requests. |
| **API** | A set of URLs the frontend can call to ask the backend to do something. |
| **Endpoint / route** | One API URL, such as `POST /api/run`. |
| **JSON** | A simple text format used to send named values between programs. |
| **Agent** | The coordinator that decides which tool to use. It does not itself do every task. |
| **Tool** | A specific capability, such as calculator, time, or echo. |
| **Dispatcher** | The code that looks at a tool name and calls the matching function. |
| **Trace** | A short record of the tool selection and execution result. |
| **Database** | Organized storage for saved runs and their results. |
| **Environment variable** | A setting provided outside the code, such as a database URL or secret key. |
| **CORS** | A browser rule that controls whether a website from one address may call an API at another address. |

## 10. Explain it in an interview

### Short answer

> “I built a small full-stack tool-using agent. The React frontend sends a user's prompt to a FastAPI backend. The backend uses either simple rules or an optional Groq model to choose one of three tools: calculator, time, or echo. It runs the tool, records the answer and a trace in a SQL database, and sends the result back to the frontend. I use SQLite locally and can configure PostgreSQL for a hosted deployment.”

### If they ask you to explain the flow

> “The user submits a prompt in `App.jsx`. That component makes a JSON request to the `/api/run` endpoint in `main.py`. The endpoint passes the prompt to `run_agent` in `agent.py`. The agent gets a tool choice from Groq if enabled, or from the local parser otherwise. It calls the dispatcher in `tools.py`, which runs the chosen function. The API saves the run with helpers from `database.py` and returns JSON. The React app displays the answer and refreshes the history.”

### If they ask why there are two servers locally

> “Vite serves the React website, and Uvicorn serves the Python API. They have separate jobs and separate ports. The frontend calls the backend using the `VITE_API_URL` setting.”

### If they ask what you would improve next

You can mention real next steps, such as adding tests, improving the rule-based parser, validating and limiting user input, restricting production CORS to the real frontend URL, adding database migrations, or improving how the app reports Groq/network failures.

## 11. Troubleshooting

| Problem | First thing to check |
|---|---|
| Website cannot connect to the API | Is the backend running? Does `VITE_API_URL` point to its base URL? |
| Vercel shows `404 NOT_FOUND` | Is the Vercel project's Root Directory set to `frontend`? |
| Groq is not being used | Are `USE_AI=true` and `GROQ_API_KEY` set in the backend environment? The built-in parser can still work without Groq. |
| Run history disappears after a hosted restart | Is the app using persistent PostgreSQL instead of a temporary SQLite file? |
| A local port is already in use | Stop the other program on that port or choose another port in the start command. |
