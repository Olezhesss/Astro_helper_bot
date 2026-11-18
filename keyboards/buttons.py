from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from text_messages.bot_mes import (
    but_weather, but_sky, but_gps, but_facts,
    but_learn, apod, but_lang
)
from storage.json_work import load_localization

# === Кнопки выбора языка ===
lang_ru_button = KeyboardButton(text="🇷🇺 Русский")
lang_en_button = KeyboardButton(text="🇬🇧 English")

# === Клавиатура выбора языка ===
language_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [lang_ru_button, lang_en_button]
    ],
    resize_keyboard=True
)

# === Функция для получения главной клавиатуры ===
def get_main_keyboard(language: str = "ru") -> ReplyKeyboardMarkup:
    """Возвращает клавиатуру на выбранном языке"""

    if language == "en":
        en_dict = load_localization("en")
        buttons = [
            [KeyboardButton(text=en_dict.get("BUT_WEATHER", "🌆 Check weather"))],
            [KeyboardButton(text=en_dict.get("BUT_SKY", "🌌 Visible planets and light pollution"))],
            [KeyboardButton(text=en_dict.get("BUT_FACTS", "😲 Learn interesting fact"))],
            [KeyboardButton(text=en_dict.get("BUT_GPS", "📍 Share new location"), request_location=True)],
            [KeyboardButton(text=en_dict.get("BUT_LEARN", "📰 Read articles"))],
            [KeyboardButton(text=en_dict.get("BUT_APOD", "🔭 Astronomy Picture of the Day"))],
            [KeyboardButton(text=en_dict.get("BUT_LANG", "🌎 Change language"))],
        ]
    else:
        buttons = [
            [KeyboardButton(text=but_weather)],
            [KeyboardButton(text=but_sky)],
            [KeyboardButton(text=but_facts)],
            [KeyboardButton(text=but_gps, request_location=True)],
            [KeyboardButton(text=but_learn)],
            [KeyboardButton(text=apod)],
            [KeyboardButton(text=but_lang)],
        ]

    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# === Основная клавиатура (по умолчанию русская) ===
main_keyboard = get_main_keyboard("ru")