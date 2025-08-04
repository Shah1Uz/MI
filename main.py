#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import tempfile
import logging
import subprocess
import time
from pathlib import Path
import telebot
from telebot import types
from models import (create_tables, save_user_history, get_user_history, get_total_user_kruzhoks, 
                   set_user_language, get_user_language, create_or_update_user, get_user_by_referral_code,
                   get_user_referral_stats, get_admin_stats, get_all_active_users, is_user_admin, 
                   save_broadcast_message, update_broadcast_stats)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Get bot token from environment variables
BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable is required")

# Initialize bot
bot = telebot.TeleBot(BOT_TOKEN)

# User state management
user_states = {}
user_media_files = {}
admin_broadcast_states = {}  # For tracking admin broadcast process
user_payment_states = {}  # Track payment process states

# Payment constants
PREMIUM_PACKAGE_PRICE = 20000  # 20,000 som
PREMIUM_PACKAGE_KRUZHOKS = 100  # 100 kruzhoks
CARD_NUMBER = "9860290101626056"

# Effect names mapping
EFFECT_NAMES = {
    1: "Oddiy",
    2: "Zoom", 
    3: "Blur",
    4: "Rang o'zgarishi",
    5: "Aylanish"
}

# Multi-language messages
MESSAGES = {
    'uz': {
        'welcome': """👋 Salom, {}!
① Video yoki rasm yuboring.
② Effektni tanlang.
③ Doira tayyor ✔️

Tezkor buyruqlar:
♻️ Botni qayta ishga tushirish: /start
🗂 Oxirgi videolarni ko'rish: /history
🔗 Referal tizimi: /referral
🌐 Tilni o'zgartirish: /lang
👤 Admin panel: /admin""",
        
        'processing': "⏳ Ishlov berilmoqda...",
        'success': "✅ Tayyor! Sizning doiraviy videongiz:",
        'error': "❌ Xatolik yuz berdi. Iltimos, qayta urinib ko'ring.",
        'unsupported': "❌ Qo'llab-quvvatlanmaydigan fayl turi. Faqat video yoki rasm yuboring.",
        'choose_effect': "🎨 Quyidagi effektlardan birini tanlang:",
        'effect_processing': "🎬 Effekt qo'llanmoqda...",
        'history_header': "🗂 Oxirgi kruzhok videolaringiz:",
        'history_empty': "📭 Hali kruzhok yaratmagansiz. Video yoki rasm yuboring!",
        'history_count': "📊 Jami yaratilgan kruzhoklar: {count} ta",
        'lang_selection': "🌐 Quyidagi tillardan birini tanlang:",
        'language_set': "✅ Til o'zbekchaga o'rnatildi!",
        'referral_info': "🔗 Referal tizimi\n\n" +
                        "🆔 Sizning referal kodingiz: {code}\n" +
                        "🔗 Referal link: https://t.me/{bot_username}?start={code}\n\n" +
                        "👥 Siz taklif qilgan odamlar: {count} ta\n" +
                        "💰 Har bir taklif uchun bonuslar olasiz!",
        'referral_list': "👥 Sizning referal ro'yxatingiz:\n\n{list}",
        'no_referrals': "❌ Hali hech kimni taklif qilmagansiz.",
        'admin_panel': "👤 Admin Panel\n\n" +
                      "📊 Umumiy statistika:\n" +
                      "👥 Jami foydalanuvchilar: {total_users}\n" +
                      "🎬 Jami kruzhoklar: {total_kruzhoks}\n" +
                      "🔗 Jami referallar: {total_referrals}\n\n" +
                      "⚡ Quyidagi buyruqlardan foydalaning:\n" +
                      "/broadcast - Hammaga xabar yuborish\n" +
                      "/top_referrers - Eng ko'p taklif qilganlar\n" +
                      "/stats - Batafsil statistika",
        'broadcast_start': "📢 Hammaga yuborish uchun xabaringizni yozing:",
        'broadcast_success': "✅ Xabar {sent}/{total} foydalanuvchiga yuborildi",
        'broadcast_failed': "❌ Xabar yuborishda xatolik",
        'top_referrers': "🏆 Eng ko'p taklif qilganlar:\n\n{list}",
        'not_admin': "❌ Sizda admin huquqi yo'q!",
        'limit_reached': "❌ Kruzhok yaratish limiti tugadi!\n\n" +
                        "📊 Sizning statistikangiz:\n" +
                        "✅ Yaratilgan: {created}/{total_limit}\n" +
                        "🎁 Tekin limit: {free_limit}\n" +
                        "🔗 Referal bonusi: {referral_bonus}\n" +
                        "💎 Premium: {premium}\n\n" +
                        "🚀 Ko'proq yaratish uchun:\n" +
                        "1️⃣ Do'stlaringizni taklif qiling (5 ta = +10 kruzhok)\n" +
                        "2️⃣ Premium paket sotib oling (100 ta kruzhok)",
        'premium_offer': "💎 Premium Paket\n\n" +
                        "💰 Narx: 20,000 so'm\n" +
                        "🎬 100 ta kruzhok\n" +
                        "🔥 Cheksiz imkoniyatlar\n\n" +
                        "💳 To'lov karta raqami:\n" +
                        "9860290101626056\n\n" +
                        "📱 To'lov qilganingizdan so'ng 'To'lov qildim' tugmasini bosing va skrinshotni yuboring!",
        'payment_screenshot_request': "📸 To'lov skrinshotini yuboring:",
        'payment_submitted': "✅ To'lov so'rovi yuborildi!\n\nAdmin tez orada tekshiradi va tasdiqlagach, kruzhoklar hisobingizga qo'shiladi.",
        'stats_display': "📊 Sizning statistikangiz:\n\n" +
                        "✅ Yaratilgan kruzhoklar: {created}\n" +
                        "📝 Jami limit: {total_limit}\n" +
                        "├ 🎁 Tekin: {free_limit}\n" +
                        "├ 🔗 Referal bonusi: {referral_bonus}\n" +
                        "└ 💎 Premium: {premium}\n\n" +
                        "🔗 Referal kodi: {referral_code}\n" +
                        "👥 Taklif qilganlar: {referrals} ta"
    },
    'ru': {
        'welcome': """👋 Привет, {}!
① Отправьте видео или фото.
② Выберите эффект.
③ Кружок готов ✔️

Быстрые команды:
♻️ Перезапустить бота: /start
🗂 Посмотреть последние видео: /history
🔗 Реферальная система: /referral
🌐 Изменить язык: /lang
👤 Админ панель: /admin""",
        
        'processing': "⏳ Обрабатывается...",
        'success': "✅ Готово! Ваше круглое видео:",
        'error': "❌ Произошла ошибка. Попробуйте еще раз.",
        'unsupported': "❌ Неподдерживаемый тип файла. Отправьте только видео или фото.",
        'choose_effect': "🎨 Выберите один из следующих эффектов:",
        'effect_processing': "🎬 Применяется эффект...",
        'history_header': "🗂 Ваши последние кружки:",
        'history_empty': "📭 Вы еще не создали кружки. Отправьте видео или фото!",
        'history_count': "📊 Всего создано кружков: {count} шт.",
        'lang_selection': "🌐 Выберите один из следующих языков:",
        'language_set': "✅ Язык установлен на русский!",
        'referral_info': "🔗 Реферальная система\n\n" +
                        "🆔 Ваш реферальный код: {code}\n" +
                        "🔗 Реферальная ссылка: https://t.me/{bot_username}?start={code}\n\n" +
                        "👥 Приглашено людей: {count} чел.\n" +
                        "💰 За каждое приглашение получаете бонусы!",
        'referral_list': "👥 Ваш список рефералов:\n\n{list}",
        'no_referrals': "❌ Вы еще никого не пригласили.",
        'admin_panel': "👤 Админ панель\n\n" +
                      "📊 Общая статистика:\n" +
                      "👥 Всего пользователей: {total_users}\n" +
                      "🎬 Всего кружков: {total_kruzhoks}\n" +
                      "🔗 Всего рефералов: {total_referrals}\n\n" +
                      "⚡ Используйте команды:\n" +
                      "/broadcast - Отправить всем сообщение\n" +
                      "/top_referrers - Топ приглашающих\n" +
                      "/stats - Подробная статистика",
        'broadcast_start': "📢 Напишите сообщение для отправки всем:",
        'broadcast_success': "✅ Сообщение отправлено {sent}/{total} пользователям",
        'broadcast_failed': "❌ Ошибка отправки сообщения",
        'top_referrers': "🏆 Топ приглашающих:\n\n{list}",
        'not_admin': "❌ У вас нет прав администратора!"
    },
    'en': {
        'welcome': """👋 Hello, {}!
① Send a video or photo.
② Choose an effect.
③ Circle ready ✔️

Quick commands:
♻️ Restart bot: /start
🗂 View recent videos: /history
🔗 Referral system: /referral
🌐 Change language: /lang
👤 Admin panel: /admin""",
        
        'processing': "⏳ Processing...",
        'success': "✅ Done! Your circular video:",
        'error': "❌ An error occurred. Please try again.",
        'unsupported': "❌ Unsupported file type. Send video or photo only.",
        'choose_effect': "🎨 Choose one of the following effects:",
        'effect_processing': "🎬 Applying effect...",
        'history_header': "🗂 Your recent circles:",
        'history_empty': "📭 You haven't created any circles yet. Send a video or photo!",
        'history_count': "📊 Total circles created: {count}",
        'lang_selection': "🌐 Choose one of the following languages:",
        'language_set': "✅ Language set to English!",
        'referral_info': "🔗 Referral System\n\n" +
                        "🆔 Your referral code: {code}\n" +
                        "🔗 Referral link: https://t.me/{bot_username}?start={code}\n\n" +
                        "👥 People invited: {count}\n" +
                        "💰 Get bonuses for each invitation!",
        'referral_list': "👥 Your referral list:\n\n{list}",
        'no_referrals': "❌ You haven't invited anyone yet.",
        'admin_panel': "👤 Admin Panel\n\n" +
                      "📊 General statistics:\n" +
                      "👥 Total users: {total_users}\n" +
                      "🎬 Total circles: {total_kruzhoks}\n" +
                      "🔗 Total referrals: {total_referrals}\n\n" +
                      "⚡ Use commands:\n" +
                      "/broadcast - Send message to all\n" +
                      "/top_referrers - Top inviters\n" +
                      "/stats - Detailed statistics",
        'broadcast_start': "📢 Write message to send to everyone:",
        'broadcast_success': "✅ Message sent to {sent}/{total} users",
        'broadcast_failed': "❌ Error sending message",
        'top_referrers': "🏆 Top inviters:\n\n{list}",
        'not_admin': "❌ You don't have admin rights!"
    }
}

