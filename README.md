# 🚀 Revexa

### AI-Powered GitHub PR Review & Repository Intelligence

**Every line deserves scrutiny.**

Revexa is an AI-powered developer tool that combines GitHub Pull Request reviews with repository question-answering. Connect your GitHub repositories, analyze code changes, and explore your codebase with AI-assisted insights — all through one workspace.

🔗 **Live Demo:** [https://new-revexa.vercel.app](https://new-revexa.vercel.app)

📄 **Privacy Policy:** [https://new-revexa.vercel.app/privacy.html](https://new-revexa.vercel.app/privacy.html) • **Terms of Service:** [https://new-revexa.vercel.app/terms.html](https://new-revexa.vercel.app/terms.html)

**Project Status:** 🟢 Live / Deployed — actively improving

Revexa is deployed and live. The frontend is hosted on Vercel and the FastAPI backend runs on Render, reached through a Vercel proxy (see [Deployment](#-deployment)). Email/password, GitHub OAuth, and Google OAuth sign-in are working in production. Development is ongoing, with continuous improvements to the codebase, AI integration, review quality, and overall user experience.

---

### 📌 Quick Navigation

[Overview](#-overview) • [Features](#-features) • [Tech Stack](#-tech-stack) • [Architecture](#-architecture) • [Deployment](#-deployment) • [Getting Started](#-getting-started) • [Usage](#-usage) • [Project Structure](#-project-structure) • [Roadmap](#-roadmap)

---

## 📖 Overview

Revexa is a developer-focused platform designed to make code reviews and repository exploration more efficient with Artificial Intelligence.

Developers frequently spend time reviewing Pull Requests, understanding unfamiliar codebases, and identifying potential bugs or code-quality issues.

Revexa brings these workflows together by integrating with GitHub and using AI-powered analysis to provide structured review insights.

The platform allows users to:

- Connect their GitHub accounts.
- Access authorized repositories.
- Review Pull Requests and code changes.
- Generate AI-assisted code review findings.
- Ask questions through a repository assistant.
- Explore review insights through a centralized dashboard.

The application uses **FastAPI** for backend services and a lightweight **HTML, CSS, and JavaScript** frontend.

> Revexa is designed to assist developers, not replace human code reviewers. AI-generated findings should always be validated before implementation.

---

## ✨ Features

- 🔐 **Multiple Authentication Options** — Sign in using email/password, GitHub OAuth, or Google OAuth.
- 🔗 **GitHub Integration** — Connect GitHub accounts and access authorized repositories.
- 📂 **Repository Explorer** — Select and work with repositories available to the connected account.
- 🔍 **AI-Powered PR Review** — Analyze Pull Requests and their code changes using AI.
- 🧠 **Intelligent Code Analysis** — Identify potential bugs, logical issues, security concerns, and code-quality improvements.
- 📊 **Structured Review Findings** — Display findings with severity, file and line information, and recommendations where available.
- 💬 **Repository Assistant** — Ask repository-related questions using AI-powered assistance.
- 🤖 **Multiple AI Integrations** — Gemini and Groq provider integrations for different application workflows.
- 🖥️ **Centralized Workspace** — Dashboard, PR reviews, repository assistant, sessions, activity, analytics, and settings.
- 📋 **Review Interactions** — Expand, copy, and mark findings as reviewed.
- 💾 **Local Review State** — Preserve reviewed-finding state in the current browser.
- 🎨 **Modern Interface** — Blue-and-charcoal visual system with responsive layouts and lightweight animations.
- ♿ **Reduced Motion Support** — Respect user preferences for reduced animation.

---

## 🛠️ Tech Stack

| Layer                     | Technology                                          |
| ------------------------- | --------------------------------------------------- |
| Frontend                  | HTML5, CSS3, JavaScript                             |
| Backend                   | Python, FastAPI                                     |
| API Server                | Uvicorn                                             |
| Authentication            | Email/Password, GitHub OAuth, Google OAuth          |
| Password Security         | PBKDF2-SHA256                                       |
| Session Management        | HTTP-only Cookies                                   |
| GitHub Integration        | GitHub API                                          |
| AI — PR Review            | Google Gemini API                                   |
| AI — Repository Assistant | Groq API                                            |
| Token Encryption          | Fernet                                              |
| Data Validation           | Backend validation and JSON-based API communication |
| Testing                   | Pytest                                              |
| Version Control           | Git and GitHub                                      |
| Frontend Hosting          | Vercel (`new-revexa.vercel.app`)                    |
| Backend Hosting           | Render (FastAPI/Uvicorn, via Vercel `/api/*` proxy) |

---

## 🏗️ Architecture

Revexa follows a frontend-backend architecture in which the frontend communicates with a FastAPI backend. The backend manages authentication, repository operations, Pull Request analysis, AI requests, and application data.

In production the browser only talks to the Vercel domain: `frontend/vercel.json` rewrites `/api/:path*` to the Render backend (`https://new-revexa.onrender.com/api/:path*`) and the frontend uses a same-origin API base. This keeps session/OAuth cookies on `new-revexa.vercel.app` and avoids direct navigation to the Render hostname.

### High-Level System Architecture

```mermaid
flowchart TD
    U[User] --> FE[HTML CSS JavaScript Frontend]

    FE <--> API[FastAPI Backend]

    API --> AUTH[Authentication and Sessions]
    API --> GH[GitHub Integration]
    API --> PR[Pull Request Review]
    API --> RA[Repository Assistant]

    AUTH <--> DB[(Application Database)]

    GH <--> GITHUB[GitHub API]

    PR --> CTX[Code Change Context]
    CTX --> GEMINI[Gemini API]
    GEMINI --> FINDINGS[Review Findings]

    RA --> GROQ[Groq API]
    GROQ --> ANSWER[Assistant Response]

    FINDINGS --> API
    ANSWER --> API

    API --> FE
```

### Architecture Components

| Component            | Responsibility                               |
| -------------------- | -------------------------------------------- |
| Frontend             | User interface, navigation, and interactions |
| FastAPI              | Backend API and application logic            |
| Authentication       | User registration, login, and OAuth          |
| GitHub Integration   | Authorized repository access                 |
| PR Review Workflow   | Pull Request code-change analysis            |
| Repository Assistant | Repository-related AI question-answering     |
| Gemini Integration   | AI-powered Pull Request review               |
| Groq Integration     | AI-powered repository assistant              |
| Database             | Application data persistence                 |

### Pull Request Review Flow

```mermaid
flowchart TD
    A[User Login] --> B[Connect GitHub]
    B --> C[Select Repository]
    C --> D[Select Pull Request]
    D --> E[Retrieve PR Information and Code Changes]
    E --> F[Prepare Review Context]
    F --> G[Send Context to Gemini]
    G --> H[Process AI Response]
    H --> I[Generate Structured Findings]
    I --> J[Display Results in Revexa]
    J --> K[Developer Validates Findings]
```

### Repository Assistant Flow

```mermaid
flowchart TD
    A[User Question] --> B[Frontend Request]
    B --> C[FastAPI Backend]
    C --> D[Prepare Request Context]
    D --> E[Groq AI Integration]
    E --> F[Generate Response]
    F --> G[Return Answer]
    G --> H[Display in Workspace]
```

---

## ⚙️ How It Works

### 1. Authentication

Users sign in through email/password, GitHub OAuth, or Google OAuth.

### 2. GitHub Connection

The user connects their GitHub account and authorizes access to permitted repositories.

### 3. Repository Selection

Revexa displays available repositories so users can select the codebase they want to work with.

### 4. Pull Request Analysis

The user selects a Pull Request. The backend retrieves relevant Pull Request information and code changes.

### 5. AI Processing

The backend prepares the relevant context and sends it to the configured AI provider for analysis.

### 6. Review Results

The AI response is processed and presented as structured findings, including available severity, file, line, and recommendation information.

### 7. Repository Assistance

Users can also interact with the repository assistant to explore repository-related questions.

---

## 🤖 AI Integration

AI is the core intelligence layer of Revexa.

The project integrates external AI models through APIs rather than training its own foundation model.

### AI Provider Integrations

| Provider      | Purpose                  |
| ------------- | ------------------------ |
| Google Gemini | Pull Request code review |
| Groq          | Repository assistant     |

### What AI Analysis Aims to Identify

- Potential bugs and logical errors.
- Security-related concerns.
- Code-quality issues.
- Performance improvement opportunities.
- Possible improvements to implementation.

### Continuous AI Improvement

Revexa is still evolving, and improving AI-generated results is an ongoing development goal.

The focus includes:

- Refining the codebase.
- Improving the context provided to AI.
- Improving prompt design and response handling.
- Exploring more capable AI models.
- Improving the relevance and usefulness of generated findings.

**The goal is simple: better context, better code, and more capable AI can contribute to better review results.**

AI output is not guaranteed to be correct. Developers should validate findings before making code changes.

---

## 🌐 Deployment

Revexa is live in production:

| Component | Platform | URL |
| --------- | -------- | --- |
| Frontend | Vercel | [https://new-revexa.vercel.app](https://new-revexa.vercel.app) |
| Backend API | Render (FastAPI/Uvicorn) | `https://new-revexa.onrender.com` — accessed through the Vercel proxy, not visited directly |
| Privacy Policy | Vercel | [https://new-revexa.vercel.app/privacy.html](https://new-revexa.vercel.app/privacy.html) |
| Terms of Service | Vercel | [https://new-revexa.vercel.app/terms.html](https://new-revexa.vercel.app/terms.html) |

### How production traffic flows

```text
Browser ──> https://new-revexa.vercel.app          (Vercel: static frontend)
              └─ /api/* ──rewrite──> https://new-revexa.onrender.com/api/*   (Render: FastAPI backend)
```

- **Same-origin API:** `frontend/vercel.json` rewrites `/api/:path*` to the Render backend and `frontend/api-config.js` uses an empty (same-origin) production base URL, so the browser never navigates to the Render hostname.
- **OAuth callbacks** are registered on the Vercel domain and proxied to the backend:
  - GitHub: `https://new-revexa.vercel.app/api/auth/github/callback`
  - Google: `https://new-revexa.vercel.app/api/auth/google/callback`
- **Sign-in status:** Email/password, GitHub OAuth, and Google OAuth are working live. The Google OAuth app is published (In production, External) with the privacy policy and terms linked above.
- **Cold starts:** The backend runs on Render's free tier, which spins down after inactivity — the first request after idle can take ~50 seconds while it wakes.
- **Full runbook:** See [DEPLOYMENT.md](DEPLOYMENT.md) for environment variables, OAuth console setup, the Render Blueprint (`render.yaml`), and the production verification checklist. Secret values are entered only in the Render dashboard, never committed to git.

---

## 🚀 Getting Started

### Prerequisites

Make sure you have:

- Python 3.10+ (Python 3.11 recommended).
- Git.
- A GitHub account.
- A GitHub OAuth App.
- GitHub personal access token with appropriate repository access.
- Gemini API key.
- Groq API key.
- Google OAuth credentials (optional, if using Google sign-in).

### 1. Clone the Repository

```bash
git clone https://github.com/Gurkirat19/new_revexa.git
cd new_revexa
```

### 2. Create a Virtual Environment

```bash
py -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

For Linux/macOS:

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file:

```powershell
Copy-Item backend/.env.example backend/.env
```

For Linux/macOS:

```bash
cp backend/.env.example backend/.env
```

Add your credentials to `backend/.env`.

```env
# GitHub
GITHUB_TOKEN=

# AI Providers
GEMINI_API_KEY=
GROQ_API_KEY=

# GitHub OAuth
GITHUB_OAUTH_CLIENT_ID=
GITHUB_OAUTH_CLIENT_SECRET=
GITHUB_CALLBACK_URL=http://127.0.0.1:8000/api/auth/github/callback

# Google OAuth
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_CALLBACK_URL=http://127.0.0.1:8000/api/auth/google/callback

# Application
FRONTEND_URL=http://127.0.0.1:5500

# Security
TOKEN_ENCRYPTION_KEY=
COOKIE_SECURE=false
```

Do not commit or share your `.env` file.

### 5. Configure GitHub OAuth

Create a GitHub OAuth App:

[https://github.com/settings/developers](https://github.com/settings/developers)

Configure the following:

| Setting                    | Local Development Value                          |
| -------------------------- | ------------------------------------------------ |
| Homepage URL               | `http://127.0.0.1:5500`                          |
| Authorization Callback URL | `http://127.0.0.1:8000/api/auth/github/callback` |

Add the generated client ID and secret to `backend/.env`.

### 6. Configure Google OAuth (Optional)

Create a web OAuth client in Google Cloud Console.

**Authorized JavaScript Origin**

```text
http://127.0.0.1:5500
```

**Authorized Redirect URI**

```text
http://127.0.0.1:8000/api/auth/google/callback
```

Add the client ID and secret to `backend/.env`.

### 7. Generate Token Encryption Key

Generate a Fernet encryption key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Add the generated key:

```env
TOKEN_ENCRYPTION_KEY=your_generated_key
```

Keep this key private and stable. Changing it can prevent previously encrypted GitHub tokens from being decrypted.

---

## ▶️ Running the Application

Revexa requires two terminals: one for the backend and one for the frontend.

### Start Backend

Open the first terminal:

```powershell
cd backend
python -m uvicorn app.main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

API Documentation:

```text
http://127.0.0.1:8000/docs
```

### Start Frontend

Open a second terminal from the project root:

```powershell
cd frontend
python -m http.server 5500
```

Open the application:

```text
http://127.0.0.1:5500
```

> Use the local HTTP server instead of opening `index.html` directly. This is important for API requests, browser cookies, and OAuth redirects.

---

## 💡 Usage

Once the application is running:

1. Open the Revexa application.
2. Register or sign in.
3. Connect your GitHub account.
4. Select an authorized repository.
5. Choose a Pull Request to review.
6. Start the AI-powered review workflow.
7. Explore the generated findings and recommendations.
8. Use the repository assistant for repository-related questions.

The exact actions available depend on the connected account, repository permissions, and configured AI providers.

---

## 📁 Project Structure

```text
Revexa/
│
├── backend/
│   ├── app/
│   │   └── main.py
│   │
│   ├── tests/
│   │
│   ├── manual_*.py
│   ├── requirements.txt
│   ├── .env.example
│   └── .env
│
├── frontend/
│   ├── index.html
│   ├── auth.html
│   ├── app.js
│   ├── auth.js
│   └── [CSS, JavaScript and other frontend assets]
│
├── .gitignore
├── AI_PROVIDER_SETUP.md
├── AUDIT_REPORT.md
├── DEPLOYMENT_CHECKLIST.md
├── README.md
├── RELEASE_QA_REPORT.md
├── SECURITY_AUDIT.md
└── SECURITY_AND_QA_REPORT.md
```

### Backend

| File / Directory           | Description                         |
| -------------------------- | ----------------------------------- |
| `backend/app/`             | Main backend application package    |
| `backend/app/main.py`      | FastAPI application entry point     |
| `backend/tests/`           | Automated backend tests             |
| `backend/manual_*.py`      | Manual integration testing scripts  |
| `backend/requirements.txt` | Backend dependencies                |
| `backend/.env.example`     | Environment configuration template  |
| `backend/.env`             | Local credentials and configuration |

### Frontend

| File                  | Description                            |
| --------------------- | -------------------------------------- |
| `frontend/index.html` | Public landing page                    |
| `frontend/auth.html`  | Authentication page                    |
| `frontend/app.js`     | Main application interactions          |
| `frontend/auth.js`    | Authentication-related frontend logic  |
| Other assets          | Stylesheets, scripts, and UI resources |

*The structure above highlights the main repository paths. Additional frontend and backend files may exist; consult the repository for the complete file tree.*

---

## 🧪 Testing

Revexa includes automated backend tests and manual integration probes.

### Run Backend Tests

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend/tests -q
```

### Python Compilation Check

```bash
python -m compileall backend/app backend/tests
```

### Frontend JavaScript Checks

```bash
node --check frontend/app.js
node --check frontend/auth.js
```

### Manual Integration Testing

Scripts with the `manual_` prefix are used for external service integration checks.

They may require valid GitHub, Gemini, or Groq credentials and network access.

---

## 🔐 Security

Revexa handles user authentication, external account authorization, and repository access.

Security-related implementation includes:

- PBKDF2-SHA256 password hashing with salts.
- HTTP-only session cookies.
- OAuth state validation.
- Fernet encryption for GitHub token storage.
- Environment-based API credentials.
- OAuth account conflict handling.

### Important Security Practices

- Never commit `.env` files.
- Never expose API keys in frontend code.
- Keep OAuth client secrets private.
- Keep the token encryption key stable and secure.
- Use HTTPS in production.
- Configure strict CORS origins.
- Apply least-privilege GitHub permissions.
- Test authorization and CSRF protections before public deployment.

---

## ⚠️ Current Limitations

Revexa's core functionality is developed, but some areas are still being improved.

| Area                            | Current Status                       |
| ------------------------------- | ------------------------------------ |
| GitHub Integration              | Implemented                          |
| Email/Password Authentication   | Implemented                          |
| GitHub OAuth                    | Implemented                          |
| Google OAuth                    | Supported with configuration         |
| AI PR Review                    | Implemented                          |
| Repository Assistant            | Implemented                          |
| Review Finding Interactions     | Implemented                          |
| Cross-browser Review State Sync | Not implemented                      |
| Automatic Code Patch Generation | Not provided by the copy interaction |
| Email Verification              | Not implemented                      |
| Password Reset Email Delivery   | Not implemented                      |

The reviewed state is currently stored in browser local storage and is not synchronized with the backend or across browsers.

The copy action copies finding text; it does not generate or apply a code patch.

---

## 🗺️ Roadmap

Revexa is an ongoing development project. Potential improvements include:

- [x] Improve AI review accuracy and relevance.
- [ ] Explore more capable AI models and providers.
- [ ] Improve repository context handling.
- [ ] Add synchronized review history.
- [ ] Explore GitHub webhook-based automatic PR reviews.
- [ ] Improve repository-level code understanding.
- [ ] Add richer review analytics.
- [ ] Expand automated testing.
- [ ] Improve production security and scalability.
- [ ] Explore developer feedback for AI-generated findings.

*Roadmap items are planned areas of exploration, not claims of completed functionality.*

---

## 🤝 Contributing

Contributions, suggestions, and ideas are welcome.

To contribute:

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Test your implementation.
5. Commit your changes.
6. Open a Pull Request.

```bash
git checkout -b feature/your-feature-name

git add .

git commit -m "Add your feature description"

git push origin feature/your-feature-name
```

---

## 📄 License

No license information is currently specified here. Refer to the repository's `LICENSE` file if one is added.

---

## 👤 Author

**Gurkirat Singh Takhi**

- GitHub: [@Gurkirat19](https://github.com/Gurkirat19)
- Project: [new_revexa](https://github.com/Gurkirat19/new_revexa)
- Live Demo: [https://new-revexa.vercel.app](https://new-revexa.vercel.app)
- Privacy Policy: [https://new-revexa.vercel.app/privacy.html](https://new-revexa.vercel.app/privacy.html)
- Terms of Service: [https://new-revexa.vercel.app/terms.html](https://new-revexa.vercel.app/terms.html)

---

\<p align="center">
&#x20; \<strong>Revexa — Every line deserves scrutiny.\</strong>
&#x20; \<br/>
&#x20; Building better code review experiences with AI.
\</p>
