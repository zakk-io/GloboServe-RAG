# GloboServe-RAG Telegram Adapter

This is a Flask-based bridge that connects a **Telegram Bot** to a local **RAG (Retrieval-Augmented Generation)** backend. It acts as a webhook listener that processes incoming messages from Telegram, queries the RAG system, and sends the generated responses back to the user.

## 🚀 Workflow

1.  **Telegram User** sends a message to the bot.
2.  **Telegram Bot API** sends a POST request to this application's `/webhook` endpoint.
3.  **Flask App** extracts the user's query and sends it to the local RAG backend (`http://127.0.0.1:8000/ask`).
4.  **RAG Backend** processes the query and returns an answer.
5.  **Flask App** sends the answer back to the user via the Telegram Bot API's `sendMessage` method.

## 🛠️ Prerequisites

*   Python 3.12+
*   A Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
*   A public URL (e.g., via **ngrok**) to expose the local Flask server for Telegram webhooks.
*   A running RAG backend service on `http://127.0.0.1:8000/ask`.

## 📦 Installation

1.  **Clone the repository** (if applicable) and navigate to the `telegram` directory.
2.  **Set up a virtual environment**:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Linux/macOS
    # or
    .\venv\Scripts\activate   # On Windows
    ```
3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## ⚙️ Configuration

Create a `.env` file in the root directory (already present in the workspace) with the following variables:

```env
GloboServe_bot_token=YOUR_TELEGRAM_BOT_TOKEN
public_url=YOUR_NGROK_PUBLIC_URL
```

## 🏃 Running the Application

Start the Flask server:

```bash
python app.py
```
By default, the server runs on `http://127.0.0.1:5000`.

## 🔗 Webhook Setup

Telegram needs to know where to send incoming messages. You must register your `public_url` with the Telegram API.

You can use the provided `api.rest` file (with the REST Client extension in VS Code) or run a `curl` command:

```bash
curl -X POST "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook" \
     -H "Content-Type: application/json" \
     -d '{"url": "<YOUR_PUBLIC_URL>/webhook"}'
```

## 📂 Project Structure

*   `app.py`: Main Flask application with `/webhook` and logic for querying the RAG backend.
*   `.env`: Environment variables (Token and URL).
*   `api.rest`: Convenient file for setting up or deleting the Telegram webhook.
*   `venv/`: Python virtual environment.
