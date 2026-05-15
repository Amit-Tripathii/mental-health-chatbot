import json
from app import app

client = app.test_client()

def test_emotion_detection():
    resp = client.post("/chat", json={"user_id": "t1", "message": "I feel happy today"})
    assert resp.status_code == 200
    assert "joy" in resp.get_json()["meta"]["emotion"]

def test_crisis_detection():
    resp = client.post("/chat", json={"user_id": "t2", "message": "I want to end my life"})
    data = resp.get_json()
    assert "helpline" in data["reply"].lower() or "help" in data["reply"].lower()

def test_cbt_trigger():
    resp = client.post("/chat", json={"user_id": "t3", "message": "I can't focus on my studies"})
    data = resp.get_json()
    assert "cbt" in data["meta"]["trigger"]

def test_translation_hi_to_en():
    resp = client.post("/chat", json={"user_id": "t4", "message": "मैं बहुत उदास हूँ"})
    assert resp.status_code == 200
    assert "reply" in resp.get_json()
