import json
import re
from pathlib import Path

import joblib

BASE_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = BASE_DIR / "artifacts"

VECTORIZER_PATH = ARTIFACTS_DIR / "tfidf_vectorizer.joblib"
MODEL_PATH = ARTIFACTS_DIR / "kmeans_model.joblib"
PREVIEW_PATH = ARTIFACTS_DIR / "clustered_logs_preview.json"


def parse_line(line: str) -> dict:
    line = line.strip()
    parts = line.split(maxsplit=4)

    if len(parts) < 5:
        return {
            "raw": line,
            "timestamp": None,
            "host": None,
            "service": None,
            "message": line,
        }

    timestamp = " ".join(parts[:3])
    host = parts[3]
    rest = parts[4]

    if ": " in rest:
        service, message = rest.split(": ", 1)
    else:
        service, message = rest, ""

    return {
        "raw": line,
        "timestamp": timestamp,
        "host": host,
        "service": service,
        "message": message,
    }


def normalize_service(service: str) -> str:
    if not service:
        return ""
    service = re.sub(r"\[\d+\]", "", service)
    service = re.sub(r"\s+", " ", service).strip()
    return service


def normalize_message(message: str) -> str:
    if not message:
        return ""

    text = message.lower()

    text = re.sub(
        r"\bat\s+[a-z]{3}\s+[a-z]{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\d{4}\b",
        "",
        text,
    )

    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<IP>", text)
    text = re.sub(r"\b[a-zA-Z0-9._-]+\.[a-zA-Z]{2,}\b", "<HOST>", text)

    text = re.sub(r"\buser=[a-zA-Z0-9_-]+\b", "user=<USER>", text)
    text = re.sub(r"\bfor user [a-zA-Z0-9_-]+\b", "for user <USER>", text)
    text = re.sub(r"\bsession opened for user [a-zA-Z0-9_-]+\b", "session opened for user <USER>", text)
    text = re.sub(r"\bsession closed for user [a-zA-Z0-9_-]+\b", "session closed for user <USER>", text)

    text = re.sub(r"\b\d+\b", "<NUM>", text)
    text = re.sub(r"\s+", " ", text).strip()

    return text


def build_cluster_text(raw_event: str) -> dict:
    parsed = parse_line(raw_event)
    norm_service = normalize_service(parsed["service"])
    norm_message = normalize_message(parsed["message"])
    cluster_text = f"{norm_service} {norm_message}".strip()

    return {
        "raw": raw_event,
        "timestamp": parsed["timestamp"],
        "host": parsed["host"],
        "service": parsed["service"],
        "message": parsed["message"],
        "norm_service": norm_service,
        "norm_message": norm_message,
        "cluster_text": cluster_text,
    }


def load_artifacts():
    vectorizer = joblib.load(VECTORIZER_PATH)
    model = joblib.load(MODEL_PATH)

    preview = []
    if PREVIEW_PATH.exists():
        with open(PREVIEW_PATH, "r", encoding="utf-8") as f:
            preview = json.load(f)

    return vectorizer, model, preview


def get_cluster_examples(cluster_id: int, preview: list, limit: int = 3) -> list[str]:
    examples = []
    seen = set()

    for row in preview:
        if row.get("cluster_id") == cluster_id:
            text = row.get("cluster_text", "")
            if text and text not in seen:
                examples.append(text)
                seen.add(text)
        if len(examples) >= limit:
            break

    return examples


def predict_cluster(raw_event: str) -> dict:
    vectorizer, model, preview = load_artifacts()

    prepared = build_cluster_text(raw_event)
    x = vectorizer.transform([prepared["cluster_text"]])
    cluster_id = int(model.predict(x)[0])

    examples = get_cluster_examples(cluster_id, preview, limit=3)

    return {
        "cluster_id": cluster_id,
        "cluster_text": prepared["cluster_text"],
        "norm_service": prepared["norm_service"],
        "norm_message": prepared["norm_message"],
        "examples": examples,
    }