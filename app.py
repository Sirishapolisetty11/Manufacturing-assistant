
import os
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from groq import Groq
import uvicorn

# --------- Load Groq API key from environment ----------
# You will set GROQ_API_KEY in your terminal before running.
api_key = os.environ.get("GROQ_API_KEY")
if not api_key:
    raise RuntimeError("GROQ_API_KEY environment variable not set")

client = Groq(api_key=api_key)

# --------- FastAPI app ----------
app = FastAPI()


# --------- Pydantic models for the /chat endpoint ----------
class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str


# --------- Web chat UI with voice input & voice output ----------
@app.get("/", response_class=HTMLResponse)
async def index():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Manufacturing Assistant</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #f5f5f5;
                margin: 0;
                padding: 0;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
            }
            .chat-container {
                background: #ffffff;
                width: 700px;
                max-width: 95%;
                border-radius: 12px;
                box-shadow: 0 4px 20px rgba(0,0,0,0.1);
                display: flex;
                flex-direction: column;
                overflow: hidden;
            }
            .chat-header {
                background: #1f6feb;
                color: white;
                padding: 16px;
                font-size: 18px;
                font-weight: bold;
            }
            #chatbox {
                padding: 16px;
                height: 400px;
                overflow-y: auto;
                background: #fafafa;
            }
            .msg {
                margin-bottom: 12px;
                line-height: 1.4;
            }
            .user { color: #0b5ed7; }
            .bot { color: #198754; }
            .chat-input-area {
                display: flex;
                border-top: 1px solid #eee;
                padding: 10px;
                background: #fff;
                align-items: center;
                gap: 8px;
            }
            #inputBox {
                flex: 1;
                padding: 10px;
                border: 1px solid #ccc;
                border-radius: 6px;
                font-size: 14px;
            }
            #sendBtn {
                padding: 10px 16px;
                border: none;
                border-radius: 6px;
                background: #1f6feb;
                color: white;
                font-weight: bold;
                cursor: pointer;
            }
            #sendBtn:disabled {
                background: #9bbcf7;
                cursor: default;
            }
            #micBtn {
                width: 40px;
                height: 40px;
                border-radius: 50%;
                border: none;
                background: #e9ecef;
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 18px;
            }
            #micBtn.listening {
                background: #dc3545;
                color: white;
            }
        </style>
    </head>
    <body>

    <div class="chat-container">
        <div class="chat-header">Manufacturing & Lab Assistant</div>
        <div id="chatbox"></div>
        <div class="chat-input-area">
            <button id="micBtn" title="Click to speak">🎤</button>
            <input type="text" id="inputBox"
                   placeholder="Ask a question (e.g., 'What does a spectrophotometer do?')">
            <button id="sendBtn">Send</button>
        </div>
    </div>

    <script>
        const chatbox = document.getElementById("chatbox");
        const inputBox = document.getElementById("inputBox");
        const sendBtn = document.getElementById("sendBtn");
        const micBtn  = document.getElementById("micBtn");

        function escapeHtml(text) {
            return text
                .replace(/&/g, "&amp;")
                .replace(/</g, "&lt;")
                .replace(/>/g, "&gt;");
        }

        function formatText(text) {
            const safe = escapeHtml(text);
            return safe.replace(/\\n/g, "<br>");
        }

        function addMessage(role, text) {
            const div = document.createElement("div");
            div.classList.add("msg");
            div.classList.add(role === "user" ? "user" : "bot");

            const formatted = formatText(text);
            div.innerHTML = "<b>" + (role === "user" ? "You" : "Assistant") + ":</b> " + formatted;

            chatbox.appendChild(div);
            chatbox.scrollTop = chatbox.scrollHeight;
        }

        function speakText(text) {
            if (!("speechSynthesis" in window)) return;
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            window.speechSynthesis.speak(utterance);
        }

        async function sendMessage() {
            const question = inputBox.value.trim();
            if (!question) return;
            addMessage("user", question);
            inputBox.value = "";
            sendBtn.disabled = true;
            sendBtn.innerText = "Thinking...";

            try {
                const response = await fetch("/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ question })
                });

                const data = await response.json();
                addMessage("bot", data.answer);
                speakText(data.answer);   // Assistant speaks the reply
            } catch (err) {
                addMessage("bot", "Error contacting server.");
            } finally {
                sendBtn.disabled = false;
                sendBtn.innerText = "Send";
            }
        }

        sendBtn.addEventListener("click", sendMessage);
        inputBox.addEventListener("keydown", function(e) {
            if (e.key === "Enter") {
                sendMessage();
            }
        });

        // -------- Speech-to-text (microphone) --------
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        let recognizer = null;
        let listening = false;

        if (SpeechRecognition) {
            recognizer = new SpeechRecognition();
            recognizer.lang = "en-US";
            recognizer.continuous = false;
            recognizer.interimResults = false;

            recognizer.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                inputBox.value = transcript;
                // If you want auto-send after voice input, uncomment:
                // sendMessage();
            };

            recognizer.onerror = (event) => {
                console.log("Speech recognition error:", event.error);
            };

            recognizer.onend = () => {
                listening = false;
                micBtn.classList.remove("listening");
            };

            micBtn.addEventListener("click", () => {
                if (!listening) {
                    listening = true;
                    micBtn.classList.add("listening");
                    try {
                        recognizer.start();
                    } catch (e) {
                        console.log("Recognizer start error:", e);
                    }
                } else {
                    recognizer.stop();
                }
            });
        } else {
            micBtn.disabled = true;
            micBtn.title = "Microphone not supported in this browser";
        }
    </script>

    </body>
    </html>
    """
    return HTMLResponse(html)


# --------- Chat API endpoint (used by web UI AND VR later) ----------
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",   # or "llama-3.1-8b-instant" if you prefer smaller
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a practical manufacturing operations assistant. "
                    "You help with assembly tasks, press brake operation, gage alignment, "
                    "spectrophotometer use, pressbrake machine, quality checks, and general shop-floor questions. "
                    "By default, give concise answers: 3–5 sentences or at most two short paragraphs. "
                    "Only give a long, detailed or step-by-step explanation if the user explicitly asks "
                    "Explain things clearly and step by step, in few sentenses. "
                    "Respond in plain text only; do not use markdown or lists."
                ),
            },
            {"role": "user", "content": req.question},
        ],
    )

    answer = response.choices[0].message.content
    return ChatResponse(answer=answer)


if __name__ == "__main__":
    # Local running; later for deployment you won't need this.
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
