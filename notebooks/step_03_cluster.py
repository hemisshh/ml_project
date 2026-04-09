import json
import re
from collections import Counter
from pathlib import Path

import joblib
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_PATH = BASE_DIR / "data" / "raw" / "Linux_2k.log"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
ARTIFACTS_DIR.mkdir(exist_ok=True)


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

    # сначала убираем хвост времени у FTP-сообщений
    text = re.sub(
        r"\bat\s+[a-z]{3}\s+[a-z]{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\d{4}\b",
        "",
        text,
    )

    # IP-адреса
    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<IP>", text)

    # домены / хосты
    text = re.sub(r"\b[a-zA-Z0-9._-]+\.[a-zA-Z]{2,}\b", "<HOST>", text)

    # нормализация пользователей
    text = re.sub(r"\buser=[a-zA-Z0-9_-]+\b", "user=<USER>", text)
    text = re.sub(r"\bfor user [a-zA-Z0-9_-]+\b", "for user <USER>", text)
    text = re.sub(r"\bsession opened for user [a-zA-Z0-9_-]+\b", "session opened for user <USER>", text)
    text = re.sub(r"\bsession closed for user [a-zA-Z0-9_-]+\b", "session closed for user <USER>", text)

    # числа
    text = re.sub(r"\b\d+\b", "<NUM>", text)

    # лишние пробелы
    text = re.sub(r"\s+", " ", text).strip()

    return text


def build_rows() -> list[dict]:
    if not LOG_PATH.exists():
        raise FileNotFoundError(f"Файл не найден: {LOG_PATH}")

    lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
    rows = []

    for line in lines:
        parsed = parse_line(line)
        norm_service = normalize_service(parsed["service"])
        norm_message = normalize_message(parsed["message"])
        cluster_text = f"{norm_service} {norm_message}".strip()

        rows.append({
            "raw": parsed["raw"],
            "timestamp": parsed["timestamp"],
            "host": parsed["host"],
            "service": parsed["service"],
            "message": parsed["message"],
            "norm_service": norm_service,
            "norm_message": norm_message,
            "cluster_text": cluster_text,
        })

    return rows


def select_best_k(x_matrix, k_min: int = 3, k_max: int = 10) -> tuple[int, dict]:
    scores = {}

    for k in range(k_min, k_max + 1):
        model = KMeans(n_clusters=k, random_state=42, n_init=20)
        labels = model.fit_predict(x_matrix)
        score = silhouette_score(x_matrix, labels, metric="cosine")
        scores[k] = score
        print(f"k={k}: silhouette={score:.4f}")

    best_k = max(scores, key=scores.get)
    return best_k, scores


def print_cluster_summary(rows: list[dict], labels, vectorizer, model) -> None:
    feature_names = vectorizer.get_feature_names_out()
    cluster_sizes = Counter(labels)

    print("\nРазмеры кластеров:")
    for cluster_id, size in sorted(cluster_sizes.items()):
        print(f"cluster {cluster_id}: {size}")

    print("\nОписание кластеров:")
    for cluster_id in range(model.n_clusters):
        print("-" * 80)
        print(f"CLUSTER {cluster_id}")

        center = model.cluster_centers_[cluster_id]
        top_indices = center.argsort()[-10:][::-1]
        top_terms = [feature_names[i] for i in top_indices]
        print("Топ-слова:", ", ".join(top_terms))

        examples = []
        seen = set()

        for row, label in zip(rows, labels):
            if label == cluster_id and row["cluster_text"] not in seen:
                examples.append(row["cluster_text"])
                seen.add(row["cluster_text"])
            if len(examples) == 5:
                break

        print("Примеры:")
        for example in examples:
            print(" -", example)


def save_artifacts(rows: list[dict], labels, vectorizer, model, best_k: int, scores: dict) -> None:
    for row, label in zip(rows, labels):
        row["cluster_id"] = int(label)

    joblib.dump(vectorizer, ARTIFACTS_DIR / "tfidf_vectorizer.joblib")
    joblib.dump(model, ARTIFACTS_DIR / "kmeans_model.joblib")

    metadata = {
        "best_k": best_k,
        "scores": scores,
        "num_rows": len(rows),
    }

    with open(ARTIFACTS_DIR / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    with open(ARTIFACTS_DIR / "clustered_logs_preview.json", "w", encoding="utf-8") as f:
        json.dump(rows[:200], f, ensure_ascii=False, indent=2)

    print("\nАртефакты сохранены в папку artifacts/")


def main():
    rows = build_rows()
    texts = [row["cluster_text"] for row in rows if row["cluster_text"]]

    print(f"Всего подготовленных текстов: {len(texts)}")

    vectorizer = TfidfVectorizer(
        max_features=3000,
        ngram_range=(1, 2),
        min_df=2,
    )
    x_matrix = vectorizer.fit_transform(texts)

    print(f"Размер матрицы TF-IDF: {x_matrix.shape}")

    print("\nПодбор лучшего k:")
    best_k, scores = select_best_k(x_matrix, k_min=3, k_max=10)
    print(f"\nЛучшее число кластеров: {best_k}")

    final_model = KMeans(n_clusters=best_k, random_state=42, n_init=20)
    labels = final_model.fit_predict(x_matrix)

    print_cluster_summary(rows, labels, vectorizer, final_model)
    save_artifacts(rows, labels, vectorizer, final_model, best_k, scores)


if __name__ == "__main__":
    main()