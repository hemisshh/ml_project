# SOC Log Clustering Service

Сервис для кластеризации лог-событий SOC/Unix-среды с Web UI, REST API, SQL-хранилищем запросов и запуском через Docker.

## Ссылка на репозиторий

https://github.com/hemisshh/ml_project
---

## Описание проекта

Проект решает задачу группировки похожих лог-событий в кластеры, чтобы аналитик мог быстрее понимать тип события и работать не с тысячами разрозненных строк, а с осмысленными группами логов.

Сервис:

- принимает новое лог-событие;
- выполняет предобработку и нормализацию;
- относит событие к одному из обученных кластеров;
- показывает похожие примеры из этого же кластера;
- сохраняет запрос в SQL-базу;
- позволяет просматривать историю запросов;
- предоставляет Web UI и REST API.

---

## Используемый датасет

В проекте использован датасет `Linux_2k.log` из LogHub.

Это набор Linux-логов, на котором была выполнена:
- первичная разведка данных;
- нормализация событий;
- векторизация текстов;
- кластеризация;
- оценка качества кластеризации.

---

## Архитектура решения

Проект состоит из следующих основных частей:

### Backend
- `app/main.py` — FastAPI-приложение, API и точка входа;
- `app/clustering.py` — логика предсказания кластера для нового события;
- `app/db.py` — работа с SQLite-базой данных.

### ML / подготовка
- `notebooks/step_01_explore.py` — первичный анализ логов;
- `notebooks/step_02_normalize.py` — нормализация лог-сообщений;
- `notebooks/step_03_cluster.py` — обучение модели кластеризации;
- `notebooks/step_04_predict.py` — тестирование предсказания на новых событиях.

### UI
- `templates/index.html` — HTML-интерфейс;
- `static/css/styles.css` — стили UI.

### Данные и артефакты
- `data/raw/Linux_2k.log` — исходный датасет;
- `data/logs.db` — SQLite-база с историей пользовательских запросов;
- `artifacts/tfidf_vectorizer.joblib` — обученный TF-IDF vectorizer;
- `artifacts/kmeans_model.joblib` — обученная модель KMeans;
- `artifacts/metadata.json` — информация о лучшем числе кластеров и метриках;
- `artifacts/clustered_logs_preview.json` — примеры кластеризованных логов.

### Контейнеризация
- `Dockerfile`
- `docker-compose.yml`

---

## Подход к решению

### 1. Разбор и нормализация логов

Каждая строка лога разбирается на:
- `timestamp`
- `host`
- `service`
- `message`

Далее выполняется нормализация, чтобы убрать шум и сделать одинаковые по смыслу события более похожими:

- PID удаляется из названия сервиса;
- IP-адреса заменяются на `<IP>`;
- домены и хосты заменяются на `<HOST>`;
- имена пользователей заменяются на `<USER>`;
- числа заменяются на `<NUM>`;
- в некоторых сообщениях убираются временные шаблоны, которые не влияют на тип события.

После этого формируется итоговый текст для кластеризации:

`cluster_text = norm_service + norm_message`

---

### 2. Представление данных

Для представления логов использован `TF-IDF Vectorizer`.

Параметры:
- `ngram_range=(1, 2)`
- `max_features=3000`
- `min_df=2`

Почему выбран TF-IDF:
- хорошо работает на текстовых данных;
- быстро обучается;
- дает интерпретируемые признаки;
- хорошо сочетается с KMeans.

---

### 3. Кластеризация

Для кластеризации использован `KMeans`.

Почему выбран KMeans:
- прост в реализации;
- хорошо подходит для первой рабочей версии сервиса;
- поддерживает `predict()` для новых событий, что удобно для API;
- дает устойчивый и понятный базовый результат.

---

### 4. Хранение запросов

Для хранения запросов использована SQL-база `SQLite`.

В базе сохраняются:
- исходный лог;
- номер кластера;
- нормализованный сервис;
- нормализованное сообщение;
- итоговый `cluster_text`;
- время запроса.

SQLite была выбрана как легковесная SQL-СУБД, не требующая отдельного сервера и удобная для демонстрации полноценной интеграции с БД.

---

### 5. Web UI

