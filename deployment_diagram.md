# Deployment Diagram для ProjectSchool

Ниже — простая deployment diagram для Telegram-бота ProjectSchool.

```mermaid
flowchart TD
    subgraph UserDevices["Пользовательские устройства"]
        User["Пользователь Telegram"]
        TelegramApp["Telegram app"]
    end

    subgraph HostingServer["Сервер для деплоя (VPS / Render / Heroku)" ]
        subgraph AppRuntime["Среда выполнения приложения"]
            PythonApp["Python app\nmain.py"]
            Aiogram["aiogram Dispatcher\nобработчики команд"]
        end

        subgraph ServerConfig["Конфигурация сервера"]
            EnvVars["Переменные окружения\nBOT_TOKEN\nOPENWEATHER_API_KEY"]
            Procfile["Process manager\nProcfile / systemd"]
        end

        subgraph PersistentStorage["Постоянное хранилище"]
            UsersJson["users.json"]
            FactsJson["int_facts.json"]
            EngJson["eng_mode.json"]
        end
    end

    subgraph ExternalServices["Внешние сервисы"]
        WeatherAPI["OpenWeatherMap API"]
        ApodSite["NASA APOD / HTML"]
        TranslateAPI["Google Translate"]
        RasterData["rasterio data file"]
    end

    User --> TelegramApp
    TelegramApp --> PythonApp
    PythonApp --> Aiogram
    Procfile --> PythonApp
    EnvVars --> PythonApp
    UsersJson --> PythonApp
    FactsJson --> PythonApp
    EngJson --> PythonApp

    PythonApp --> WeatherAPI
    PythonApp --> ApodSite
    PythonApp --> TranslateAPI
    PythonApp --> RasterData
```

## Краткое описание
- Пользователь пишет сообщения в Telegram.
- Telegram передаёт запросы вашему боту.
- На сервере запускается Python-приложение на базе aiogram.
- Бот читает данные из локальных JSON-файлов и переменных окружения.
- Для некоторых функций бот обращается к внешним API: OpenWeatherMap, NASA APOD, Google Translate.

## Что важно для реального деплоя
- На сервере должен быть установлен Python 3.8+.
- Нужно установить зависимости из requirements.txt.
- Надо передать переменные окружения: BOT_TOKEN и OPENWEATHER_API_KEY.
- Файлы users.json, int_facts.json и eng_mode.json должны быть доступны в рабочей директории приложения.
- Для постоянной работы лучше использовать systemd, Docker или хостинг с поддержкой long-running processes.