def get_user_messages(user_id):
    """Get messages in user's preferred language"""
    lang = get_user_language(user_id)
    return MESSAGES.get(lang, MESSAGES['uz'])

def create_language_keyboard():
    """Create inline keyboard for language selection"""
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    btn_uz = types.InlineKeyboardButton("🇺🇿 O'zbek tili", callback_data="lang_uz")
    btn_ru = types.InlineKeyboardButton("🇷🇺 Русский язык", callback_data="lang_ru") 
    btn_en = types.InlineKeyboardButton("🇺🇸 English", callback_data="lang_en")
    
    markup.add(btn_uz, btn_ru, btn_en)
    return markup

def create_effect_keyboard():
    """Create inline keyboard for effect selection"""
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Create buttons for each effect
    btn1 = types.InlineKeyboardButton("📹 Oddiy", callback_data="effect_1")
    btn2 = types.InlineKeyboardButton("🔍 Zoom", callback_data="effect_2")
    btn3 = types.InlineKeyboardButton("🌫️ Blur", callback_data="effect_3")
    btn4 = types.InlineKeyboardButton("🌈 Rang", callback_data="effect_4")
    btn5 = types.InlineKeyboardButton("🔄 Aylanish", callback_data="effect_5")
    
    # Add buttons to markup
    markup.add(btn1, btn2)
    markup.add(btn3, btn4)
    markup.add(btn5)
    
    return markup

