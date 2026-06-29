import sqlite3
from aiogram import Bot, Dispatcher, executor, types

API_TOKEN = os.getenv("8976520207:AAFwgYepbXA5UdFFxlgbwvoZb95xmgIJHUA")  # ✅ FIXED
ADMIN_ID = 5582627293

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# ===== DATABASE =====
conn = sqlite3.connect("data.db")
cur = conn.cursor()

cur.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance REAL, hold REAL)")
cur.execute("CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY, user_id INTEGER, gmail TEXT, password TEXT, twofa TEXT, status TEXT)")
conn.commit()

# ===== START =====
@dp.message_handler(commands=['start'])
async def start(msg: types.Message):
    cur.execute("INSERT OR IGNORE INTO users VALUES (?,0,0.17)", (msg.from_user.id,))
    conn.commit()

    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("Register","My Account")
    kb.add("Balance","Help")

    await msg.answer("Welcome", reply_markup=kb)

# ===== REGISTER =====
@dp.message_handler(lambda m: m.text=="Register")
async def reg(msg):
    await msg.answer("Click Submit account")

@dp.message_handler(lambda m: m.text=="Submit account")
async def submit(msg):
    await msg.answer("Enter Gmail:")
    dp.register_message_handler(get_pass)

async def get_pass(msg):
    gmail = msg.text
    await msg.answer("Enter Password:")

    async def get_2fa(m):
        password = m.text
        await m.answer("Enter 2FA:")

        async def save(x):
            cur.execute("INSERT INTO accounts VALUES (NULL,?,?,?,?,?)",
                        (msg.from_user.id,gmail,password,x.text,"Pending"))
            conn.commit()

            await x.answer("Account submitted\nHold 0.17")

            # send admin
            cur.execute("SELECT id FROM accounts ORDER BY id DESC LIMIT 1")
            acc_id = cur.fetchone()[0]

            kb = types.InlineKeyboardMarkup()
            kb.add(
                types.InlineKeyboardButton("Approve",callback_data=f"a:{acc_id}"),
                types.InlineKeyboardButton("Reject",callback_data=f"r:{acc_id}")
            )

            await bot.send_message(ADMIN_ID,f"New Account\n{gmail}",reply_markup=kb)

        dp.register_message_handler(save)

    dp.register_message_handler(get_2fa)

# ===== MY ACCOUNT =====
@dp.message_handler(lambda m: m.text=="My Account")
async def my(msg):
    cur.execute("SELECT gmail,status FROM accounts WHERE user_id=?", (msg.from_user.id,))
    data = cur.fetchall()

    text=""
    for d in data:
        text+=f"{d[0]} - {d[1]}\n"

    await msg.answer(text if text else "No account")

# ===== BALANCE =====
@dp.message_handler(lambda m: m.text=="Balance")
async def bal(msg):
    cur.execute("SELECT balance,hold FROM users WHERE user_id=?", (msg.from_user.id,))
    b = cur.fetchone()

    await msg.answer(f"Total: {b[0]}\nHold: {b[1]}")

# ===== ADMIN =====
@dp.callback_query_handler(lambda c: True)
async def admin(call):
    if call.from_user.id != ADMIN_ID:
        return

    action,id = call.data.split(":")
    if action=="a":
        cur.execute("UPDATE accounts SET status='Approved' WHERE id=?", (id,))
    else:
        cur.execute("UPDATE accounts SET status='Rejected' WHERE id=?", (id,))
    conn.commit()

    await call.answer("Done")

# ===== RUN =====
executor.start_polling(dp)
