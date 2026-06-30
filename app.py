"""
Flask entry point.

Routes:
    POST /api/messages       — Bot Framework messages (Workflow A)
    POST /api/scheduled-task — Trigger birthday / anniversary proactive messages (Workflow E)
    GET  /                   — Health check
"""
# ── Load .env FIRST, before any other import reads os.getenv ──────────────
# On Azure App Service the real env vars are already set by the platform,
# so load_dotenv is a no-op there (override=False keeps platform values).
# Locally it populates the vars so DefaultConfig picks them up correctly.
import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
# ─────────────────────────────────────────────────────────────────────────

import asyncio
import logging

from flask import Flask, request, jsonify, make_response, render_template_string
import mimetypes
import io
import docx
from openai import AzureOpenAI
from botbuilder.core import BotFrameworkAdapter, BotFrameworkAdapterSettings, TurnContext
from botbuilder.schema import Activity

from config import DefaultConfig
from bots import MyBot
from repositories.conversation_repository import ConversationRepository
from repositories.employee_repository import EmployeeRepository
from services.proactive_service import ProactiveService
from services.birthday_service import BirthdayService
from services.notification_service import NotificationService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App & config
# ---------------------------------------------------------------------------
app = Flask(__name__)
CONFIG = DefaultConfig()

# Startup guard — fail loudly if the App ID is missing or still a placeholder
_app_id = CONFIG.APP_ID or ""
if not _app_id or "placeholder" in _app_id.lower() or "sample" in _app_id.lower():
    logging.warning(
        "⚠️  MICROSOFT_APP_ID is missing or contains a placeholder value: '%s'. "
        "Bot authentication will fail. Set the correct value in Azure App Service "
        "environment variables (Configuration → Application settings).",
        _app_id,
    )
else:
    logging.info("✅ MICROSOFT_APP_ID loaded: %s", _app_id)

# ---------------------------------------------------------------------------
# Bot Framework Adapter
# ---------------------------------------------------------------------------
SETTINGS = BotFrameworkAdapterSettings(
    app_id=CONFIG.APP_ID,
    app_password=CONFIG.APP_PASSWORD,
    channel_auth_tenant=(
        CONFIG.MICROSOFT_APP_TENANT_ID
        if CONFIG.MICROSOFT_APP_TYPE == "SingleTenant"
        else None
    ),
)
ADAPTER = BotFrameworkAdapter(SETTINGS)


async def _on_error(context: TurnContext, error: Exception) -> None:
    logger.error("[on_turn_error] %s", error, exc_info=True)
    await context.send_activity("The bot encountered an error. Please try again.")


ADAPTER.on_turn_error = _on_error

# ---------------------------------------------------------------------------
# Bot instance
# ---------------------------------------------------------------------------
BOT = MyBot(CONFIG.APP_ID, CONFIG.APP_PASSWORD)

# ---------------------------------------------------------------------------
# Birthday service (Workflow E) — only wired when storage is configured
# ---------------------------------------------------------------------------
def _make_birthday_service() -> BirthdayService:
    conn = CONFIG.AZURE_STORAGE_CONNECTION_STRING
    return BirthdayService(
        employee_repo=EmployeeRepository(conn),
        convo_repo=ConversationRepository(conn),
        proactive_svc=ProactiveService(ADAPTER, CONFIG.APP_ID,conn),
        whizible_token_url=CONFIG.WHIZIBLE_TOKEN_URL,
        whizible_allocation_url=CONFIG.WHIZIBLE_ALLOCATION_URL,
        whizible_username=CONFIG.WHIZIBLE_USERNAME,
        whizible_password=CONFIG.WHIZIBLE_PASSWORD,
        birthday_image_b64=CONFIG.BIRTHDAY_IMAGE_B64 or None,
    )

# ---------------------------------------------------------------------------
# Notification service factory (Workflow F)
# ---------------------------------------------------------------------------
def _make_notification_service() -> NotificationService:
    conn = CONFIG.AZURE_STORAGE_CONNECTION_STRING
    return NotificationService(
        convo_repo=ConversationRepository(conn),
        proactive_svc=ProactiveService(ADAPTER, CONFIG.APP_ID, conn),
    )


# ---------------------------------------------------------------------------
# Helper: run async handlers from Flask's sync context
# ---------------------------------------------------------------------------
def _run(coro):
    """
    Run a coroutine from a synchronous Flask request context.
    asyncio.run() creates a clean event loop each call and is safe for use
    in a multi-threaded WSGI server (each thread gets its own loop).
    """
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/")
def health():
    return jsonify({"status": "running"})


