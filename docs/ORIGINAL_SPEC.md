# Project Management Portal — Master System Specification

## 1. Project Overview
The PM Portal is an AI-assisted project management application designed to automate task tracking and progress reporting. It uses a dual-backend architecture (Flask + FastAPI) to manage users and tasks while leveraging LLMs (Groq Llama 3.1) to extract progress from meeting transcripts.

---

## 2. Core Functionalities & Workflows

### A. Authentication & User Management
*   **What it does:** Secure access control for project members.
*   **Flows:** Registration, Login, First-time password change, Logout.
*   **Implementation:** Secure JWT-based session management.

### B. Task Management (Board & List Views)
*   **What it does:** CRUD operations for project tasks with status and priority tracking.
*   **Fields:** Task Name, Assignees (List), Assigner, Created/Due Dates, Status, Priority, Work Completed (%).
*   **Visualization:** Historical `work_completed_history` array tracks progress over time for line graph plotting.

### C. AI Standup Assistant (The Core Intelligence)
*   **What it does:** Parses meeting notes/transcripts to automatically update task progress.
*   **Workflow:**
    1.  User uploads transcript text.
    2.  Agent Service receives text + "Dynamic Metadata" (current tasks and assignees).
    3.  **LLM Processing:** AI maps speakers to assignees and conversational task mentions to official task names.
    4.  **Fuzzy Matching:** Handles name variations (e.g., "John" -> "John Doe").
    5.  **Review Loop:** UI displays "Findings" for manual approval.
    6.  **Sync:** Approved findings update the database and the task's progress history.

### D. Progress Visualization & Analytics
*   **What it does:** Visual comparison of Planned vs. Actual progress.
*   **Logic:** 
    *   *Planned:* Linear path from creation to due date.
    *   *Actual:* Real data points extracted from AI or manual updates.

---

## 3. Technical Architecture & Data Schema

### Data Layer (Database Agnostic)
The system requires two primary collections. Whether using MongoDB, SQL, or Firestore, the schema logic is:

**1. Users Collection:**
- `email`, `name`, `role`, `password_hash`.

**2. Tasks Collection:**
- `task_name`, `assignees` (List), `status`, `priority`, `work_completed` (0-100).
- `work_completed_history`: `[{ "date": "DD/MM/YYYY", "percentage": float }]`.
- `comment_history`: `[{ "comment": string, "created_at": timestamp }]`.
- `dates`: `{ "created": ISOString, "due": ISOString }`.

### Backend Components
- **Flask (General API):** Handles Auth, User profiles, Task CRUD, and Reports.
- **FastAPI (AI Agent):** Specialized for high-performance AI processing and transcript parsing.

---

## 4. Project File Structure

To replicate the system, follow this organization for the frontend and backend:

### Backend (Python)
```text
backend/
├── main.py                 # Multi-backend entry point (Routing to Flask/FastAPI)
├── requirements.txt        # Shared dependencies (Flask, FastAPI, Groq, etc.)
├── fast_api/               # AI Agent Services
│   ├── routes/
│   │   └── agent_routes.py # AI endpoints (process-notes, accept-findings)
│   └── services/
│       ├── agent.py        # Groq LLM integration & System Prompts
│       └── entity_resolver.py # Fuzzy matching logic (rapidfuzz)
└── flask_api/              # General Business Logic
    ├── app.py              # Flask app initialization
    ├── routes/
    │   ├── auth_routes.py  # Login/Register endpoints
    │   ├── tasks_routes.py # CRUD for tasks
    │   └── reports_routes.py # Executive report generation
    └── services/
        ├── user_service.py # User data & security logic
        └── task_service.py # Task history & progress logic
```

### Frontend (React + Vite)
```text
frontend/
├── src/
│   ├── App.jsx             # Main router & layout
│   ├── components/         # Shared UI (Sidebar, Navbar, Modals, TaskCards)
│   ├── pages/              # Main Views
│   │   ├── Board.jsx       # Kanban Board view
│   │   ├── List.jsx        # Table view
│   │   ├── Progress.jsx    # AI Dashboard & Recharts Line Graphs
│   │   └── Summary.jsx     # Executive reporting view
│   └── services/           # API Clients
│       ├── api.js          # Centralized fetch wrapper (JWT handling)
│       └── userapi.js      # Auth-specific calls
└── vite.config.js          # Build configuration
```