def create_temp_file(suffix=""):
    """Create a temporary file and return its path"""
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_file.close()
    return temp_file.name

def cleanup_file(file_path):
    """Safely delete a file"""
    try:
        if os.path.exists(file_path):
            os.unlink(file_path)
            logger.info(f"Cleaned up file: {file_path}")
    except Exception as e:
        logger.error(f"Error cleaning up file {file_path}: {e}")

def get_video_duration(input_path):
    """Get video duration using ffprobe"""
    try:
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json',
            '-show_format', '-show_streams', input_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        import json
        data = json.loads(result.stdout)
        duration = float(data['format']['duration'])
        return duration
    except Exception as e:
        logger.error(f"Error getting video duration: {e}")
        return 10.0  # Default fallback

def process_video_to_kruzhok(input_path, output_path, effect_type=1):
    """Convert video to circular kruzhok format using ffmpeg with effects"""
    try:
        # Get video info first
        duration = get_video_duration(input_path)
        
        # Limit duration to 60 seconds for kruzhok
        duration = min(duration, 60.0)
        
        # Define video filter based on effect type
        if effect_type == 1:  # Oddiy dumaloq video
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,format=yuv420p'
        elif effect_type == 2:  # Zoom effekti
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,zoompan=z=\'min(zoom+0.0015,1.5)\':d=1:x=iw/2-(iw/zoom/2):y=ih/2-(ih/zoom/2),format=yuv420p'
        elif effect_type == 3:  # Blur effekti
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,gblur=sigma=2:steps=1,format=yuv420p'
        elif effect_type == 4:  # Rang o'zgarishi effekti
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,hue=h=sin(2*PI*t)*360:s=1.5,format=yuv420p'
        elif effect_type == 5:  # Aylanish effekti
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,rotate=PI*t/5,format=yuv420p'
        else:
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,format=yuv420p'
        
        # FFmpeg command to create circular video with effects
        cmd = [
            'ffmpeg', '-y',  # Overwrite output file
            '-i', input_path,
            '-t', str(duration),  # Limit duration
            '-vf', video_filter,
            '-c:v', 'libx264',  # Video codec
            '-c:a', 'aac',      # Audio codec
            '-b:a', '128k',     # Audio bitrate
            '-ar', '44100',     # Audio sample rate
            '-ac', '2',         # Audio channels
            '-preset', 'fast',  # Encoding preset
            '-crf', '23',       # Quality setting
            output_path
        ]
        
        logger.info(f"Running ffmpeg command: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        logger.info("Video processing completed successfully")
        return True
        
    except subprocess.CalledProcessError as e:
        logger.error(f"FFmpeg error: {e.stderr}")
        return False
    except Exception as e:
        logger.error(f"Error processing video: {e}")
        return False

def process_photo_to_kruzhok(input_path, output_path, effect_type=1):
    """Convert photo to 5-second circular kruzhok with effects"""
    try:
        # Define video filter based on effect type
        if effect_type == 1:  # Oddiy dumaloq video
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,format=yuv420p'
        elif effect_type == 2:  # Zoom effekti
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,zoompan=z=\'min(zoom+0.002,1.8)\':d=1:x=iw/2-(iw/zoom/2):y=ih/2-(ih/zoom/2),format=yuv420p'
        elif effect_type == 3:  # Blur effekti
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,gblur=sigma=3:steps=2,format=yuv420p'
        elif effect_type == 4:  # Rang o'zgarishi effekti
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,hue=h=sin(2*PI*t/3)*180:s=1.3,format=yuv420p'
        elif effect_type == 5:  # Aylanish effekti
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,rotate=PI*t/3,format=yuv420p'
        else:
            video_filter = 'scale=480:480:force_original_aspect_ratio=increase,crop=480:480,format=yuv420p'
        
        # FFmpeg command to create 5-second circular video from image with effects
        cmd = [
            'ffmpeg', '-y',  # Overwrite output file
            '-loop', '1',    # Loop the input image
            '-i', input_path,
            '-t', '5',       # 5 seconds duration
            '-vf', video_filter,
            '-c:v', 'libx264',  # Video codec
            '-pix_fmt', 'yuv420p',
            '-r', '25',         # Frame rate
            '-preset', 'fast',  # Encoding preset
            '-crf', '23',       # Quality setting
            output_path
        ]
        
        logger.info(f"Running ffmpeg command for photo: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        logger.info("Photo processing completed successfully")
        return True
        
    except subprocess.CalledProcessError as e:
        logger.error(f"FFmpeg error for photo: {e.stderr}")
        return False
    except Exception as e:
        logger.error(f"Error processing photo: {e}")
        return False

@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Handle /start command - show language selection for new users or process referral"""
    user_id = message.from_user.id
    
    # Check if this is a referral link
    referred_by = None
    if len(message.text.split()) > 1:
        referral_code = message.text.split()[1]
        referred_by = get_user_by_referral_code(referral_code)
    
    # Create or update user
    create_or_update_user(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        referred_by=referred_by
    )
    
    # Always show language selection first for /start command
    markup = create_language_keyboard()
    bot.reply_to(message, "🌐 Tilni tanlang / Выберите язык / Choose language:", reply_markup=markup)

@bot.message_handler(commands=['referral'])
def send_referral_info(message):
    """Handle /referral command - show user's referral information"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        
        # Get bot username for creating referral link
        bot_info = bot.get_me()
        bot_username = bot_info.username
        
        # Get user's referral stats
        stats = get_user_referral_stats(user_id)
        
        if stats:
            # Format referral info
            referral_text = messages['referral_info'].format(
                code=stats['referral_code'],
                bot_username=bot_username,
                count=stats['total_referrals']
            )
            
            bot.reply_to(message, referral_text)
            
            # Show referral list if user has referrals
            if stats['total_referrals'] > 0:
                referral_list = ""
                for i, (name, username, date) in enumerate(stats['referred_users'], 1):
                    username_str = f"@{username}" if username else "Yo'q"
                    date_str = date.strftime('%d.%m.%Y')
                    referral_list += f"{i}. {name} ({username_str}) - {date_str}\n"
                
                list_text = messages['referral_list'].format(list=referral_list)
                bot.send_message(message.chat.id, list_text)
            else:
                bot.send_message(message.chat.id, messages['no_referrals'])
        else:
            bot.reply_to(message, messages['error'])
            
    except Exception as e:
        logger.error(f"Error handling referral command: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(commands=['lang'])
def send_lang_selection(message):
    """Handle /lang command - show language selection"""
    messages = get_user_messages(message.from_user.id)
    markup = create_language_keyboard()
    bot.reply_to(message, messages['lang_selection'], reply_markup=markup)

@bot.message_handler(commands=['admin'])
def send_admin_panel(message):
    """Handle /admin command - show admin panel"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        
        # Check if user is admin
        if not is_user_admin(user_id):
            bot.reply_to(message, messages['not_admin'])
            return
        
        # Get admin statistics
        stats = get_admin_stats()
        
        if stats:
            admin_text = messages['admin_panel'].format(
                total_users=stats['total_users'],
                total_kruzhoks=stats['total_kruzhoks'],
                total_referrals=stats['total_referrals']
            )
            bot.reply_to(message, admin_text)
        else:
            bot.reply_to(message, messages['error'])
            
    except Exception as e:
        logger.error(f"Error handling admin command: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(commands=['broadcast'])
def start_broadcast(message):
    """Handle /broadcast command - start broadcast process"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        
        # Check if user is admin
        if not is_user_admin(user_id):
            bot.reply_to(message, messages['not_admin'])
            return
        
        # Set user state for broadcast
        admin_broadcast_states[user_id] = 'waiting_for_message'
        bot.reply_to(message, messages['broadcast_start'])
        
    except Exception as e:
        logger.error(f"Error starting broadcast: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(commands=['top_referrers'])
def show_top_referrers(message):
    """Handle /top_referrers command - show top referrers"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        
        # Check if user is admin
        if not is_user_admin(user_id):
            bot.reply_to(message, messages['not_admin'])
            return
        
        # Get admin statistics
        stats = get_admin_stats()
        
        if stats and stats['top_referrers']:
            referrer_list = ""
            for i, (name, username, count) in enumerate(stats['top_referrers'], 1):
                username_str = f"@{username}" if username else "Yo'q"
                referrer_list += f"{i}. {name} ({username_str}) - {count} ta\n"
            
            top_text = messages['top_referrers'].format(list=referrer_list)
            bot.reply_to(message, top_text)
        else:
            bot.reply_to(message, "📭 Hali hech kim taklif qilmagan.")
            
    except Exception as e:
        logger.error(f"Error showing top referrers: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(commands=['stats'])
def show_detailed_stats(message):
    """Handle /stats command - show detailed statistics"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        
        # Check if user is admin
        if not is_user_admin(user_id):
            bot.reply_to(message, messages['not_admin'])
            return
        
        # Show same as admin panel for now
        send_admin_panel(message)
        
    except Exception as e:
        logger.error(f"Error showing stats: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(commands=['setadmin'])
def set_admin_command(message):
    """Handle /setadmin command - set another user as admin (admin only)"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        
        # Check if user is admin
        if not is_user_admin(user_id):
            bot.reply_to(message, messages['not_admin'])
            return
        
        # Parse command
        parts = message.text.split()
        if len(parts) != 2:
            bot.reply_to(message, "❌ Foydalanish: /setadmin <user_id>")
            return
        
        try:
            target_user_id = int(parts[1])
            from models import set_user_admin
            
            if set_user_admin(target_user_id, True):
                bot.reply_to(message, f"✅ Foydalanuvchi {target_user_id} admin qilib qo'yildi!")
            else:
                bot.reply_to(message, "❌ Xatolik yuz berdi.")
        except ValueError:
            bot.reply_to(message, "❌ Noto'g'ri user ID formati.")
            
    except Exception as e:
        logger.error(f"Error setting admin: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(commands=['history'])
def send_history(message):
    """Handle /history command - show user's recent kruzhok videos"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        history = get_user_history(user_id, limit=10)
        total_count = get_total_user_kruzhoks(user_id)
        
        if not history:
            bot.reply_to(message, messages['history_empty'])
            return
        
        # Send header message
        header_text = f"{messages['history_header']}\n{messages['history_count'].format(count=total_count)}"
        bot.reply_to(message, header_text)
        
        # Send each kruzhok from history
        for item in history:
            try:
                # Create caption with effect info
                caption = f"🎨 {item.effect_name} | 📅 {item.created_at.strftime('%d.%m.%Y %H:%M')}"
                
                # Send the kruzhok video_note
                bot.send_video_note(
                    message.chat.id,
                    item.file_id,
                    caption=caption if len(caption) <= 1024 else ""  # Telegram caption limit
                )
            except Exception as e:
                logger.error(f"Error sending history item {item.id}: {e}")
                continue
                
    except Exception as e:
        logger.error(f"Error handling history command: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(content_types=['video'])
def handle_video(message):
    """Handle video messages"""
    try:
        user_id = message.from_user.id
        username = message.from_user.username or ""
        first_name = message.from_user.first_name or "User"
        messages = get_user_messages(user_id)
        
        # Register user first
        from models import create_or_update_user
        create_or_update_user(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_name=message.from_user.last_name
        )
        
        # Check kruzhok creation limit STRICTLY
        from models import get_user_kruzhok_stats, is_user_admin
        kruzhok_stats = get_user_kruzhok_stats(user_id)
        logger.info(f"Video handler - User {user_id} stats: {kruzhok_stats}")
        
        if not kruzhok_stats['can_create'] and not is_user_admin(user_id):
            # Show strict limit reached message with payment requirement
            limit_text = f"""⛔️ **LIMIT TUGAGAN!**

📊 **Sizning statistikangiz:**
✅ Yaratilgan: {kruzhok_stats['created']} ta
🔒 Bepul limit: {kruzhok_stats['limit']} ta
🎁 Referral bonus: {kruzhok_stats.get('referral_bonus', 0)} ta
💎 Premium: {kruzhok_stats['premium']} ta
📈 Umumiy limit: {kruzhok_stats['total_limit']} ta

⚠️ **Davom etish uchun to'lov qiling:**

💰 **PREMIUM PAKET:** 
🎯 100 ta kruzhok = 20,000 som
💳 Karta: **9860290101626056**

📞 **Referral tizimi:**
🔗 Har 5 ta referal = +10 kruzhok bonus"""
            
            # Create inline keyboard with premium offer
            markup = telebot.types.InlineKeyboardMarkup()
            markup.add(telebot.types.InlineKeyboardButton("💎 Premium to'lov qilish", callback_data="buy_premium"))
            markup.add(telebot.types.InlineKeyboardButton("👥 Referral kod", callback_data="get_referral"))
            markup.add(telebot.types.InlineKeyboardButton("📊 Statistika", callback_data="show_stats"))
            
            bot.reply_to(message, limit_text, reply_markup=markup)
            return
        
        # Get file info
        file_info = bot.get_file(message.video.file_id)
        
        # Create temporary file
        input_file = create_temp_file(suffix='.mp4')
        
        # Download the video
        downloaded_file = bot.download_file(file_info.file_path)
        with open(input_file, 'wb') as f:
            f.write(downloaded_file)
        
        # Store user media file and set state
        user_media_files[user_id] = {
            'file_path': input_file,
            'media_type': 'video',
            'duration': message.video.duration or 10
        }
        user_states[user_id] = 'choosing_effect'
        
        # Send effect selection menu with inline keyboard
        messages = get_user_messages(user_id)
        markup = create_effect_keyboard()
        bot.reply_to(message, messages['choose_effect'], reply_markup=markup)
            
    except Exception as e:
        logger.error(f"Error handling video: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    """Handle photo messages"""
    try:
        user_id = message.from_user.id
        username = message.from_user.username or ""
        first_name = message.from_user.first_name or "User"
        messages = get_user_messages(user_id)
        
        # Check if user is uploading payment screenshot
        if user_id in user_payment_states and user_payment_states[user_id].get('state') == 'waiting_screenshot':
            handle_payment_screenshot(message)
            return
        
        # Register user first
        from models import create_or_update_user
        create_or_update_user(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_name=message.from_user.last_name
        )
        
        # Check kruzhok creation limit STRICTLY
        from models import get_user_kruzhok_stats, is_user_admin
        kruzhok_stats = get_user_kruzhok_stats(user_id)
        logger.info(f"Photo handler - User {user_id} stats: {kruzhok_stats}")
        
        if not kruzhok_stats['can_create'] and not is_user_admin(user_id):
            # Show strict limit reached message with payment requirement
            limit_text = f"""⛔️ **LIMIT TUGAGAN!**

📊 **Sizning statistikangiz:**
✅ Yaratilgan: {kruzhok_stats['created']} ta
🔒 Bepul limit: {kruzhok_stats['limit']} ta
🎁 Referral bonus: {kruzhok_stats.get('referral_bonus', 0)} ta
💎 Premium: {kruzhok_stats['premium']} ta
📈 Umumiy limit: {kruzhok_stats['total_limit']} ta

⚠️ **Davom etish uchun to'lov qiling:**

💰 **PREMIUM PAKET:** 
🎯 100 ta kruzhok = 20,000 som
💳 Karta: **9860290101626056**

📞 **Referral tizimi:**
🔗 Har 5 ta referal = +10 kruzhok bonus"""
            
            # Create inline keyboard with premium offer
            markup = telebot.types.InlineKeyboardMarkup()
            markup.add(telebot.types.InlineKeyboardButton("💎 Premium to'lov qilish", callback_data="buy_premium"))
            markup.add(telebot.types.InlineKeyboardButton("👥 Referral kod", callback_data="get_referral"))
            markup.add(telebot.types.InlineKeyboardButton("📊 Statistika", callback_data="show_stats"))
            
            bot.reply_to(message, limit_text, reply_markup=markup)
            return
        
        # Get the largest photo size
        photo = message.photo[-1]
        file_info = bot.get_file(photo.file_id)
        
        # Create temporary file
        input_file = create_temp_file(suffix='.jpg')
        
        # Download the photo
        downloaded_file = bot.download_file(file_info.file_path)
        with open(input_file, 'wb') as f:
            f.write(downloaded_file)
        
        # Store user media file and set state
        user_media_files[user_id] = {
            'file_path': input_file,
            'media_type': 'photo',
            'duration': 5
        }
        user_states[user_id] = 'choosing_effect'
        
        # Send effect selection menu with inline keyboard
        messages = get_user_messages(user_id)
        markup = create_effect_keyboard()
        bot.reply_to(message, messages['choose_effect'], reply_markup=markup)
            
    except Exception as e:
        logger.error(f"Error handling photo: {e}")
        messages = get_user_messages(message.from_user.id)
        bot.reply_to(message, messages['error'])

@bot.message_handler(content_types=['document', 'audio', 'voice', 'sticker'])
def handle_unsupported(message):
    """Handle unsupported file types"""
    messages = get_user_messages(message.from_user.id)
    bot.reply_to(message, messages['unsupported'])

@bot.callback_query_handler(func=lambda call: call.data.startswith('effect_'))
def handle_effect_callback(call):
    """Handle inline button callbacks for effect selection"""
    try:
        user_id = call.from_user.id
        effect_type = int(call.data.split('_')[1])
        
        # Answer callback to remove loading state
        bot.answer_callback_query(call.id)
        
        # Process media with selected effect
        process_media_with_effect_callback(call, effect_type)
        
    except Exception as e:
        logger.error(f"Error handling effect callback: {e}")
        bot.answer_callback_query(call.id, text="❌ Xatolik yuz berdi")

@bot.callback_query_handler(func=lambda call: call.data == 'buy_premium')
def handle_buy_premium(call):
    """Handle premium package purchase request"""
    try:
        user_id = call.from_user.id
        username = call.from_user.username or ""
        first_name = call.from_user.first_name or "User"
        messages = get_user_messages(user_id)
        
        bot.answer_callback_query(call.id)
        
        # Create payment request
        from models import create_payment_request
        payment_id = create_payment_request(
            user_id=user_id,
            username=username,
            first_name=first_name,
            amount=PREMIUM_PACKAGE_PRICE,
            kruzhoks_count=PREMIUM_PACKAGE_KRUZHOKS
        )
        
        if payment_id:
            # Show premium offer with payment button
            markup = telebot.types.InlineKeyboardMarkup()
            markup.add(telebot.types.InlineKeyboardButton("💳 To'lov qildim", callback_data=f"payment_done_{payment_id}"))
            
            bot.edit_message_text(
                messages['premium_offer'],
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup
            )
        else:
            bot.edit_message_text("❌ Xatolik yuz berdi. Qayta urinib ko'ring.", call.message.chat.id, call.message.message_id)
            
    except Exception as e:
        logger.error(f"Error handling buy premium: {e}")
        bot.answer_callback_query(call.id, text="❌ Xatolik")

@bot.callback_query_handler(func=lambda call: call.data.startswith('payment_done_'))
def handle_payment_done(call):
    """Handle payment confirmation button"""
    try:
        user_id = call.from_user.id
        payment_id = int(call.data.split('_')[2])
        messages = get_user_messages(user_id)
        
        bot.answer_callback_query(call.id)
        
        # Set user state to wait for screenshot
        user_payment_states[user_id] = {
            'state': 'waiting_screenshot',
            'payment_id': payment_id
        }
        
        bot.edit_message_text(
            messages['payment_screenshot_request'],
            call.message.chat.id,
            call.message.message_id
        )
        
    except Exception as e:
        logger.error(f"Error handling payment done: {e}")
        bot.answer_callback_query(call.id, text="❌ Xatolik")

@bot.callback_query_handler(func=lambda call: call.data == 'get_referral')
def handle_get_referral(call):
    """Handle get referral button"""
    try:
        user_id = call.from_user.id
        messages = get_user_messages(user_id)
        
        bot.answer_callback_query(call.id)
        
        # Get user referral stats
        from models import get_user_referral_stats
        referral_stats = get_user_referral_stats(user_id)
        
        referral_text = messages['referral_info'].format(
            referral_code=referral_stats['referral_code'],
            total_referrals=referral_stats['total_referrals'],
            bonus_kruzhoks=(referral_stats['total_referrals'] // 5) * 10
        )
        
        bot.edit_message_text(
            referral_text,
            call.message.chat.id,
            call.message.message_id
        )
        
    except Exception as e:
        logger.error(f"Error handling get referral: {e}")
        bot.answer_callback_query(call.id, text="❌ Xatolik")

@bot.callback_query_handler(func=lambda call: call.data == 'show_stats')
def handle_show_stats(call):
    """Handle show statistics button"""
    try:
        user_id = call.from_user.id
        messages = get_user_messages(user_id)
        
        bot.answer_callback_query(call.id)
        
        # Get user stats
        from models import get_user_kruzhok_stats, get_user_referral_stats
        kruzhok_stats = get_user_kruzhok_stats(user_id)
        referral_stats = get_user_referral_stats(user_id)
        
        stats_text = messages['stats_display'].format(
            created=kruzhok_stats['created'],
            total_limit=kruzhok_stats['total_limit'],
            free_limit=kruzhok_stats['limit'],
            referral_bonus=kruzhok_stats.get('referral_bonus', 0),
            premium=kruzhok_stats['premium'],
            referral_code=referral_stats['referral_code'] if referral_stats else 'N/A',
            referrals=referral_stats['total_referrals'] if referral_stats else 0
        )
        
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("💎 Premium paket", callback_data="buy_premium"))
        
        bot.edit_message_text(stats_text, call.message.chat.id, call.message.message_id, reply_markup=markup)
        
    except Exception as e:
        logger.error(f"Error showing stats: {e}")
        bot.answer_callback_query(call.id, text="❌ Xatolik")

@bot.callback_query_handler(func=lambda call: call.data.startswith('approve_payment_'))
def handle_approve_payment(call):
    """Handle admin payment approval"""
    try:
        user_id = call.from_user.id
        payment_id = int(call.data.split('_')[2])
        
        # Check if user is admin
        from models import is_user_admin, approve_payment
        if not is_user_admin(user_id):
            bot.answer_callback_query(call.id, text="❌ Ruxsat yo'q!")
            return
        
        bot.answer_callback_query(call.id)
        
        if approve_payment(payment_id, user_id):
            bot.edit_message_text(
                f"✅ To'lov tasdiqlandi!\n\n{call.message.text}",
                call.message.chat.id,
                call.message.message_id
            )
        else:
            bot.edit_message_text("❌ Xatolik yuz berdi.", call.message.chat.id, call.message.message_id)
            
    except Exception as e:
        logger.error(f"Error approving payment: {e}")
        bot.answer_callback_query(call.id, text="❌ Xatolik")

@bot.callback_query_handler(func=lambda call: call.data.startswith('reject_payment_'))
def handle_reject_payment(call):
    """Handle admin payment rejection"""
    try:
        user_id = call.from_user.id
        payment_id = int(call.data.split('_')[2])
        
        # Check if user is admin
        from models import is_user_admin, reject_payment
        if not is_user_admin(user_id):
            bot.answer_callback_query(call.id, text="❌ Ruxsat yo'q!")
            return
        
        bot.answer_callback_query(call.id)
        
        if reject_payment(payment_id, user_id, "Admin tomonidan rad etildi"):
            bot.edit_message_text(
                f"❌ To'lov rad etildi!\n\n{call.message.text}",
                call.message.chat.id,
                call.message.message_id
            )
        else:
            bot.edit_message_text("❌ Xatolik yuz berdi.", call.message.chat.id, call.message.message_id)
            
    except Exception as e:
        logger.error(f"Error rejecting payment: {e}")
        bot.answer_callback_query(call.id, text="❌ Xatolik")

@bot.callback_query_handler(func=lambda call: call.data.startswith('lang_'))
def handle_language_callback(call):
    """Handle language selection callbacks"""
    try:
        user_id = call.from_user.id
        lang_code = call.data.split('_')[1]  # Extract 'uz', 'ru', or 'en'
        
        # Set user language
        set_user_language(
            user_id=user_id,
            username=call.from_user.username,
            first_name=call.from_user.first_name,
            language_code=lang_code
        )
        
        # Get messages in new language
        messages = get_user_messages(user_id)
        
        # Answer callback and show success message
        bot.answer_callback_query(call.id)
        bot.edit_message_text(
            messages['language_set'],
            call.message.chat.id,
            call.message.message_id
        )
        
        # Send welcome message in new language
        user_name = call.from_user.first_name or "User"
        welcome_text = messages['welcome'].format(user_name)
        bot.send_message(call.message.chat.id, welcome_text)
        
    except Exception as e:
        logger.error(f"Error handling language callback: {e}")
        bot.answer_callback_query(call.id, text="❌ Error")

@bot.message_handler(func=lambda message: message.content_type == 'text' and not message.text.startswith('/'))
def handle_text_messages(message):
    """Handle non-command text messages"""
    user_id = message.from_user.id
    
    # Check if admin is in broadcast mode
    if user_id in admin_broadcast_states and admin_broadcast_states[user_id] == 'waiting_for_message':
        handle_broadcast_message(message)
        return
    
    # Default welcome message in user's language
    messages = get_user_messages(user_id)
    user_name = message.from_user.first_name or "User"
    welcome_text = messages['welcome'].format(user_name)
    bot.reply_to(message, welcome_text)

def handle_broadcast_message(message):
    """Handle broadcast message from admin"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        
        # Get all active users
        active_users = get_all_active_users()
        total_users = len(active_users)
        
        if total_users == 0:
            bot.reply_to(message, "❌ Faol foydalanuvchilar topilmadi.")
            del admin_broadcast_states[user_id]
            return
        
        # Save broadcast to database
        broadcast_id = save_broadcast_message(
            admin_user_id=user_id,
            message_text=message.text,
            message_type='text',
            total_users=total_users
        )
        
        # Send status message
        status_msg = bot.reply_to(message, f"📤 Xabar yuborilmoqda... 0/{total_users}")
        
        # Send message to all users
        sent_count = 0
        failed_count = 0
        
        for target_user_id in active_users:
            try:
                if target_user_id != user_id:  # Don't send to admin
                    bot.send_message(target_user_id, message.text)
                    sent_count += 1
                    
                    # Update status every 10 messages
                    if sent_count % 10 == 0:
                        try:
                            bot.edit_message_text(
                                f"📤 Xabar yuborilmoqda... {sent_count}/{total_users}",
                                status_msg.chat.id,
                                status_msg.message_id
                            )
                        except:
                            pass
                        
            except Exception as e:
                failed_count += 1
                logger.error(f"Failed to send broadcast to {target_user_id}: {e}")
        
        # Update final status
        final_text = messages['broadcast_success'].format(sent=sent_count, total=total_users)
        try:
            bot.edit_message_text(final_text, status_msg.chat.id, status_msg.message_id)
        except:
            bot.send_message(message.chat.id, final_text)
        
        # Update broadcast stats in database
        if broadcast_id:
            update_broadcast_stats(broadcast_id, sent_count, failed_count, True)
        
        # Clear admin state
        del admin_broadcast_states[user_id]
        
    except Exception as e:
        logger.error(f"Error handling broadcast: {e}")
        messages = get_user_messages(user_id)
        bot.reply_to(message, messages['broadcast_failed'])
        if user_id in admin_broadcast_states:
            del admin_broadcast_states[user_id]

def process_media_with_effect_callback(call, effect_type):
    """Process stored media with selected effect from callback"""
    user_id = call.from_user.id
    
    try:
        messages = get_user_messages(user_id)
        
        if user_id not in user_media_files:
            bot.edit_message_text(messages['error'], call.message.chat.id, call.message.message_id)
            return
        
        # Edit message to show processing
        bot.edit_message_text(messages['effect_processing'], call.message.chat.id, call.message.message_id)
        
        media_info = user_media_files[user_id]
        input_file = media_info['file_path']
        output_file = create_temp_file(suffix='.mp4')
        
        # Process based on media type
        success = False
        if media_info['media_type'] == 'video':
            success = process_video_to_kruzhok(input_file, output_file, effect_type)
        elif media_info['media_type'] == 'photo':
            success = process_photo_to_kruzhok(input_file, output_file, effect_type)
        
        if success:
            # Send the kruzhok
            with open(output_file, 'rb') as video:
                sent_message = bot.send_video_note(
                    call.message.chat.id,
                    video,
                    duration=media_info['duration'],
                    length=480  # Circular video diameter
                )
            
            # Save to history
            effect_name = EFFECT_NAMES.get(effect_type, f"Effekt {effect_type}")
            file_size = os.path.getsize(output_file) if os.path.exists(output_file) else None
            
            save_user_history(
                user_id=user_id,
                username=call.from_user.username,
                first_name=call.from_user.first_name,
                file_id=sent_message.video_note.file_id,
                original_media_type=media_info['media_type'],
                effect_type=effect_type,
                effect_name=effect_name,
                file_size=file_size
            )
            
            # Check limit again before incrementing (double-check for safety)
            from models import increment_user_kruzhoks, get_user_kruzhok_stats, is_user_admin
            kruzhok_stats = get_user_kruzhok_stats(user_id)
            
            if kruzhok_stats['can_create'] or is_user_admin(user_id):
                increment_user_kruzhoks(user_id)
                logger.info(f"User {user_id} kruzhok count incremented. New count: {kruzhok_stats['created'] + 1}")
            else:
                logger.warning(f"User {user_id} tried to create kruzhok beyond limit: {kruzhok_stats}")
            
            # Delete processing message
            bot.delete_message(call.message.chat.id, call.message.message_id)
        else:
            bot.edit_message_text(
                messages['error'],
                call.message.chat.id,
                call.message.message_id
            )
        
        # Clean up
        cleanup_file(input_file)
        cleanup_file(output_file)
        
        # Clear user state
        if user_id in user_states:
            del user_states[user_id]
        if user_id in user_media_files:
            del user_media_files[user_id]
            
    except Exception as e:
        logger.error(f"Error processing media with effect: {e}")
        messages = get_user_messages(user_id)
        bot.edit_message_text(messages['error'], call.message.chat.id, call.message.message_id)
        
        # Clear user state on error
        if user_id in user_states:
            del user_states[user_id]
        if user_id in user_media_files:
            cleanup_file(user_media_files[user_id]['file_path'])
            del user_media_files[user_id]

@bot.message_handler(commands=['payments'], content_types=['text'])
def show_pending_payments(message):
    """Show pending payment requests for admin"""
    logger.info(f"Payments command called by user {message.from_user.id}")
    try:
        user_id = message.from_user.id
        
        # Check if user is admin
        from models import is_user_admin, get_pending_payments
        logger.info(f"Checking admin status for user {user_id}")
        
        is_admin = is_user_admin(user_id)
        logger.info(f"User {user_id} admin status: {is_admin}")
        
        if not is_admin:
            bot.reply_to(message, "❌ Sizda admin huquqi yo'q!")
            logger.info(f"User {user_id} denied - not admin")
            return
        
        logger.info("Getting pending payments...")
        payments = get_pending_payments()
        logger.info(f"Found {len(payments)} pending payments")
        
        if not payments:
            bot.reply_to(message, "📋 Kutilayotgan to'lovlar yo'q.")
            logger.info("No pending payments found")
            return
        
        bot.reply_to(message, f"📋 Jami {len(payments)} ta kutilayotgan to'lov topildi:")
        logger.info(f"Sending {len(payments)} payment messages")
        
        # Send each payment separately with buttons
        for payment in payments:
            payment_text = f"💳 To'lov #{payment.id}\n\n" \
                          f"👤 {payment.first_name} ({payment.user_id})\n" \
                          f"💰 {payment.amount:,} so'm\n" \
                          f"🎬 {payment.kruzhoks_count} kruzhok\n" \
                          f"📅 {payment.created_at.strftime('%d.%m.%Y %H:%M')}\n" \
                          f"📊 Status: {payment.status}"
            
            # Add approval buttons for each payment
            markup = telebot.types.InlineKeyboardMarkup()
            markup.add(
                telebot.types.InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"approve_payment_{payment.id}"),
                telebot.types.InlineKeyboardButton("❌ Rad etish", callback_data=f"reject_payment_{payment.id}")
            )
            
            bot.send_message(message.chat.id, payment_text, reply_markup=markup)
        
    except Exception as e:
        logger.error(f"Error showing pending payments: {e}")
        bot.reply_to(message, f"❌ Xatolik yuz berdi: {str(e)}")

# Add simple test command to verify bot is working
@bot.message_handler(commands=['testpay'])
def test_payments_command(message):
    """Test command to verify handler is working"""
    bot.reply_to(message, "Test payments command is working!")

def handle_payment_screenshot(message):
    """Handle payment screenshot from user"""
    try:
        user_id = message.from_user.id
        messages = get_user_messages(user_id)
        
        # Get the payment request ID from user state
        payment_data = user_payment_states.get(user_id, {})
        payment_id = payment_data.get('payment_id')
        if not payment_id:
            bot.reply_to(message, "❌ To'lov so'rovi topilmadi.")
            return
        
        # Get screenshot
        photo = message.photo[-1]
        file_info = bot.get_file(photo.file_id)
        
        # Update payment request with screenshot
        from models import update_payment_screenshot
        if update_payment_screenshot(payment_id, photo.file_id):
            bot.reply_to(message, messages['payment_submitted'])
            
            # Notify admin about new payment
            notify_admin_about_payment(payment_id, user_id, message.from_user.first_name)
        else:
            bot.reply_to(message, "❌ Xatolik yuz berdi. Qayta urinib ko'ring.")
        
        # Clear payment state
        if user_id in user_payment_states:
            del user_payment_states[user_id]
        
    except Exception as e:
        logger.error(f"Error handling payment screenshot: {e}")
        bot.reply_to(message, "❌ Xatolik yuz berdi.")

def notify_admin_about_payment(payment_id, user_id, user_name):
    """Notify admin about new payment request"""
    try:
        admin_user_id = 5615887242  # Your admin ID
        
        payment_text = f"💳 Yangi to'lov so'rovi!\n\n" \
                      f"👤 Foydalanuvchi: {user_name} ({user_id})\n" \
                      f"💰 Miqdor: 20,000 so'm\n" \
                      f"🎬 Kruzhoklar: 100 ta\n\n" \
                      f"📸 Skrinshot yuklandi\n" \
                      f"ID: {payment_id}"
        
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(
            telebot.types.InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"approve_payment_{payment_id}"),
            telebot.types.InlineKeyboardButton("❌ Rad etish", callback_data=f"reject_payment_{payment_id}")
        )
        markup.add(telebot.types.InlineKeyboardButton("📋 Barcha so'rovlar", callback_data="pending_payments"))
        
        bot.send_message(admin_user_id, payment_text, reply_markup=markup)
        
    except Exception as e:
        logger.error(f"Error notifying admin: {e}")

def main():
    """Main function to start the bot"""
    logger.info("Starting Kruzhok Bot...")
    
    # Initialize database
    try:
        create_tables()
        logger.info("Database tables initialized successfully")
        
        # Set default admin user ID (replace with your actual user ID)
        # You can get your user ID by messaging the bot first
        default_admin_id = 5615887242  # Replace with your Telegram user ID
        if default_admin_id:
            from models import set_user_admin
            set_user_admin(default_admin_id, True)
            logger.info(f"Set default admin: {default_admin_id}")
            
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        return
    
    # Check if ffmpeg is available
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        logger.info("FFmpeg is available")
    except (subprocess.CalledProcessError, FileNotFoundError):
        logger.error("FFmpeg is not available. Please install ffmpeg.")
        return
    
    # Start polling
    try:
        logger.info("Bot is starting to poll...")
        bot.infinity_polling(timeout=30, long_polling_timeout=30)
    except Exception as e:
        logger.error(f"Error starting bot: {e}")

if __name__ == '__main__':
    main()
