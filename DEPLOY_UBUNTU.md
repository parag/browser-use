# Deploying Browser-Use API on Ubuntu Server

This guide explains how to deploy the `server_api.py` on a clean Ubuntu 22.04 or 24.04 server.

## 1. Prerequisites
- A server with at least 4GB RAM (browsers are memory hungry).
- Python 3.11+ installed.
- (Optional) Docker installed.

## 2. Option A: Native Deployment (Recommended for Debugging)

### Update System & Install Dependencies
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv git libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 libgbm1 libasound2 libpangocairo-1.0-0 libpango-1.0-0
```

### Clone and Setup
```bash
git clone https://github.com/browser-use/browser-use.git
cd browser-use
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install fastapi uvicorn python-dotenv
```

### Install Playwright Browsers
```bash
playwright install chromium
playwright install-deps
```

### Configure Environment
Create a `.env` file in the root directory:
```bash
OPENAI_API_KEY=sk-your-key-here
ANTHROPIC_API_KEY=your-key-here
```

### Run the Server
```bash
uvicorn server_api:app --host 0.0.0.0 --port 8000
```

---

## 3. Option B: Docker Deployment (Recommended for Production)

### Build the Image
```bash
docker build -t browser-use-api .
```

### Run the Container
```bash
docker run -d \
  -p 8000:8000 \
  -e OPENAI_API_KEY=sk-xxx \
  --name browser-agent \
  browser-use-api
```

## 4. How to call the API
Submit a task using `curl` or any API client:

```bash
curl -X POST http://YOUR_SERVER_IP:8000/run \
     -H "Content-Type: application/json" \
     -d '{
       "task": "Go to Google and tell me the current weather in New York",
       "model_provider": "openai",
       "headless": true
     }'
```

## 5. Vision and CAPTCHAs
To handle CAPTCHAs, ensure you use a vision-capable model:
- `gpt-4o` (Default in `server_api.py`)
- `claude-3-5-sonnet-20240620`
- `gemini-1.5-pro`

The agent will automatically capture screenshots when it encounters complex UI or CAPTCHAs, and the LLM will use its vision capabilities to solve them.
