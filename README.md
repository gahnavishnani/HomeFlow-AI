# HomeFlow AI 🏡
**An AI-powered home assistant for recipes, meal planning, and smart shopping list management.**

HomeFlow AI is an intelligent home assistant that simplifies everyday household tasks using conversational AI. It helps users discover recipes, plan weekly meals, and manage grocery lists through a unified interface powered by AI and Model Context Protocol (MCP) tools.

## ✨ Features

- **AI Chat Assistant:** Interact with the assistant using natural language.
- **AI Recipe Generation:** Generate recipes with ingredients, preparation times, cooking times, and step-by-step instructions.
- **Smart Shopping List:** Add groceries, mark items as purchased, remove individual items, and manage the list from a dedicated page.
- **Recipe-to-Shopping-List Integration:** Add recipe ingredients to your shopping list through conversational follow-up requests.
- **Weekly Meal Planner:** Organize breakfast, lunch, and dinner across the week and explore recipes for planned meals.
- **MCP Tool Integration:** Use dedicated tools to add, retrieve, remove, and clear shopping-list items.
- **Persistent Storage:** Store shopping-list data using SQLite through the backend API.

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI, Uvicorn |
| AI Integration | Groq API |
| Tool Integration | Model Context Protocol (MCP), FastMCP |
| Database | SQLite |

## 🏗️ Architecture

1. **Frontend:** The React application provides the chat interface, recipe experience, weekly meal planner, and interactive shopping-list page.
2. **Backend API:** FastAPI handles application requests, AI interactions, and shopping-list persistence.
3. **AI Layer:** The Groq API powers conversational responses and recipe generation.
4. **MCP Server:** The Python MCP server exposes shopping-list tools that can be called by an MCP client.
5. **Database:** SQLite stores shopping-list data managed by the backend API.

## 📁 Project Structure

```text
HomeFlow-AI/
├── backend/
│   ├── api.py
│   ├── server.py
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── .gitignore
└── README.md
```

## ⚙️ Prerequisites

- Python installed
- Node.js and npm installed
- A Groq API key

## 🚀 Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/gahnavishnani/HomeFlow-AI.git
cd HomeFlow-AI
```

### 2. Install Backend Dependencies

From the project root, create a Python virtual environment:

**Windows PowerShell**

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file inside the `backend` directory and add your own Groq API key:

```env
GROQ_API_KEY=your_groq_api_key
```

Replace the placeholder with your own key. Never commit real API keys or secrets to GitHub.

### 4. Start the MCP Server

Open a terminal:

```powershell
cd backend
python server.py
```

The MCP server uses Streamable HTTP and is expected to run at:

`http://127.0.0.1:8000/mcp`

### 5. Start the FastAPI Backend

Open a second terminal from the project root:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn api:app --reload --port 8001
```

Backend health endpoint:

`http://127.0.0.1:8001/health`

Interactive API documentation:

`http://127.0.0.1:8001/docs`

### 6. Start the Frontend

Open a third terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL displayed by Vite, usually:

`http://localhost:5173`

## 🔌 MCP Shopping-List Tools

The MCP server exposes tools for:

- `add_item` — add an item to the shopping list.
- `get_shopping_list` — retrieve shopping-list items.
- `remove_item` — remove a matching item.
- `clear_items` — clear the MCP shopping list.

These tools demonstrate how MCP can expose application functionality to an AI-enabled client.

## 🔐 Security

- Never commit API keys or `.env` files.
- Keep virtual environments, `node_modules`, and local database files out of version control.
- Configure your own credentials before running the application.
- Treat API keys and other secrets as private.

## 🎯 Project Goal

HomeFlow AI explores how conversational AI and MCP-based tools can simplify household management by bringing recipe discovery, meal planning, and grocery-list management together in one application.
