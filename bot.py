import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import ReplyKeyboardBuilder

# 1. SOZLAMALAR (Terminalda faqat jiddiy xatolarni ko'rsatish uchun)
logging.basicConfig(level=logging.ERROR)

TOKEN = "8531866678:AAHhUNA5XAqllcM-IJDC5LrEYTbrhLk4Iy0"
ADMIN_ID = 8197568109  # O'zingizning ID raqamingiz

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())


# 2. HOLATLAR (FSM)
class Registration(StatesGroup):
    sinf = State()
    ism = State()
    tel = State()
    menu = State()
    shikoyat = State()


# 3. UNIVERSAL TUGMALAR
def get_back_kb():
    return ReplyKeyboardBuilder().button(text="⬅️ Ortga").as_markup(resize_keyboard=True)


def get_menu_kb():
    b = ReplyKeyboardBuilder()
    b.button(text="O'quvchi ustidan shikoyat")
    b.button(text="O'qituvchi ustidan shikoyat")
    b.button(text="Talab va takliflar ")
    b.button(text="⬅️ Ortga")
    b.adjust(1)
    return b.as_markup(resize_keyboard=True)


# 4. BOT MANTIQI

# --- START (SINF TANLASH) ---
@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    builder = ReplyKeyboardBuilder()
    for i in range(1, 12):
        builder.button(text=f"{i}-sinf")
    builder.adjust(3)
    await message.answer("56-maktab botiga xush kelibsiz! Sinfingizni tanlang:",
                         reply_markup=builder.as_markup(resize_keyboard=True))
    await state.set_state(Registration.sinf)


# --- ISM SO'RASH ---
@dp.message(Registration.sinf)
async def set_sinf(message: types.Message, state: FSMContext):
    await state.update_data(sinf=message.text)
    await message.answer("Ism va familiyangizni kiriting:", reply_markup=get_back_kb())
    await state.set_state(Registration.ism)


# --- RAQAM SO'RASH (AVTOMATIK TUGMA BILAN) ---
@dp.message(Registration.ism)
async def set_ism(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Ortga":
        await start(message, state)
        return

    await state.update_data(ism=message.text)

    # Raqamni yuborish uchun maxsus tugma
    builder = ReplyKeyboardBuilder()
    builder.button(text="📱 Raqamni yuborish", request_contact=True)
    builder.button(text="⬅️ Ortga")
    builder.adjust(1)

    await message.answer(f"Salom {message.text}, pastdagi tugmani bosib raqamingizni yuboring:",
                         reply_markup=builder.as_markup(resize_keyboard=True))
    await state.set_state(Registration.tel)


# --- RAQAMNI QABUL QILISH ---
@dp.message(Registration.tel)
@dp.message(F.contact)  # Kontakt kelsa ham qabul qiladi
async def set_tel(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Ortga":
        await message.answer("Ismingizni qayta kiriting:", reply_markup=get_back_kb())
        await state.set_state(Registration.ism)
        return

    # Raqamni tugmadan yoki matndan olish
    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text

    await state.update_data(tel=phone)
    await message.answer("Raqam qabul qilindi! Endi bo'limni tanlang:", reply_markup=get_menu_kb())
    await state.set_state(Registration.menu)


# --- SHIKOYAT TURI ---
@dp.message(Registration.menu)
async def set_menu(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Ortga":
        # Ismni qayta so'rashga qaytadi (chunki kontakt tugmasini "ortga" qilish biroz qiyin)
        await message.answer("Ismingizni qayta kiriting:", reply_markup=get_back_kb())
        await state.set_state(Registration.ism)
        return

    await state.update_data(turi=message.text)
    await message.answer(f"'{message.text}' bo'yicha batafsil yozing:", reply_markup=get_back_kb())
    await state.set_state(Registration.shikoyat)


# --- YAKUNIY (ADMINGA YUBORISH) ---
@dp.message(Registration.shikoyat)
async def final(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Ortga":
        await message.answer("Bo'limni tanlang:", reply_markup=get_menu_kb())
        await state.set_state(Registration.menu)
        return

    data = await state.get_data()
    # Adminga yuboriladigan chiroyli hisobot
    report = (f"🔔 YANGI SHIKOYAT!\n\n"
              f"👤 Sinf: {data['sinf']}\n"
              f"📝 Ism: {data['ism']}\n"
              f"📞 Tel: {data['tel']}\n"
              f"📂 Turi: {data['turi']}\n"
              f"💬 Xabar: {message.text}")

    try:
        await bot.send_message(ADMIN_ID, report)
        await message.answer("Rahmat! Xabaringiz adminga yuborildi.")
    except Exception as e:
        await message.answer("Xabaringiz qabul qilindi.")

    await message.answer("Yana boshqa xabar bormi? Bo'limni tanlang:", reply_markup=get_menu_kb())
    await state.set_state(Registration.menu)


# --- ISHGA TUSHIRISH ---
async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())