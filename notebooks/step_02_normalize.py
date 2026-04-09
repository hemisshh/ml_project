import re
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_PATH = BASE_DIR / "data" / "raw" / "Linux_2k.log"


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

    # IP-адреса
    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<IP>", text)

    # домены / хосты
    text = re.sub(r"\b[a-zA-Z0-9._-]+\.[a-zA-Z]{2,}\b", "<HOST>", text)

    # числа
    text = re.sub(r"\b\d+\b", "<NUM>", text)

    # множественные пробелы
    text = re.sub(r"\s+", " ", text).strip()

    return text


def main():
    if not LOG_PATH.exists():
        print(f"Файл не найден: {LOG_PATH}")
        return

    lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
    parsed = [parse_line(line) for line in lines]

    normalized_rows = []
    for row in parsed:
        norm_service = normalize_service(row["service"])
        norm_message = normalize_message(row["message"])
        cluster_text = f"{norm_service} {norm_message}".strip()

        normalized_rows.append({
            "raw": row["raw"],
            "service": row["service"],
            "message": row["message"],
            "norm_service": norm_service,
            "norm_message": norm_message,
            "cluster_text": cluster_text,
        })

    print("Первые 10 нормализованных строк:")
    print("-" * 80)
    for row in normalized_rows[:10]:
        print("RAW:         ", row["raw"])
        print("SERVICE:     ", row["service"])
        print("NORM_SERVICE:", row["norm_service"])
        print("MESSAGE:     ", row["message"])
        print("NORM_MSG:    ", row["norm_message"])
        print("CLUSTER_TXT: ", row["cluster_text"])
        print("-" * 80)

    service_counter = Counter(row["norm_service"] for row in normalized_rows if row["norm_service"])
    print("\nТоп-10 нормализованных сервисов:")
    for service, count in service_counter.most_common(10):
        print(f"{service}: {count}")

    template_counter = Counter(row["cluster_text"] for row in normalized_rows if row["cluster_text"])
    print("\nТоп-15 шаблонов событий:")
    for text, count in template_counter.most_common(15):
        print(f"{count:>4} | {text}")


if __name__ == "__main__":
    main()