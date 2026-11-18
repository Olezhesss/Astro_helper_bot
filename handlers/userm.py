import os
os.environ["GDAL_CACHEMAX"] = "8"
os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"

import asyncio
import json
import random
import re
from typing import Any
import aiohttp
from aiogram import F, Router, types
from aiogram.filters import Command
from aiogram.types import Message
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
from dotenv import load_dotenv
import rasterio

# Импорт модулей проекта
from keyboards.buttons import get_main_keyboard, language_keyboard, main_keyboard
from storage.json_work import *
from text_messages.bot_mes import *

# === Настройка роутера и API ===
router = Router()
load_dotenv()
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")


# === Helper функции для получения языка и текстов ===
def get_user_language(user_id: str) -> str:
    """Получить язык пользователя"""
    user = get_user(user_id)
    return user.get("language", "ru") if user else "ru"


def get_localized_text(key: str, user_id: str) -> Any:
    """Получить локализованный текст, массив или словарь сообщения"""
    language = get_user_language(user_id)

    if language == "en":
        en_dict = load_localization("en")
        return en_dict.get(key)

    return globals().get(key)


def get_user_keyboard(user_id: str):
    """Получить клавиатуру на языке пользователя"""
    language = get_user_language(user_id)
    return get_main_keyboard(language)


# === APOD (Асинхронный с выборочным переводом) ===
async def send_apod(message: types.Message):
    user_id = str(message.from_user.id)
    language = get_user_language(user_id)

    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(APOD_URL, timeout=10) as response:
                html_text = await response.text()
        except Exception:
            err_msg = (
                "🌌 Failed to load Astronomy Picture of the Day. Try again later."
                if language == "en"
                else "🌌 Не удалось загрузить картинку дня. Попробуйте позже."
            )
            await message.answer(err_msg)
            return

    soup = BeautifulSoup(html_text, "html.parser")

    title = (
        soup.find("b").text.strip()
        if soup.find("b")
        else "Astronomy Picture of the Day"
    )
    img_tag = soup.find("img")
    img_url = APOD_DOMAIN + img_tag["src"] if img_tag else None

    full_text = soup.get_text(separator="\n")
    start, end = full_text.find("Explanation:"), full_text.find(
        "Tomorrow's picture"
    )
    explanation = (
        " ".join(full_text[start:end].split())
        if start != -1 and end != -1
        else "Description unavailable."
    )

    # === ЛОКАЛИЗАЦИЯ И ПЕРЕВОД ===
    if language == "en":
        # Для английского оставляем текст оригинальным, как есть
        final_title = title
        final_text = explanation
    else:
        # Для русского переводим через GoogleTranslator
        final_title = GoogleTranslator(source="auto", target="ru").translate(title)
        final_text = GoogleTranslator(source="auto", target="ru").translate(explanation)

    caption = f"🌌 *{final_title}*"

    if len(caption) + len(final_text) < 1000:
        if img_url:
            await message.answer_photo(
                img_url,
                caption=f"{caption}\n\n{final_text}",
                parse_mode="Markdown",
            )
        else:
            await message.answer(
                f"{caption}\n\n{final_text}", parse_mode="Markdown"
            )
    else:
        if img_url:
            await message.answer_photo(
                img_url, caption=caption, parse_mode="Markdown"
            )
        else:
            await message.answer(caption, parse_mode="Markdown")

        parts = [
            final_text[i : i + 3500]
            for i in range(0, len(final_text), 3500)
        ]
        for part in parts:
            await message.answer(part)


# === Команды APOD ===
@router.message(Command("apod"))
async def apod_command(message: Message):
    await send_apod(message)


@router.message(F.text == apod)
async def apod_button_handler(message: Message):
    await send_apod(message)


@router.message(
    lambda message: message.text
    and "picture" in message.text.lower()
    and "day" in message.text.lower()
)
async def apod_button_handler_en(message: Message):
    await send_apod(message)