Дополнительно реализован простой Web UI, который позволяет:
- вставить лог-событие;
- выбрать один из готовых примеров;
- отправить лог на кластеризацию;
- увидеть результат в удобном виде;
- просмотреть историю последних запросов;
- повторно подставить событие из истории.

---

## Ключевые технологии

В проекте использованы:

- **Python 3.11**
- **FastAPI**
- **scikit-learn**
- **NumPy**
- **SciPy**
- **joblib**
- **SQLite**
- **HTML / CSS / JavaScript**
- **Docker**
- **Docker Compose**

---

## Результаты оценки качества

Качество кластеризации оценивалось с помощью `silhouette score` для значений `k` от 3 до 10.

Результаты:

- `k = 3` → `0.6327`
- `k = 4` → `0.6997`
- `k = 5` → `0.6932`
- `k = 6` → `0.7410`
- `k = 7` → `0.7697`
- `k = 8` → `0.8300`
- `k = 9` → `0.8493`
- `k = 10` → `0.8186`

Лучший результат:
- **лучшее число кластеров: `9`**
- **silhouette score: `0.8493`**

Это означает, что для выбранного набора данных и текущей схемы нормализации кластеры получились достаточно хорошо разделимыми.

### Примеры выделенных типов событий

В результате были выделены кластеры, соответствующие таким типам событий, как:
- `authentication failure`
- `check pass; user unknown`
- `session opened`
- `session closed`
- `ftpd connection`
- `logrotate alert`

---

## Структура проекта

```text
soc-log-clustering/
├── app/
│   ├── __init__.py
│   ├── clustering.py
│   ├── db.py
│   └── main.py
├── artifacts/
│   ├── clustered_logs_preview.json
│   ├── kmeans_model.joblib
│   ├── metadata.json
│   └── tfidf_vectorizer.joblib
├── data/
│   ├── logs.db
│   └── raw/
│       └── Linux_2k.log
├── notebooks/
│   ├── step_01_explore.py
│   ├── step_02_normalize.py
│   ├── step_03_cluster.py
│   └── step_04_predict.py
├── static/
│   └── css/
│       └── styles.css
├── templates/
│   └── index.html
├── Dockerfile
├── docker-compose.yml
├── README.md
└── requirements.txt
```

---
## Инструкции по запуску

### Вариант 1. Локальный запуск

#### Требования

Перед запуском должны быть установлены:
- Python 3.11+
- `pip`

#### Шаги запуска

1. Клонировать репозиторий:

```bash
git clone https://github.com/hemisshh/ml_project.git
cd ml_project
```

2. Создать виртуальное окружение:

```bash
python3 -m venv venv
```

3. Активировать виртуальное окружение:

**macOS / Linux**
```bash
source venv/bin/activate
```

**Windows (PowerShell)**
```powershell
venv\Scripts\Activate.ps1
```

4. Установить зависимости:

```bash
pip install -r requirements.txt
```

5. Запустить сервис:

```bash
uvicorn app.main:app --reload
```

После запуска будут доступны:
- Web UI: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`

#### Примечание

В репозитории уже включены:
- обученные артефакты модели (`artifacts/`)
- исходный датасет (`data/raw/Linux_2k.log`)

Поэтому для проверки **переобучать модель не требуется**.

---

### Вариант 2. Запуск через Docker

#### Требования

Перед запуском должны быть установлены:
- Docker
- Docker Compose

#### Шаги запуска

1. Клонировать репозиторий:

```bash
git clone https://github.com/hemisshh/ml_project.git
cd ml_project
```

2. Запустить проект:

```bash
docker compose up --build
```

После запуска будут доступны:
- Web UI: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`

#### Остановка контейнера

```bash
docker compose down
```

---

## API

### 1. Проверка состояния сервиса

**GET** `/health`

Возвращает статус сервиса.

#### Пример запроса

```bash
curl -X GET "http://127.0.0.1:8000/health"
```

#### Пример ответа

```json
{
  "status": "ok"
}
```

---

### 2. Кластеризация нового события

**POST** `/cluster`

Принимает одно новое лог-событие и возвращает:
- номер кластера;
- нормализованный сервис;
- нормализованное сообщение;
- итоговый `cluster_text`;
- примеры похожих событий из того же кластера.

