# Ядро Плагиновой Системы (Micro-Kernel Architecture)

[![CI](https://github.com/Alex1Senpai/microcore/actions/workflows/ci.yml/badge.svg)](https://github.com/Alex1Senpai/microcore/actions/workflows/ci.yml)

Это распределенная, мультипроцессная система для управления бизнес-процессами через плагины. Система обеспечивает изоляцию плагинов, безопасную загрузку и взаимодействие через шину событий Redis.

## Основные возможности

*   **Мультипроцессность**: Каждый плагин работает в своем процессе ОС. Падение плагина не убивает ядро.
*   **Безопасная загрузка**: Статический анализ кода (AST) перед запуском предотвращает выполнение вредоносного кода на этапе импорта.
*   **Распределенность**: Взаимодействие через Redis Pub/Sub (RPC паттерн).
*   **Отказоустойчивость**: Механизм Watchdog и Heartbeat для мониторинга состояния плагинов.
*   **Персистентность**: Данные хранятся в PostgreSQL (через SQLAlchemy).
*   **Кэширование**: Поддержка Redis Cache.
*   **Деградация без Redis**: Без Redis ядро продолжает обслуживать свои локальные обработчики, а межпроцессные вызовы сразу возвращают понятную ошибку вместо зависания.

## Архитектура

```mermaid
flowchart TB
    subgraph Plugins["Плагины: каждый в своём процессе ОС"]
        CRM["our_crm"]
        HR["our_hr"]
    end

    subgraph Kernel["Ядро"]
        PM["Plugin Manager<br/>AST-проверка манифеста, запуск процесса"]
        BUS["Request Bus<br/>RPC поверх Redis Pub/Sub"]
        SEC["Security Manager<br/>токены и права плагинов"]
        WD["Watchdog<br/>контроль heartbeat"]
        DS["Data Storage<br/>оптимистичные блокировки по версии"]
    end

    PM -->|spawn| CRM
    PM -->|spawn| HR
    CRM <-->|"bus:requests / kernel:responses"| BUS
    HR <-->|"bus:requests / kernel:responses"| BUS
    BUS -->|"проверка токена и прав"| SEC
    WD -.->|"heartbeat:*"| REDIS
    BUS --> REDIS[(Redis)]
    SEC --> DB[(PostgreSQL / SQLite)]
    DS --> DB
```

Запрос плагина идёт так: плагин публикует сообщение с `request_id` в `bus:requests`, адресат обрабатывает его и отвечает в `kernel:responses`, ядро сопоставляет ответ с ожидающим `Future` по `request_id` и отдаёт результат с таймаутом. Обработчики самого ядра вызываются напрямую, с той же проверкой токена и прав.

## Требования

*   Python 3.10+
*   Redis
*   PostgreSQL (опционально, по умолчанию SQLite)

## Быстрый старт

### 1. Локальный запуск (без Docker)

Убедитесь, что у вас запущен Redis на `localhost:6379`.

```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск системы
python main.py
```

### 2. Запуск в Docker

```bash
cp .env.example .env   # задайте свои пароль БД и SECRET_KEY
docker compose up --build
```

Система поднимет контейнеры: `kernel`, `redis`, `postgres`.

## Тесты

```bash
python -m unittest discover -s tests -t . -v
```

Тесты не требуют ни Redis, ни PostgreSQL: база создаётся во временном SQLite-файле, а недоступный Redis имитируется моком. Проверяются вызов обработчиков, права доступа, отказ по невалидному токену и работа без Redis.

## Структура проекта

*   `core/` - Исходный код ядра (менеджеры, безопасность, шина).
*   `plugins/` - Директория с плагинами.
*   `docs/` - Документация.
*   `tests/` - Тесты.

## Документация

*   [Архитектура системы](docs/architecture.md) - Подробное описание компонентов.
*   [Разработка плагинов](docs/plugin_dev.md) - Руководство по созданию новых плагинов.