---

## 5. Rebuild Plan of Action

### Phase 1: Environment & API Foundation
1.  Initialize a React frontend and a Python-based API.
2.  Setup the database (e.g., MongoDB) with the schemas above.
3.  Configure Groq AI API keys and environment variables.

### Phase 2: Core Logic Implementation
1.  **Auth:** Implement JWT-based registration and login.
2.  **Task CRUD:** Build the endpoints to manage the Tasks collection.
3.  **AI Intelligence:** 
    - Implement the `process-notes` flow: (Transcript + Metadata) -> LLM -> JSON Findings.
    - Implement the `accept-findings` flow: JSON Findings -> Database Update + History Append.

### Phase 3: Frontend & Visualization
1.  **Views:** Build Kanban Board and List views.
2.  **AI Dashboard:** Create the transcript upload and findings review interface.
3.  **Analytics:** Use `Recharts` to plot the progress history data.

---

## 6. Appendix: "The Brain" - Exact Logic & Prompts

### A. The Groq AI System Prompt (Literal)
```text
You are an AI Agent for an Agile Project Management Tool.
TASK: Parse standup notes and extract task progress updates.
ALLOWED CONTEXT: {task_list} (Format: [{"task": "Name", "assignees": ["User1", "User2"]}])

MAPPING RULES:
1. Normalize conversational task names to official names in {task_list}.
2. CRITICAL: Verify the speaker is in the 'assignees' list for that task.
3. Extract: Progress (0-100), Qualitative Comment, and Suggested Status.
4. STATUS RULES: Must be ['In Progress', 'Blocked', 'On Hold', 'Completed'].
   - If a blocker/issue is mentioned, status MUST be 'Blocked'.
```

### B. Entity Resolution Algorithm
1.  **Clean Input:** Lowercase + remove punctuation + remove fillers.
2.  **Exact Match:** Check if input exists in official names.
3.  **Fuzzy Match:** Use `rapidfuzz` (threshold > 80) to resolve name variations.

### C. The "Sync" Algorithm
1.  Set `work_completed` to extracted percentage.
2.  Update History:
    - If today's entry exists, overwrite it.
    - Else, append new `{date, percentage}` entry.
3.  Log AI comment to `comment_history`.

### D. Planned Progress Formula
`Percentage = ( (Today - CreatedDate) / (DueDate - CreatedDate) ) * 100`

---

## 7. Recommendations & Future Enhancements

### A. Notification System (Beyond Current Limitations)
Since the current prototype lacks a notification layer, I recommend integrating a dedicated communication service:
- **Email Notifications:** Use **SendGrid** or **Amazon SES** for automated alerts when:
    - A task is assigned to a user.
    - A task status is changed to "Blocked".
    - AI extraction identifies a new blocker in a transcript.
- **Push Notifications:** Use **Firebase Cloud Messaging (FCM)** (even if using MongoDB for data) or **OneSignal** for real-time browser alerts.
- **Slack/Teams Integration:** Implement a webhook to push the "AI Executive Summary" directly to team channels after a transcript is processed.

### B. Real-Time Collaboration
- **WebSockets (Socket.io):** Currently, the Board and List views require a manual refresh or navigation to update. Implementing WebSockets would allow the Kanban board to update instantly for all users when a task is moved or a "Sync" is completed.

### C. Advanced AI Features
- **Direct Audio Processing:** Instead of uploading `.txt` files, integrate **OpenAI Whisper** or **Deepgram** to allow users to upload MP3/MP4 files directly.
- **Automated Retrospectives:** Use the `work_completed_history` to have the AI generate a "Sprint Retrospective" report at the end of every week, identifying which members were consistently blocked and why.

### D. Security & Performance
- **Rate Limiting:** Implement `Flask-Limiter` to protect the AI processing endpoints from abuse.
- **File Storage:** Use **AWS S3** or **Cloudinary** for storing uploaded transcripts and generated PDF reports, rather than keeping them in temporary memory or local storage.
