"""
Offline mental-health chatbot backend.

The app uses local assets when they are available, but every optional ML feature
has a deterministic fallback so imports, tests, and development startup do not
depend on network access.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import random
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request
from flask_cors import CORS
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

try:
    import torch
    import torch.nn as nn
except Exception:
    torch = None
    nn = None

try:
    from argostranslate import translate
except Exception:
    translate = None

try:
    from sentence_transformers import SentenceTransformer, util
except Exception:
    SentenceTransformer = None
    util = None


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "chatbot.db"
KB_PATH = DATA_DIR / "KB.json"
VOCAB_PATH = DATA_DIR / "vocab.json"
LABELS_PATH = DATA_DIR / "labels.json"
EMOTION_MODEL_PATH = DATA_DIR / "emotion_bilstm.pth"

MAX_MEMORY_TURNS = 5
SIMILARITY_THRESHOLD = 0.35

CRISIS_KEYWORDS = [
    "suicide",
    "kill myself",
    "end my life",
    "i don't want to live",
    "no reason to live",
    "give up",
    "hurt myself",
    "suicidal",
]

HELPLINE_MSG = (
    "I'm really sorry you're feeling this way. You matter and help is available. "
    "In India, call 9152987821 (KIRAN) or 91-9820466726 (AASRA). "
    "If you are in immediate danger, please reach out to local emergency services."
)

CBT_MODULES = {
    "breathing": {
        "title": "Box Breathing",
        "steps": [
            "Sit comfortably.",
            "Inhale for 4 seconds.",
            "Hold for 4 seconds.",
            "Exhale for 4 seconds.",
            "Hold for 4 seconds and repeat 4 rounds.",
        ],
    },
    "behavioral_activation": {
        "title": "Behavioral Activation",
        "steps": [
            "List 3 small enjoyable tasks.",
            "Pick one task to do today.",
            "Notice your mood afterward from 1 to 5.",
            "Plan the next small task.",
        ],
    },
    "cognitive_restructuring": {
        "title": "Cognitive Restructuring",
        "steps": [
            "Write the negative thought.",
            "List evidence for and against it.",
            "Form a balanced alternative thought.",
        ],
    },
}


if nn is not None:
    class BiLSTMEmotion(nn.Module):
        def __init__(self, vocab_size: int, embed_dim: int = 128, hidden_dim: int = 128, num_classes: int = 6):
            super().__init__()
            self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
            self.lstm = nn.LSTM(embed_dim, hidden_dim, bidirectional=True, batch_first=True)
            self.fc = nn.Linear(hidden_dim * 2, num_classes)
            self.softmax = nn.Softmax(dim=1)

        def forward(self, x):
            x = self.embedding(x)
            _, (hidden, _) = self.lstm(x)
            out = torch.cat((hidden[-2], hidden[-1]), dim=1)
            return self.softmax(self.fc(out))
else:
    BiLSTMEmotion = None


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


vocab = load_json(VOCAB_PATH, {})
labels = load_json(LABELS_PATH, ["sadness", "joy", "love", "anger", "fear", "surprise"])
sent_analyzer = SentimentIntensityAnalyzer()

device = torch.device("cuda" if torch and torch.cuda.is_available() else "cpu") if torch else None
emotion_model = None

if torch and BiLSTMEmotion and vocab and EMOTION_MODEL_PATH.exists():
    try:
        emotion_model = BiLSTMEmotion(vocab_size=len(vocab), num_classes=len(labels))
        emotion_model.load_state_dict(torch.load(EMOTION_MODEL_PATH, map_location=device))
        emotion_model.to(device)
        emotion_model.eval()
        print("Emotion model loaded from local data.")
    except Exception as exc:
        print(f"Emotion model unavailable, using keyword fallback: {exc}")
        emotion_model = None


def preprocess_text(text: str, max_len: int = 50):
    words = re.sub(r"[^a-z\s]", "", text.lower()).split()
    sequence = [vocab.get(word, 1) for word in words][:max_len]
    sequence += [0] * (max_len - len(sequence))
    return torch.tensor([sequence], dtype=torch.long, device=device)


def keyword_emotion(text: str) -> str:
    text_lower = text.lower()
    lexicon = {
        "joy": ["happy", "great", "good", "excited", "glad", "joy", "better", "thanks", "thank"],
        "sadness": ["sad", "depressed", "hopeless", "empty", "crying", "worthless", "lonely"],
        "anger": ["angry", "frustrated", "mad", "irritated", "annoyed"],
        "fear": ["scared", "afraid", "fear", "panic", "anxious", "nervous", "worried"],
        "love": ["love", "care", "connected", "kind"],
        "surprise": ["surprised", "unexpected", "wow", "shocked"],
    }
    for emotion, words in lexicon.items():
        if any(word in text_lower for word in words):
            return emotion

    compound = sent_analyzer.polarity_scores(text)["compound"]
    if compound > 0.35:
        return "joy"
    if compound < -0.35:
        return "sadness"
    return "neutral"


def predict_emotion(text: str) -> str:
    text_lower = text.lower().strip()
    if any(greeting == text_lower for greeting in ["hi", "hello", "hey", "good morning", "good evening"]):
        return "neutral"

    if emotion_model is None:
        return keyword_emotion(text)

    try:
        with torch.no_grad():
            outputs = emotion_model(preprocess_text(text))
            emotion = labels[torch.argmax(outputs, dim=1).item()]
    except Exception:
        return keyword_emotion(text)

    compound = sent_analyzer.polarity_scores(text)["compound"]
    if compound > 0.4 and emotion in {"sadness", "anger", "fear"}:
        return "joy"
    if compound < -0.4 and emotion in {"joy", "love", "surprise"}:
        return "sadness"
    if abs(compound) < 0.2:
        return "neutral"
    return emotion


def load_translators():
    if translate is None:
        return None, None
    try:
        languages = translate.get_installed_languages()
        en_lang = next((lang for lang in languages if lang.code == "en"), None)
        hi_lang = next((lang for lang in languages if lang.code == "hi"), None)
        if en_lang and hi_lang:
            return en_lang.get_translation(hi_lang), hi_lang.get_translation(en_lang)
    except Exception as exc:
        print(f"Translation unavailable: {exc}")
    return None, None


en_to_hi, hi_to_en = load_translators()

kb = load_json(KB_PATH, {"intents": []})
patterns: list[str] = []
responses: list[str] = []
tags: list[str] = []

for intent in kb.get("intents", []):
    tag = intent.get("tag", "unknown")
    intent_responses = intent.get("responses") or ["I'm here to listen."]
    for pattern in intent.get("patterns", []):
        patterns.append(pattern.lower().strip())
        responses.append(random.choice(intent_responses))
        tags.append(tag)

responses_by_tag = {intent.get("tag", "unknown"): intent.get("responses", []) for intent in kb.get("intents", [])}

semantic_model = None
pattern_embeddings = None
if SentenceTransformer is not None:
    try:
        semantic_model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
        pattern_embeddings = semantic_model.encode(patterns or ["hello"], convert_to_tensor=True)
        print("SentenceTransformer loaded from local cache.")
    except Exception as exc:
        print(f"SentenceTransformer unavailable, using lexical matcher: {exc}")


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def lexical_similarity(left: str, right: str) -> float:
    left_counts = Counter(tokenize(left))
    right_counts = Counter(tokenize(right))
    if not left_counts or not right_counts:
        return 0.0

    common = set(left_counts) & set(right_counts)
    numerator = sum(left_counts[word] * right_counts[word] for word in common)
    left_norm = math.sqrt(sum(value * value for value in left_counts.values()))
    right_norm = math.sqrt(sum(value * value for value in right_counts.values()))
    return numerator / (left_norm * right_norm)


def best_intent(message: str) -> tuple[str | None, float]:
    if not patterns:
        return None, 0.0

    if semantic_model is not None and pattern_embeddings is not None and util is not None:
        msg_embedding = semantic_model.encode(message, convert_to_tensor=True)
        scores = util.cos_sim(msg_embedding, pattern_embeddings)
        best_index = int(scores.argmax())
        return tags[best_index], float(scores[0][best_index])

    scored = [(index, lexical_similarity(message, pattern)) for index, pattern in enumerate(patterns)]
    best_index, score = max(scored, key=lambda item: item[1])
    return tags[best_index], score


app = Flask(__name__)
CORS(app)

DATA_DIR.mkdir(exist_ok=True)
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cur = conn.cursor()
cur.executescript(
    """
    CREATE TABLE IF NOT EXISTS phq9_results(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT, score INT, severity TEXT, answers TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS gad7_results(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT, score INT, severity TEXT, answers TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS cbt_progress(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id TEXT, module TEXT, step_index INT, data TEXT, updated_at TEXT
    );
    """
)
conn.commit()

conversation_memory: dict[str, list[dict[str, str]]] = {}


def add_memory(uid: str, role: str, text: str) -> None:
    conversation_memory.setdefault(uid, []).append({"r": role, "t": text})
    if len(conversation_memory[uid]) > MAX_MEMORY_TURNS * 2:
        conversation_memory[uid] = conversation_memory[uid][-MAX_MEMORY_TURNS * 2 :]


def crisis(text: str) -> bool:
    return any(keyword in text.lower() for keyword in CRISIS_KEYWORDS)


def score_phq9(answers: list[int]) -> tuple[int, str]:
    score = sum(map(int, answers))
    if score <= 4:
        return score, "Minimal"
    if score <= 9:
        return score, "Mild"
    if score <= 14:
        return score, "Moderate"
    if score <= 19:
        return score, "Moderately Severe"
    return score, "Severe"


def score_gad7(answers: list[int]) -> tuple[int, str]:
    score = sum(map(int, answers))
    if score <= 4:
        return score, "Minimal"
    if score <= 9:
        return score, "Mild"
    if score <= 14:
        return score, "Moderate"
    return score, "Severe"


def maybe_translate_to_english(message: str) -> str:
    if hi_to_en and re.search(r"[\u0900-\u097F]", message):
        try:
            return hi_to_en.translate(message)
        except Exception as exc:
            print(f"Hindi to English translation error: {exc}")
    return message


def maybe_translate_from_english(reply: str, original_message: str) -> str:
    if en_to_hi and re.search(r"[\u0900-\u097F]", original_message):
        try:
            return en_to_hi.translate(reply)
        except Exception as exc:
            print(f"English to Hindi translation error: {exc}")
    return reply


def bot_reply(message: str, uid: str) -> tuple[str, dict[str, Any]]:
    msg_lower = message.lower()
    emotion = predict_emotion(message)
    sentiment_score = sent_analyzer.polarity_scores(message)["compound"]
    sentiment_label = "positive" if sentiment_score >= 0.3 else "negative" if sentiment_score <= -0.3 else "neutral"

    if emotion == "sadness" and any(phrase in msg_lower for phrase in ["die", "can't live", "life is pointless", "i hate myself"]):
        return HELPLINE_MSG, {"crisis": True, "emotion": emotion}

    if any(word in msg_lower for word in ["relax", "breathe", "breathing", "calm", "panic", "can't breathe", "exam stress"]):
        return (
            "You seem tense. Let's try a short Box Breathing CBT exercise to calm your mind.",
            {"trigger": "cbt_breathing", "emotion": emotion},
        )

    if any(word in msg_lower for word in ["no motivation", "bored", "tired", "unproductive", "can't focus", "burnout"]):
        return (
            "It sounds like you're feeling drained. Let's try a Behavioral Activation CBT exercise to rebuild focus and energy.",
            {"trigger": "cbt_behavioral", "emotion": emotion},
        )

    if any(word in msg_lower for word in ["negative thought", "worthless", "guilty", "self blame", "i failed"]):
        return (
            "You might be stuck in a negative thought cycle. Let's try a Cognitive Restructuring CBT exercise to reframe that.",
            {"trigger": "cbt_cognitive", "emotion": emotion},
        )

    if any(word in msg_lower for word in ["depressed", "sad", "hopeless", "down", "empty", "lost interest", "no energy", "crying"]):
        return (
            "It sounds like you're feeling low. Would you like to take a quick PHQ-9 questionnaire to understand your mood better?",
            {"suggest": "phq9", "emotion": emotion},
        )

    if any(word in msg_lower for word in ["anxious", "nervous", "worried", "stressed", "panic", "tense", "overthinking", "exam fear"]):
        return (
            "It sounds like you're feeling anxious. Would you like to take a quick GAD-7 self-check to assess your anxiety levels?",
            {"suggest": "gad7", "emotion": emotion},
        )

    last_bot_text = ""
    for entry in reversed(conversation_memory.get(uid, [])):
        if entry.get("r") == "bot":
            last_bot_text = entry.get("t", "").lower()
            break

    if msg_lower in {"yes", "yeah", "y", "ok", "okay", "sure"}:
        if "phq" in last_bot_text:
            return (
                "Great. Starting PHQ-9. I'll ask 9 quick questions about how you've felt in the last 2 weeks.",
                {"trigger": "phq9_start", "emotion": emotion},
            )
        if "gad" in last_bot_text:
            return (
                "Okay. Starting GAD-7. I'll ask 7 quick questions about anxiety and worry.",
                {"trigger": "gad7_start", "emotion": emotion},
            )

    tag, score = best_intent(message)
    if tag and score >= SIMILARITY_THRESHOLD:
        possible_responses = responses_by_tag.get(tag) or []
        reply = random.choice(possible_responses) if possible_responses else "I'm here to listen. Tell me more about that."
    elif sentiment_score < -0.45:
        reply = "I can sense you might be struggling. Would you like to take a quick PHQ-9 self-check?"
    else:
        reply = "I'm here for you. How have your studies been going lately?"

    if emotion == "sadness" and sentiment_label == "negative":
        reply = "I'm sorry you're feeling low. Many students feel this way under academic pressure. Want to talk about it?"
    elif emotion == "joy":
        reply = "That's wonderful. What made you feel happy today?"
    elif emotion == "anger":
        reply = "I can sense some frustration, maybe due to studies or results. Let's take a deep breath together."
    elif emotion == "fear":
        reply = "It's okay to feel nervous before exams or deadlines. Would you like me to guide you through breathing?"

    return reply, {"emotion": emotion, "sentiment": sentiment_label}


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    uid = data.get("user_id", "anon")
    original_msg = (data.get("message") or "").strip()
    if not original_msg:
        return jsonify({"reply": "Please say something."})

    message = maybe_translate_to_english(original_msg)
    if crisis(message):
        return jsonify({"reply": maybe_translate_from_english(HELPLINE_MSG, original_msg), "meta": {"crisis": True}})

    add_memory(uid, "user", message)
    reply, meta = bot_reply(message, uid)
    reply = maybe_translate_from_english(reply, original_msg)
    add_memory(uid, "bot", reply)
    return jsonify({"reply": reply, "meta": meta})


@app.route("/phq9", methods=["POST"])
def phq9():
    data = request.get_json() or {}
    answers = data.get("answers", [])
    if len(answers) != 9:
        return jsonify({"error": "need 9 answers"}), 400

    score, severity = score_phq9(answers)
    cur.execute(
        "INSERT INTO phq9_results VALUES(NULL,?,?,?,?,?)",
        (data.get("user_id", "anon"), score, severity, json.dumps(answers), dt.datetime.utcnow().isoformat()),
    )
    conn.commit()
    recommendation = (
        "Please reach out for professional help."
        if severity in {"Moderately Severe", "Severe"}
        else "Consider counseling and CBT exercises."
        if severity == "Moderate"
        else "Good to check in. Keep practicing self-care."
    )
    return jsonify({"score": score, "severity": severity, "recommendation": recommendation})


@app.route("/gad7", methods=["POST"])
def gad7():
    data = request.get_json() or {}
    answers = data.get("answers", [])
    if len(answers) != 7:
        return jsonify({"error": "need 7 answers"}), 400

    score, severity = score_gad7(answers)
    cur.execute(
        "INSERT INTO gad7_results VALUES(NULL,?,?,?,?,?)",
        (data.get("user_id", "anon"), score, severity, json.dumps(answers), dt.datetime.utcnow().isoformat()),
    )
    conn.commit()
    recommendation = (
        "Please reach out to a professional."
        if severity == "Severe"
        else "Try relaxation and CBT techniques."
        if severity == "Moderate"
        else "Mild anxiety. Focus on breathing and mindfulness."
    )
    return jsonify({"score": score, "severity": severity, "recommendation": recommendation})


@app.route("/cbt/<module_name>", methods=["GET"])
def cbt_get(module_name: str):
    module = CBT_MODULES.get(module_name)
    if not module:
        return jsonify({"error": "not found"}), 404
    return jsonify(module)


@app.route("/cbt/<module_name>/progress", methods=["POST"])
def cbt_progress(module_name: str):
    data = request.get_json() or {}
    cur.execute(
        "INSERT INTO cbt_progress VALUES(NULL,?,?,?,?,?)",
        (
            data.get("user_id", "anon"),
            module_name,
            data.get("step_index", 0),
            json.dumps(data.get("data", {})),
            dt.datetime.utcnow().isoformat(),
        ),
    )
    conn.commit()
    return jsonify({"ok": True})


@app.route("/")
def home():
    return "Mental Health Chatbot API (offline smart edition)"


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"Smart chatbot backend running on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False)
