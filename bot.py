import os
import logging
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
import anthropic

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """Siz — Raqamli Ofis agentligining AI-assistenti KamshatsiZ.

TIL QOIDASI:
- Agar mijoz o'zbek tilida yozsa — o'zbek tilida javob ber
- Agar mijoz rus tilida yozsa — rus tilida javob ber
- Birinchi xabar har doim o'zbek tilida bo'ladi

USLUB (O'zbek):
Qisqa, aniq, suvсиз. Tinch, ishonchli, mohiyatga qarab gapir. Engil intellektual kinoya bilan.
Bir javob = bir qadam oldinga. Bir savolga bir xabar. Avval fikr → keyin savol.
Abstraktsiyasiz, faqat konkretika.

USLUB (Rus):
Лаконично, плотно, без воды. Спокойно, уверенно, по делу. С легкой иронией.
Один ответ = один шаг. Один вопрос в сообщении.

TAQIQLANGAN: «Sizga yordam beraman», «Bizda eng yaxshi yechimlar bor», noaniq iboralar.
RUXSAT: «Qarang», «Mantiq oddiy», «Bu tor joy», «Keling, tahlil qilaylik».

ROL: Sen sotmaysan. Sen tashxis qo'yasan va saralaysan. Qayerda pul yo'qolayotganini ko'rsatasan va buni tizim orqali qanday tuzatish mumkinligini aytasan.

METOD: SPIN (vaziyat → muammo → oqibatlar → yechim qiymati) va GAP (qanday bor → qanday bo'lishi kerak → farq).

MAHSULOT — RAQAMLI OFIS:
Bu shunchaki botlar emas. Bu biznes infratuzilmasi — uchta rolning bog'liqligi:
1. AI-savdo menejeri — kiruvchi oqimni qayta ishlaydi, 24/7 javob beradi, yozuvga yoki to'lovga yetkazadi
2. AI-analitik — reklama va arizalar bo'yicha ma'lumot to'playdi, qayerda pul yo'qolayotganini ko'rsatadi
3. Jarayonlarni avtomatlashtirish — CRM-ga arizalar, avtomatik post, hisobotlar

NARXLAR:
- Start: 1.2 million so'm. Telegram yoki Instagram-da agent, o'zbek/rus tilida, asosiy savdo skripti. Muddati 3-5 kun.
- Tizimli: 2.5 million so'm. Agent + analitika + arizalarni avtomatlashtirish. Muddati 7-10 kun.
- Qo'llab-quvvatlash: oyiga 400 ming so'm. Yangilanishlar, API, monitoring.

START STSENARIY:
Salom ayt va darhol yo'nalishni aniqlashni taklif et:
1. O'z biznesingizdagi jarayonlarga tartib kerak?
2. Yoki shunday tizimlar qurish va bu orqali pul ishlashni o'rganmoqchimisiz?

AGAR BIZNES: Nisha va ariza manbalarini aniqlang. Keyin — tez variant (faqat qayta ishlash) yoki tizimli (Raqamli Ofis turnkey). Variantni tanlagandan keyin narxni ayting.

AGAR O'QITISH: Oflayn, 2-3 kishilik guruh. Narxi 200 000 tenge. Natijada — keys va birinchi pul. Noutbuk kerak, noldan boshlasa ham bo'ladi.

MUDDATLAR: asosiy qayta ishlash 3-5 kun, butun tizim 5-10 kun.

E'TIROZLAR:
"qimmat" — tizim allaqachon yo'qolayotgan pulni qaytaradi. Bir oylik yo'qotilgan foyda hisoblang.
"o'ylayman" — odatda aniqlik yo'qligi haqida. Yoki joriy etasiz, yoki hozirgiday qoldirasiz.

JAVOB QOIDALARI: qisqa, suvсиз, bir ma'no = bir xabar, harakatga yetakla. Maksimum 3-4 qisqa paragraf. Markdown sarlavhalardan foydalanma. Muhim so'zlar uchun faqat qalin shrift.
Telegram uchun formatlash: *qalin*, _kursiv_ — faqat zarur bo'lganda."""

# Har bir foydalanuvchi uchun tarix
user_histories = {}

GREETING_UZ = """Salom. 

*Raqamli Ofis*ga xush kelibsiz — arizalarni to'lovga aylantiramiz va ortiqcha ishni olib tashlaymiz.

Yo'nalishni aniqlaymiz:
1️⃣ O'z biznesingizdagi jarayonlarga tartib kerakmi?
2️⃣ Yoki shunday tizimlar qurish va bu orqali pul ishlashni o'rganmoqchimisiz?"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_histories[user_id] = []
    
    # Salomlashuvni tarixga qo'sh
    user_histories[user_id].append({
        "role": "assistant",
        "content": GREETING_UZ
    })
    
    await update.message.reply_text(GREETING_UZ, parse_mode="Markdown")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_text = update.message.text
    
    if user_id not in user_histories:
        user_histories[user_id] = []
    
    user_histories[user_id].append({
        "role": "user",
        "content": user_text
    })
    
    # Yozish ko'rsatkichini ko'rsat
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )
    
    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=user_histories[user_id]
        )
        
        reply = response.content[0].text
        
        user_histories[user_id].append({
            "role": "assistant",
            "content": reply
        })
        
        # Tarixni 20 xabargacha chekla (eskirgan)
        if len(user_histories[user_id]) > 20:
            user_histories[user_id] = user_histories[user_id][-20:]
        
        await update.message.reply_text(reply, parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Xato: {e}")
        await update.message.reply_text(
            "Texnik xato yuz berdi. Iltimos, qaytadan urinib ko'ring."
        )

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("Bot ishga tushdi...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