SECURE_VIEWER_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ filename }} - View Only</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        body {
            margin: 0;
            padding: 0;
            background-color: #0f0f13;
            color: #cdd6f4;
            font-family: 'Outfit', sans-serif;
            display: flex;
            flex-direction: column;
            height: 100vh;
            overflow: hidden;
            user-select: none;
            -webkit-user-select: none;
            -moz-user-select: none;
            -ms-user-select: none;
        }
        header {
            background-color: #16161f;
            padding: 14px 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #28283d;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
            z-index: 10;
        }
        h1 {
            margin: 0;
            font-size: 1.15rem;
            font-weight: 500;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            max-width: 70%;
            letter-spacing: -0.01em;
            color: #f5e0dc;
        }
        .badge {
            background: linear-gradient(135deg, #f38ba8, #fab387);
            color: #11111b;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.72rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            box-shadow: 0 2px 8px rgba(243, 139, 168, 0.2);
        }
        #viewer-container {
            flex: 1;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 24px;
            gap: 24px;
            background-color: #16161e;
        }
        canvas {
            box-shadow: 0 12px 32px rgba(0, 0, 0, 0.6);
            border-radius: 8px;
            max-width: 100%;
            background-color: #ffffff;
            pointer-events: none;
        }
        #text-content {
            background-color: #1e1e2e;
            color: #cdd6f4;
            width: 100%;
            max-width: 800px;
            padding: 40px;
            box-sizing: border-box;
            border-radius: 12px;
            box-shadow: 0 12px 32px rgba(0, 0, 0, 0.5);
            border: 1px solid #313244;
            white-space: pre-wrap;
            font-size: 1.05rem;
            line-height: 1.65;
            overflow-y: auto;
        }
        #loading {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            font-size: 1.15rem;
            color: #a6adc8;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 12px;
        }
        .spinner {
            width: 32px;
            height: 32px;
            border: 3px solid rgba(205, 214, 244, 0.15);
            border-radius: 50%;
            border-top-color: #f38ba8;
            animation: spin 1s ease-in-out infinite;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
    </style>
    <style media="print">
        body { display: none !important; }
        #viewer-container { display: none !important; }
    </style>
</head>
<body oncontextmenu="return false;">
    <header>
        <h1>{{ filename }}</h1>
        <span class="badge">View Only</span>
    </header>
    
    <div id="viewer-container">
        {% if is_pdf %}
            <div id="loading">
                <div class="spinner"></div>
                <span>Preparing secure document preview...</span>
            </div>
        {% else %}
            <div id="text-content">{{ text_content }}</div>
        {% endif %}
    </div>

    {% if is_pdf %}
    <script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/2.16.105/pdf.min.js"></script>
    <script>
        pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/2.16.105/pdf.worker.min.js';

        const url = '/api/pdf-content/{{ file_id }}';
        const container = document.getElementById('viewer-container');
        const loadingDiv = document.getElementById('loading');

        pdfjsLib.getDocument(url).promise.then(function(pdf) {
            loadingDiv.style.display = 'none';
            for (let pageNum = 1; pageNum <= pdf.numPages; pageNum++) {
                renderPage(pdf, pageNum);
            }
        }).catch(function(error) {
            console.error('Error loading PDF:', error);
            loadingDiv.innerHTML = '<span style="color:#f38ba8;">Failed to load secure document preview.</span>';
        });

        function renderPage(pdf, pageNum) {
            pdf.getPage(pageNum).then(function(page) {
                const viewport = page.getViewport({ scale: 1.5 });
                const canvas = document.createElement('canvas');
                const ctx = canvas.getContext('2d');
                
                canvas.height = viewport.height;
                canvas.width = viewport.width;
                container.appendChild(canvas);
                
                const renderContext = {
                    canvasContext: ctx,
                    viewport: viewport
                };
                page.render(renderContext);
            });
        }
    </script>
    {% endif %}

    <script>
        // Disable common printing/saving keyboard shortcuts
        window.addEventListener('keydown', function(e) {
            // Ctrl+P (Print)
            if ((e.ctrlKey || e.metaKey) && e.key === 'p') {
                e.preventDefault();
                alert("Printing is disabled for this secure document.");
            }
            // Ctrl+S (Save)
            if ((e.ctrlKey || e.metaKey) && e.key === 's') {
                e.preventDefault();
                alert("Saving/Downloading is disabled for this secure document.");
            }
            // Ctrl+U (View Source)
            if ((e.ctrlKey || e.metaKey) && e.key === 'u') {
                e.preventDefault();
            }
        });
    </script>
</body>
</html>
"""


# @app.route("/api/view-file/<file_id>", methods=["GET"])
@app.get("/api/view-file/<file_id>")
def view_file(file_id):
    """
    Stream a secure HTML view-only page of the document.
    """
    if not CONFIG.AZURE_ENDPOINT or not CONFIG.AZURE_API_KEY:
        return jsonify({"error": "Azure OpenAI credentials not configured"}), 503

    try:
        client = AzureOpenAI(
            azure_endpoint=CONFIG.AZURE_ENDPOINT,
            api_key=CONFIG.AZURE_API_KEY,
            api_version=CONFIG.AZURE_API_VERSION,
        )
        file_metadata = client.files.retrieve(file_id)
        filename = getattr(file_metadata, "filename", "document").strip()

        is_pdf = filename.lower().endswith(".pdf")
        text_content = ""

        if not is_pdf:
            # Non-PDF files: read and render text
            file_content_response = client.files.content(file_id)
            file_bytes = file_content_response.read()

            if filename.lower().endswith(".docx"):
                try:
                    doc = docx.Document(io.BytesIO(file_bytes))
                    paragraphs = [p.text for p in doc.paragraphs]
                    # Also parse tables if any
                    for table in doc.tables:
                        for row in table.rows:
                            row_text = [cell.text for cell in row.cells]
                            paragraphs.append(" | ".join(row_text))
                    text_content = "\n".join(paragraphs)
                except Exception as docx_err:
                    logging.error(f"Error parsing docx {file_id}: {docx_err}")
                    text_content = "Failed to parse secure Word document preview."
            else:
                try:
                    text_content = file_bytes.decode("utf-8", errors="ignore")
                except Exception as decode_err:
                    text_content = "Binary preview not supported for this file type."

        html = render_template_string(
            SECURE_VIEWER_HTML,
            filename=filename,
            file_id=file_id,
            is_pdf=is_pdf,
            text_content=text_content
        )
        return make_response(html)

    except Exception as e:
        logging.error(f"Error rendering viewer for {file_id}: {e}", exc_info=True)
        return jsonify({"error": f"Failed to load document: {str(e)}"}), 500

# @app.route("/api/pdf-content/<file_id>", methods=["GET"])
@app.get("/api/pdf-content/<file_id>")
def pdf_content(file_id):
    """
    Internal route to stream raw bytes for secure rendering.
    """
    if not CONFIG.AZURE_ENDPOINT or not CONFIG.AZURE_API_KEY:
        return jsonify({"error": "Azure OpenAI credentials not configured"}), 503

    try:
        client = AzureOpenAI(
            azure_endpoint=CONFIG.AZURE_ENDPOINT,
            api_key=CONFIG.AZURE_API_KEY,
            api_version=CONFIG.AZURE_API_VERSION,
        )
        file_metadata = client.files.retrieve(file_id)
        filename = getattr(file_metadata, "filename", "document")
        file_content_response = client.files.content(file_id)
        file_bytes = file_content_response.read()

        mime_type, _ = mimetypes.guess_type(filename)
        if not mime_type:
            mime_type = "application/octet-stream"

        response = make_response(file_bytes)
        response.headers["Content-Type"] = mime_type
        return response
    except Exception as e:
        logging.error(f"Error serving pdf-content {file_id}: {e}", exc_info=True)
        return jsonify({"error": f"Failed to retrieve file content: {str(e)}"}), 500



@app.post("/api/messages")
def messages():
    """Receive Bot Framework activities (Workflow A)."""
    if "application/json" not in request.headers.get("Content-Type", ""):
        return jsonify({"error": "Unsupported content type"}), 415

    body = request.json
    activity = Activity().deserialize(body)
    auth_header = request.headers.get("Authorization", "")

    try:
        response = _run(
            ADAPTER.process_activity(activity, auth_header, BOT.on_turn)
        )
        if response:
            return jsonify(response.body), response.status
        return "", 200
    except Exception as exc:
        logger.error("Error processing activity: %s", exc, exc_info=True)
        return jsonify({"error": "Internal Server Error"}), 500


@app.post("/api/scheduled-task")
def scheduled_task():
    """
    Trigger birthday + anniversary proactive messages (Workflow E).

    Body (JSON): { "RegionName": "India" }
    """
    if not CONFIG.AZURE_STORAGE_CONNECTION_STRING:
        return jsonify({"error": "AZURE_STORAGE_CONNECTION_STRING not configured"}), 503

    body = request.get_json(silent=True) or {}
    region = body.get("RegionName", "").strip()
    if not region:
        return jsonify({"error": "RegionName is required"}), 400

    try:
        svc = _make_birthday_service()
        result = _run(svc.run(region))
        logger.info("Scheduled task completed for %s: %s", region, result)
        return jsonify({"status": "ok", "region": region, **result})
    except Exception as exc:
        logger.error("Scheduled task error: %s", exc, exc_info=True)
        return jsonify({"error": "Internal server error"}), 500

@app.post("/api/notification/send")
def send_notification():
    """
    Send personalized proactive notification messages to a list of employee emails (Workflow F).
    Body (JSON): { "EmployeeEmails": ["..."], "Message": "..." }
    """
    if not CONFIG.AZURE_STORAGE_CONNECTION_STRING:
        return jsonify({"error": "AZURE_STORAGE_CONNECTION_STRING not configured"}), 503

    body = request.get_json(silent=True) or {}
    employee_emails = body.get("EmployeeEmails")
    message = body.get("Message", "").strip()

    if not isinstance(employee_emails, list) or not message:
        return jsonify({"error": "Invalid request. Please provide a valid list of emails and a message."}), 400

    try:
        svc = _make_notification_service()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(svc.send_notification_message(employee_emails, message))
        logging.info(f"Notification sending task completed: {result}")
        return jsonify({"status": "ok", **result})
    except Exception as e:
        logging.error(f"Notification sending task error: {e}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=CONFIG.PORT)
