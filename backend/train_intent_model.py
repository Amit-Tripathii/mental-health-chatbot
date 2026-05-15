import json
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

# Load KB.json
with open("data/KB.json", "r", encoding="utf-8") as f:
    kb = json.load(f)

# Prepare training data
texts, labels = [], []
for intent in kb.get("intents", []):
    tag = intent["tag"]
    for pattern in intent.get("patterns", []):
        texts.append(pattern)
        labels.append(tag)

# Create a DataFrame for clarity
df = pd.DataFrame({"text": texts, "label": labels})

# Split into train/test
X_train, X_test, y_train, y_test = train_test_split(df["text"], df["label"], test_size=0.2, random_state=42)

# Build pipeline (TF-IDF + Logistic Regression)
model = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1,2))),
    ("clf", LogisticRegression(max_iter=1000))
])

# Train
model.fit(X_train, y_train)

# Evaluate
preds = model.predict(X_test)
print(classification_report(y_test, preds))

# Save model
joblib.dump(model, "data/intent_model.joblib")
print("✅ Model saved to data/intent_model.joblib")