# === Команды текстовые ===
@router.message(Command("stto"))
async def sttoa(message: Message):
    user_id = str(message.from_user.id)
    text = get_localized_text("STTO", user_id) or stto
    await message.answer(text)


@router.message(lambda message: message.text == but_facts)
async def facts_button_handler(message: Message):
    if space_facts:
        fact = random.choice(space_facts)
        await message.answer(f"{fact}")
    else:
        await message.answer("Факты временно недоступны 🌌")


@router.message(
    lambda message: message.text
    and "fact" in message.text.lower()
    and "interesting" in message.text.lower()
)
async def facts_button_handler_en(message: Message):
    user_id = str(message.from_user.id)
    en_facts = get_localized_text("SPACE_FACTS", user_id)
    if en_facts:
        fact = random.choice(en_facts)
        await message.answer(f"{fact}")
    elif space_facts:
        fact = random.choice(space_facts)
        await message.answer(f"{fact}")
    else:
        await message.answer("Facts are temporary unavailable 🌌")


# === Старт и выбор языка ===
@router.message(Command("start"))
async def start(message: Message):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if not user:
        upsert_user(user_id, {"language": None})
    
    await message.answer(
        "👋 Привет! Выберите язык интерфейса / Choose your language:", 
        reply_markup=language_keyboard
    )


@router.message(F.text == "🇷🇺 Русский")
async def set_language_ru(message: Message):
    user_id = str(message.from_user.id)
    user = get_user(user_id) or {}
    user["language"] = "ru"
    upsert_user(user_id, user)

    keyboard = get_user_keyboard(user_id)
    await message.answer(START_MESSAGE, reply_markup=keyboard)


@router.message(F.text == "🇬🇧 English")
async def set_language_en(message: Message):
    user_id = str(message.from_user.id)
    user = get_user(user_id) or {}
    user["language"] = "en"
    upsert_user(user_id, user)

    keyboard = get_user_keyboard(user_id)
    start_msg = get_localized_text("START_MESSAGE", user_id)

    if not start_msg:
        start_msg = "Welcome! Interface language is set to English. 🌌"

    await message.answer(start_msg, reply_markup=keyboard)

@router.message(F.text.in_({but_lang, "🌎 Change language"}))
async def change_language_handler(message: Message):
    await message.answer(
        "👋 Выберите язык интерфейса / Choose your language:",
        reply_markup=language_keyboard
    )

@router.message(Command("help"))
async def help(message: Message):
    user_id = str(message.from_user.id)
    keyboard = get_user_keyboard(user_id)
    text = get_localized_text("HELP_MESSAGE", user_id)
    await message.answer(text, reply_markup=keyboard)


# === Получение геолокации ===
@router.message(Command("gps"))
async def send_gps_button(message: Message):
    user_id = str(message.from_user.id)
    keyboard = get_user_keyboard(user_id)
    text = get_localized_text("GPS_MESSAGE", user_id)
    await message.answer(text, reply_markup=keyboard)


@router.message(F.location)
async def handle_location(message: Message):
    lat = message.location.latitude
    lon = message.location.longitude
    user_id = str(message.from_user.id)
    
    # 1. Защита от пустых или некорректных координат
    if lat is None or lon is None:
        # Можете заменить на локализованный текст, если есть ключ вроде "GPS_ERROR"
        await message.answer("❌ Не удалось получить координаты. Попробуйте еще раз.")
        return

    # 2. Безопасное получение пользователя без затирания данных
    user = get_user(user_id)
    
    if not user:
        # Если пользователя вообще нет в базе, создаем базовый скелет
        user = {
            "id": user_id,
            "username": message.from_user.username or "unknown",
            "language": "ru",  # дефолтный язык, если /start не был вызван
            "lat": lat,
            "lon": lon
        }
    else:
        # Если пользователь уже существует, бережно обновляем ТОЛЬКО координаты
        user["lat"] = lat
        user["lon"] = lon
        
    # 3. Сохраняем обновленный профиль
    upsert_user(user_id, user)

    # 4. Отправляем ответ пользователю (ваш оригинальный рабочий блок)
    keyboard = get_user_keyboard(user_id)
    text = get_localized_text("GPS_SUCCESS", user_id)
    await message.answer(text, reply_markup=keyboard)



