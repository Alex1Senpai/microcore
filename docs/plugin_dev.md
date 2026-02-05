# Руководство разработчика плагинов

## Введение

Плагин — это независимый модуль, который реализует конкретную бизнес-логику (CRM, HR, Склад и т.д.). Плагины работают изолированно и общаются с внешним миром только через API Ядра.

## Создание плагина

### 1. Структура файлов

Каждый плагин должен находиться в своей директории внутри `plugins/` и содержать файл `main.py`.

```
plugins/
└── my_super_plugin/
    └── main.py
```

### 2. Минимальный код (`main.py`)

```python
from plugins.base_plugin import BasePlugin, PluginManifest
import asyncio

class MySuperPlugin(BasePlugin):
    # 1. Определение манифеста (Метаданные)
    def define_manifest(self) -> PluginManifest:
        return PluginManifest(
            name="MySuperPlugin",
            version="1.0.0",
            description="Мой первый плагин",
            permissions=["user.read"] # Запрашиваемые права
        )

    # 2. Инициализация (Вызывается при старте)
    async def initialize(self):
        self.log("Плагин инициализируется...")
        # Регистрация обработчиков событий/запросов
        self.register_handler("my_plugin.say_hello", self.handle_hello)

    # 3. Фоновая логика (Event Loop)
    async def run_business_logic(self):
        self.log("Плагин запущен!")
        while True:
            await asyncio.sleep(10)
            # Можно отправлять запросы другим плагинам
            # await self.request("other_plugin.do_work", {"data": 123})

    # 4. Обработчик запроса
    def handle_hello(self, payload, requester):
        return {"message": f"Hello, {requester}! You sent: {payload}"}
```

## API Плагина

Ваш класс наследуется от `BasePlugin` и имеет доступ к следующим методам:

### `self.log(message: str)`
Записывает сообщение в лог. Логи автоматически помечаются именем процесса и плагина.

### `self.register_handler(topic: str, handler: Callable)`
Регистрирует функцию, которая будет вызвана, когда кто-то отправит запрос в топик `topic`.
*   `topic`: Уникальное имя события (например, `crm.create_lead`).
*   `handler`: Функция (синхронная или асинхронная), принимающая `payload` и `requester`.

### `await self.request(topic: str, payload: Any) -> ApiResponse`
Отправляет RPC-запрос другому плагину и ждет ответ.
*   Возвращает объект `ApiResponse` с полями `success` (bool) и `data` (результат) или `error`.

## Жизненный цикл

1.  **Загрузка**: Ядро читает `define_manifest` (статически, без выполнения кода).
2.  **Запуск**: Создается отдельный процесс ОС.
3.  **Инициализация**: Вызывается `initialize()`.
4.  **Работа**: Запускается `run_business_logic()` параллельно с прослушиванием событий.
5.  **Heartbeat**: Плагин автоматически шлет сигнал "я жив" каждые 3 секунды.