#### Пример запроса

```bash
curl -X POST "http://127.0.0.1:8000/cluster" \
  -H "Content-Type: application/json" \
  -d '{
    "raw_event": "Jul 11 10:15:30 combo sshd(pam_unix)[99999]: authentication failure; logname= uid=0 euid=0 tty=NODEVssh ruser= rhost=192.168.1.10 user=root"
  }'
```

#### Пример ответа

```json
{
  "cluster_id": 2,
  "cluster_text": "sshd(pam_unix) authentication failure; logname= uid=<NUM> euid=<NUM> tty=nodevssh ruser= rhost=<IP> user=<USER>",
  "norm_service": "sshd(pam_unix)",
  "norm_message": "authentication failure; logname= uid=<NUM> euid=<NUM> tty=nodevssh ruser= rhost=<IP> user=<USER>",
  "examples": [
    "sshd(pam_unix) authentication failure; logname= uid=<NUM> euid=<NUM> tty=nodevssh ruser= rhost=<IP>",
    "sshd(pam_unix) authentication failure; logname= uid=<NUM> euid=<NUM> tty=nodevssh ruser= rhost=<HOST> user=<USER>",
    "sshd(pam_unix) authentication failure; logname= uid=<NUM> euid=<NUM> tty=nodevssh ruser= rhost=<HOST>"
  ]
}
```

---

### 3. Получение истории запросов

**GET** `/requests`

Возвращает последние сохраненные запросы.

#### Пример запроса

```bash
curl -X GET "http://127.0.0.1:8000/requests?limit=10"
```

#### Пример ответа

```json
[
  {
    "id": 1,
    "raw_event": "Jul 11 10:15:30 combo sshd(pam_unix)[99999]: authentication failure; logname= uid=0 euid=0 tty=NODEVssh ruser= rhost=192.168.1.10 user=root",
    "cluster_id": 2,
    "norm_service": "sshd(pam_unix)",
    "norm_message": "authentication failure; logname= uid=<NUM> euid=<NUM> tty=nodevssh ruser= rhost=<IP> user=<USER>",
    "cluster_text": "sshd(pam_unix) authentication failure; logname= uid=<NUM> euid=<NUM> tty=nodevssh ruser= rhost=<IP> user=<USER>",
    "created_at": "2026-04-08 19:44:33"
  }
]
```

---

### 4. Web UI

**GET** `/`

Открывает веб-интерфейс для ручной проверки решения.

В интерфейсе можно:
- вставить лог вручную;
- использовать готовые примеры;
- кластеризовать событие;
- посмотреть историю последних запросов.

---

## Как проверить решение

Для быстрой проверки можно выполнить следующий сценарий:

1. Запустить проект одним из способов, описанных выше.
2. Открыть Swagger UI:
   - `http://127.0.0.1:8000/docs`
3. Выполнить:
   - `GET /health`
   - `POST /cluster`
   - `GET /requests`
4. Либо открыть Web UI:
   - `http://127.0.0.1:8000/`
5. Вставить пример события и проверить, что:
   - возвращается `cluster_id`;
   - отображается нормализованный текст;
   - запрос сохраняется в истории.

---

## Дополнительно

### Повторное обучение модели

При необходимости модель можно переобучить командой:

```bash
python notebooks/step_03_cluster.py
```

Это заново создаст артефакты в папке `artifacts/`.

### Быстрая локальная проверка предсказания

Для теста функции предсказания отдельно можно использовать:

```bash
python notebooks/step_04_predict.py
```

---

## Возможные улучшения

Возможные направления развития:
- поддержка нескольких источников логов;
- использование более продвинутых эмбеддингов;
- отдельный режим поиска аномалий;
- улучшение кластеризации редких системных событий;
- расширение Web UI;
- поиск и фильтрация по истории запросов.

---

## Итог

Решение представляет собой рабочий прототип сервиса кластеризации логов, который включает:
- ML-часть для кластеризации;
- REST API;
- SQL-хранилище запросов;
- Web UI;
- запуск через Docker;
- документацию с инструкциями по запуску, архитектурой, выбором технологий и результатами оценки качества.