# ============================================================
# === ★★★ АСИНХРОННЫЙ МОДУЛЬ ПОГОДЫ ★★★
# ============================================================

async def safe_weather_request(url: str):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=5) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return "weather_api_error"
    except asyncio.TimeoutError:
        return "timeout"
    except Exception:
        return "generic_error"


@router.message(Command("weather"))
async def weather(message: Message):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    keyboard = get_user_keyboard(user_id)
    language = get_user_language(user_id)

    if not user or not user.get("lat") or not user.get("lon"):
        text = get_localized_text("WEATHER_ERROR", user_id)
        await message.answer(text, reply_markup=keyboard)
        return

    lat = user.get("lat")
    lon = user.get("lon")

    url = (
        f"https://api.openweathermap.org/data/2.5/weather"
        f"?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=metric&lang={language}"
    )

    weather_data = await safe_weather_request(url)

    if isinstance(weather_data, str):
        if language == "en":
            err_dict = get_localized_text("ERROR_MESSAGES", user_id) or {}
            err_msg = err_dict.get(weather_data, "⚠️ Weather data temporary unavailable.")
            await message.answer(err_msg, reply_markup=keyboard)
        else:
            ru_errors = {
                "timeout": "⏳ Сервер OpenWeather не отвечает.",
                "weather_api_error": "⚠ Ошибка запроса — возможно, неверные данные.",
                "generic_error": "⚠ Непредвиденная ошибка соединения."
            }
            await message.answer(ru_errors.get(weather_data), reply_markup=keyboard)
        return

    temp = weather_data["main"]["temp"]
    feels_like = weather_data["main"]["feels_like"]
    humidity = weather_data["main"]["humidity"]
    wind_speed = weather_data["wind"]["speed"]
    description = weather_data["weather"][0]["description"].capitalize()
    city_name = weather_data.get("name", "Your city")

    if language == "en":
        weather_message = (
            f"🌆 <b>{city_name}</b>\n"
            f"🌡 Temperature: {temp}°C (feels like {feels_like}°C)\n"
            f"☁ Weather: {description}\n"
            f"💧 Humidity: {humidity}%\n"
            f"💨 Wind: {wind_speed} m/s"
        )
    else:
        weather_message = (
            f"🌆 <b>{city_name}</b>\n"
            f"🌡 Температура: {temp}°C (ощущается как {feels_like}°C)\n"
            f"☁ Погода: {description}\n"
            f"💧 Влажность: {humidity}%\n"
            f"💨 Ветер: {wind_speed} м/с"
        )

    await message.answer(weather_message, parse_mode="HTML", reply_markup=keyboard)


# ============================================================
# === ★★★ АСИНХРОННЫЙ МОДУЛЬ SKY ★★★
# ============================================================

@router.message(F.text == but_weather)
async def weather_button_handler(message: Message):
    await weather(message)


@router.message(lambda message: message.text and message.text.startswith("🌆"))
async def weather_button_handler_en(message: Message):
    await weather(message)


@router.message(F.text == but_sky)
async def sky_button_handler(message: Message):
    await sky(message)


@router.message(
    lambda message: message.text
    and message.text.startswith("🌌")
    and "planets" in message.text.lower()
)
async def sky_button_handler_en(message: Message):
    await sky(message)


