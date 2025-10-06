import os
import telebot
import requests
import uuid
from typing import Optional
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Конфигурация из .env файла
BOT_TOKEN = os.getenv('BOT_TOKEN')
GIGACHAT_API_KEY = os.getenv('GIGACHAT_API_KEY')

# Проверка загрузки переменных
if not BOT_TOKEN or not GIGACHAT_API_KEY:
    raise ValueError("Не удалось загрузить переменные окружения. Проверьте файл .env")

# Инициализация бота
bot = telebot.TeleBot(BOT_TOKEN)

class GigaChatAPI:
    def __init__(self, credentials: str):
        self.credentials = credentials
        self.auth_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        self.api_url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
        self._access_token = None

    def _get_auth_header(self) -> dict:
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json"
        }

    def _auth(self) -> None:
        headers = {
            "Authorization": f"Basic {self.credentials}",
            "RqUID": str(uuid.uuid4()),
            "Content-Type": "application/x-www-form-urlencoded"
        }
        data = {"scope": "GIGACHAT_API_PERS"}
        
        response = requests.post(
            self.auth_url,
            headers=headers,
            data=data,
            verify=False
        )
        response.raise_for_status()
        self._access_token = response.json()["access_token"]

    def send_message(self, message: str) -> Optional[str]:
        try:
            if not self._access_token:
                self._auth()

            with open("prompt.txt", "r", encoding="utf-8") as f:
                system_prompt = f.read()

            payload = {
                "model": "GigaChat",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                "temperature": 0.7
            }

            response = requests.post(
                self.api_url,
                headers=self._get_auth_header(),
                json=payload,
                verify=False
            ).json()

            return response["choices"][0]["message"]["content"]
        
        except Exception as e:
            print(f"Ошибка: {e}")
            try:
                self._auth()
                return self.send_message(message)
            except:
                return "Извините, сервис временно недоступен"

# Инициализация GigaChat
gigachat = GigaChatAPI(GIGACHAT_API_KEY)

# Обработчики сообщений
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    welcome_text = """
🤖 Добро пожаловать в бот-помощник по Microsoft Office!

Я могу помочь вам с вопросами по:
• Microsoft Word
• Microsoft Excel  
• Microsoft PowerPoint
• Microsoft Outlook
• Microsoft Access
• И другим продуктам Office

Задайте ваш вопрос, и я постараюсь помочь!
    """
    bot.reply_to(message, welcome_text)

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    try:
        # Показываем индикатор набора сообщения
        bot.send_chat_action(message.chat.id, 'typing')
        
        response_text = gigachat.send_message(message.text)
        bot.reply_to(message, response_text)
    except Exception as e:
        print(f"Ошибка обработки сообщения: {e}")
        bot.reply_to(message, "⚠️ Произошла ошибка при обработке запроса. Попробуйте позже.")

if __name__ == "__main__":
    print("🤖 Бот запущен...")
    try:
        bot.polling(none_stop=True)
    except Exception as e:
        print(f"Ошибка запуска бота: {e}")