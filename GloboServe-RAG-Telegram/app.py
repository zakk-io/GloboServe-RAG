from flask import Flask, request
from dotenv import load_dotenv
import requests
import os

load_dotenv()

app = Flask(__name__)


def ask(user_query: str):
    try:
        response = requests.post(
            "http://127.0.0.1:8000/ask", 
            json={"query": user_query},
        )

        response.raise_for_status()
        data = response.json()

        return data.get("answer", "No answer found")

    except Exception as e:
        return f"Error: {str(e)}"


def sendMessage(chat_id, answer):
    token = os.getenv("GloboServe_bot_token") 

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    requests.post(url, data={
        "chat_id": chat_id,
        "text": answer
    })


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json

    message = data.get("message", {})
    user_query = message.get("text")
    chat_id = message.get("chat", {}).get("id")

    if not user_query or not chat_id:
        return {"ok": True}

    answer = ask(user_query)
    sendMessage(chat_id, answer)

    return {"ok": True}  


if __name__ == "__main__":
    app.run(debug=True, port=5000)