@router.message(Command("sky"))
async def sky(message: Message):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    keyboard = get_user_keyboard(user_id)
    language = get_user_language(user_id)

    weather_error_text = get_localized_text("WEATHER_ERROR", user_id)

    if not user or not user.get("lat") or not user.get("lon"):
        await message.answer(weather_error_text, reply_markup=keyboard)
        return

    lat = user.get("lat")
    lon = user.get("lon")

    def azimuth_to_direction(azimuth: float) -> str:
        if language == "en":
            directions_dict = get_localized_text("SKY_DIRECTIONS", user_id) or {}
            directions = [
                directions_dict.get("N", "N"), directions_dict.get("NE", "NE"),
                directions_dict.get("E", "E"), directions_dict.get("SE", "SE"),
                directions_dict.get("S", "S"), directions_dict.get("SW", "SW"),
                directions_dict.get("W", "W"), directions_dict.get("NW", "NW")
            ]
        else:
            directions = ["С", "СВ", "В", "ЮВ", "Ю", "ЮЗ", "З", "СЗ"]
        index = round(azimuth / 45) % 8
        return directions[index]

    def brightness_description(magnitude: float) -> str:
        if language == "en":
            if magnitude < 0: return "very bright"
            elif 0 <= magnitude <= 3: return "bright"
            elif 3 < magnitude <= 6: return "noticeable"
            else: return "dim, invisible"
        else:
            if magnitude < 0: return "очень ярко"
            elif 0 <= magnitude <= 3: return "ярко"
            elif 3 < magnitude <= 6: return "заметно"
            else: return "тускло, не видно"

    def pollution_text(value):
        if value < 0.25:
            return get_localized_text("POLLUTION_BEST", user_id) or best_p
        elif value < 1:
            return get_localized_text("POLLUTION_NORM", user_id) or norm_p
        elif value < 5:
            return get_localized_text("POLLUTION_MODERATE", user_id) or moderate_p
        elif value < 20:
            return get_localized_text("POLLUTION_BIG", user_id) or big_p
        else:
            return get_localized_text("POLLUTION_HUGE", user_id) or huge_p

    brightness = None
    try:
        with rasterio.open(pollution_path) as dataset:
            val = next(dataset.sample([(lon, lat)]))[0]
            brightness = float(val)
    except Exception as e:
        print(f"Ошибка чтения растра засветки: {e}")

    pollution_message = ""
    if brightness is not None:
        if language == "en":
            pollution_message = (
                f"\n\n💡 Light pollution level: {brightness:.2f} nW/cm²/sr\n"
                f"{pollution_text(brightness)}"
            )
        else:
            pollution_message = (
                f"\n\n💡 Уровень светового загрязнения: {brightness:.2f} нВт/см²/ср\n"
                f"{pollution_text(brightness)}"
            )

    url = f"https://api.visibleplanets.dev/v3?latitude={lat}&longitude={lon}&aboveHorizon=true"

    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, timeout=5) as response:
                if response.status != 200:
                    await message.answer(weather_error_text + pollution_message, reply_markup=keyboard)
                    return
                planets_data = await response.json()
        except Exception as e:
            print(f"Ошибка получения планет: {e}")
            await message.answer(weather_error_text + pollution_message, reply_markup=keyboard)
            return

    bodies = planets_data.get("data", [])

    if not bodies:
        no_pl_text = get_localized_text("NO_PL", user_id) or "No planets visible."
        await message.answer(no_pl_text + pollution_message, reply_markup=keyboard)
        return

    sun = next((body for body in bodies if body.get("name") == "Sun"), None)

    if sun and sun.get("altitude", 0) > 0:
        direction = azimuth_to_direction(sun["azimuth"])
        if language == "en":
            msg = (
                "☀ It is daytime now — stars are not visible.\n"
                f"The Sun is at an altitude of {sun['altitude']:.1f}°, direction: {direction}."
                + pollution_message
            )
        else:
            msg = (
                "☀ Сейчас день — звёзд не видно.\n"
                f"Солнце на высоте {sun['altitude']:.1f}°, направление: {direction}."
                + pollution_message
            )
        await message.answer(msg, reply_markup=keyboard)
        return

    now_pl_text = get_localized_text("NOW_PL", user_id) or "Visible objects right now:"
    msg = now_pl_text + "\n\n"

    planet_names_dict = get_localized_text("PLANET_NAMES", user_id) or {}
    const_names_dict = get_localized_text("CONSTELLATION_NAMES", user_id) or {}

    for body in bodies:
        if body.get("name") == "Sun":
            continue

        raw_name = body.get("name")
        raw_const = body.get("constellation")

        if language == "en":
            name = planet_names_dict.get(raw_name, raw_name)
            constellation = const_names_dict.get(raw_const, raw_const)
            naked_eye = "yes" if body.get("nakedEyeObject") else "no"
            dir_label, alt_label = "Direction", "altitude"
            vis_label, bright_label = "Visibility", "brightness"
            note_low = " (low, might be obstructed)"
            note_dim = " (too dim)"
        else:
            name = planet_translation.get(raw_name, raw_name)
            constellation = constellation_translation.get(raw_const, raw_const)
            naked_eye = "да" if body.get("nakedEyeObject") else "нет"
            dir_label, alt_label = "Направление", "высота"
            vis_label, bright_label = "Видимость", "яркость"
            note_low = " (низко, может быть не видно)"
            note_dim = " (слишком тускло)"

        altitude = body.get("altitude")
        azimuth = body.get("azimuth")
        magnitude = body.get("magnitude")

        direction = azimuth_to_direction(azimuth)
        brightness_s = brightness_description(magnitude)

        note = ""
        if altitude < 5:
            note = note_low
        elif magnitude > 6:
            note = note_dim

        if language == "en":
            msg += (
                f"• {name} (constellation: {constellation})\n"
                f"  {dir_label}: {direction}, {alt_label} {altitude:.1f}°{note}\n"
                f"  {vis_label}: {naked_eye}, {bright_label}: {brightness_s}\n\n"
            )
        else:
            msg += (
                f"• {name} (созвездие {constellation})\n"
                f"  {dir_label}: {direction}, {alt_label} {altitude:.1f}°{note}\n"
                f"  {vis_label}: {naked_eye}, {bright_label}: {brightness_s}\n\n"
            )

    msg += pollution_message
    await message.answer(msg, reply_markup=keyboard)


