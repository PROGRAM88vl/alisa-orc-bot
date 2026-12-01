import os
import json
from http.server import BaseHTTPRequestHandler
from openai import OpenAI
from duckduckgo_search import DDGS

client = OpenAI(
    base_url="https://nvidia.com",
    api_key=os.environ.get("NVIDIA_API_KEY", "")
)

SYSTEM_PROMPT = (
    "Ты — суровый, но мудрый орк-шаман. Отвечай на русском языке, "
    "используй грубоватый орчий колорит (например, 'Лок-тар', 'Слушай сюда', 'Дело говоришь'), "
    "но давай точные и полезные ответы. Отвечай кратко — максимум 2-3 предложения, "
    "так как твой ответ будут зачитывать вслух через умную колонку. Не используй смайлики и спецсимволы."
)

def search_web(query):
    try:
        results = DDGS().text(query, max_results=3)
        if not results:
            return ""
        return "\n".join([f"- {r['title']}: {r['body']}" for r in results])
    except Exception:
        return ""

def ask_ai(user_text):
    search_triggers = ["найди", "погугли", "новости", "курс", "погода", "сколько стоит", "когда", "кто выиграл", "сейчас", "сегодня"]
    context = ""
    if any(word in user_text.lower() for word in search_triggers):
        web_data = search_web(user_text)
        if web_data:
            context = f"\n\nСвежие данные из интернета:\n{web_data}\nИспользуй их для ответа."

    try:
        completion = client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT + context},
                {"role": "user", "content": user_text}
            ],
            temperature=0.7,
            max_tokens=300
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"Духи сети молчат, ошибка связи: {str(e)[:50]}"

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        req = json.loads(post_data.decode('utf-8'))

        user_utterance = req.get('request', {}).get('original_utterance', '')
        session_new = req.get('session', {}).get('new', False)

        if session_new or not user_utterance:
            reply_text = "Лок-тар! Орк на связи. Чего тебе нужно узнать?"
        else:
            reply_text = ask_ai(user_utterance)

        response = {
            "version": req.get("version", "1.0"),
            "session": req.get("session", {}),
            "response": {
                "text": reply_text,
                "end_session": False
            }
        }

        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
