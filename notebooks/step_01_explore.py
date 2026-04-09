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


def main():
    if not LOG_PATH.exists():
        print(f"Файл не найден: {LOG_PATH}")
        return

    lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
    print(f"Всего строк: {len(lines)}")
    print("-" * 80)

    parsed = [parse_line(line) for line in lines]

    print("Первые 10 разобранных строк:")
    for row in parsed[:10]:
        print(row)

    print("-" * 80)

    service_counter = Counter(row["service"] for row in parsed if row["service"])
    print("Топ-10 сервисов:")
    for service, count in service_counter.most_common(10):
        print(f"{service}: {count}")

    print("-" * 80)

    print("Примеры текстов событий:")
    for row in parsed[:10]:
        print(row["message"])


if __name__ == "__main__":
    main()