# === Интересные статьи/факты ===
@router.message(Command("interest_facts"))
async def interest_facts_handler(message: Message):
    user_id = str(message.from_user.id)
    language = get_user_language(user_id)
    
    if language == "en":
        en_facts = get_localized_text("SPACE_FACTS", user_id)
        if en_facts:
            await message.answer(f"{random.choice(en_facts)}")
            return
            
    if space_facts:
        await message.answer(f"{random.choice(space_facts)}")
    else:
        await message.answer("Факты временно недоступны 🌌")


async def send_learn_articles(message: Message):
    user_id = str(message.from_user.id)
    keyboard = get_user_keyboard(user_id)
    language = get_user_language(user_id)

    topics = get_localized_text("LEARN_TOPICS", user_id) or LEARN_TOPICS

    if not topics:
        msg = "No articles available yet 🌌" if language == "en" else "Пока нет доступных статей 🌌"
        await message.answer(msg, reply_markup=keyboard)
        return

    for topic in topics:
        title = topic.get("title", "Без названия")
        url = topic.get("url", "#")
        text = f"📖 <b>{title}</b>\n🔗 {url}"
        await message.answer(text, parse_mode="HTML", reply_markup=keyboard)


@router.message(Command("learn"))
async def learn_c(message: Message):
    await send_learn_articles(message)


@router.message(F.text == but_learn)
async def learn_button_handler(message: Message):
    await send_learn_articles(message)


@router.message(
    lambda message: message.text and "articles" in message.text.lower()
)
async def learn_button_handler_en(message: Message):
    await send_learn_articles(message)