import asyncio
import base64
import csv
import html
from io import BytesIO, StringIO
import json
import logging
import os
import random
import re
import time
from urllib.parse import quote

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.utils.token import validate_token
import aiohttp
from aiohttp import web
import aiosqlite
import qrcode

# =========================================================================
# 📚 SAVOLLARNI savollar.py DAN O'QISH (AGAR TOPILMASA ZAXIRADAN OLADI)
# =========================================================================
try:
    import savollar
except ImportError:
    savollar = None

DEFAULT_ADABIYOT_EASY = [
    (
        "5-sinf Adabiyot: «O'tkan kunlar» romanining muallifi kim?",
        "Abdulla Qodiriy",
        "Cho'lpon",
        "Oybek",
        "G'afur G'ulom",
    ),
    (
        "6-sinf Adabiyot: «Shum bola» qissasini kim yozgan?",
        "G'afur G'ulom",
        "Abdulla Qahhor",
        "Said Ahmad",
        "O'tkir Hoshimov",
    ),
    (
        "5-sinf Adabiyot: «Sariq devni minib» asari muallifi kim?",
        "Xudoyberdi To'xtaboyev",
        "Pirimqul Qodirov",
        "Odil Yoqubov",
        "Mirmuhsin",
    ),
    (
        "9-sinf Adabiyot: Alisher Navoiyning «Xamsa» asari nechta dostondan iborat?",
        "5 ta",
        "4 ta",
        "6 ta",
        "3 ta",
    ),
    (
        "7-sinf Adabiyot: «Dunyoning ishlari» asari muallifi kim?",
        "O'tkir Hoshimov",
        "Said Ahmad",
        "Asqad Muxtor",
        "Erkin Vohidov",
    ),
    (
        "8-sinf Adabiyot: «Yulduzli tunlar» romani kim haqida yozilgan?",
        "Zahiriddin Muhammad Bobur",
        "Amir Temur",
        "Mirzo Ulug'bek",
        "Alisher Navoiy",
    ),
    (
        "7-sinf Adabiyot: «O'zbegim» qasidasi muallifi kim?",
        "Erkin Vohidov",
        "Abdulla Oripov",
        "Usmon Nosir",
        "Hamid Olimjon",
    ),
    (
        "6-sinf Adabiyot: «O'g'ri» va «Bemor» hikoyalari muallifi kim?",
        "Abdulla Qahhor",
        "G'afur G'ulom",
        "Oybek",
        "Cho'lpon",
    ),
]
DEFAULT_ADABIYOT_HARD = [
    (
        "«Kecha va kunduz» romanining birinchi qismi qanday nomlanadi?",
        "Bahor",
        "Yoz",
        "Kuz",
        "Qish",
    ),
    (
        "Alisher Navoiyning «Lison ut-tayr» dostonida qushlar yetakchisi qaysi qush?",
        "Hudhud",
        "Semurg'",
        "Bulbul",
        "Burgut",
    ),
    (
        "Odil Yoqubovning «Ulug'bek xazinasi» romanida Ulug'bekning sodiq shogirdi kim?",
        "Ali Qushchi",
        "Qozizoda Rumiy",
        "G'iyosiddin Jamshid",
        "Mavlono Muhiddin",
    ),
    (
        "O'tkir Hoshimovning «Ikki eshik orasi» romanida Qora ammaning asl ismi nima?",
        "Robiya",
        "Ra'no",
        "Zebi",
        "Kumush",
    ),
    (
        "Cho'lponning «Kecha va kunduz» romanida Razzoq so'fining qizi kim?",
        "Zebi",
        "Maryam",
        "Xadicha",
        "Kumush",
    ),
]
DEFAULT_TARIX_EASY = [
    (
        "7-sinf Tarix: Amir Temur qaysi yilda tavallud topgan?",
        "1336-yil",
        "1441-yil",
        "1483-yil",
        "1394-yil",
    ),
    (
        "11-sinf Tarix: O'zbekiston Respublikasi qachon mustaqillikka erishgan?",
        "1991-yil",
        "1990-yil",
        "1992-yil",
        "1989-yil",
    ),
    (
        "8-sinf Tarix: Amir Temur davlatining poytaxti qaysi shahar bo'lgan?",
        "Samarqand",
        "Buxoro",
        "Toshkent",
        "Xiva",
    ),
    (
        "6-sinf Tarix: Qadimgi Misr podsholari nima deb atalgan?",
        "Fir'avn",
        "Imperator",
        "Sulton",
        "Xon",
    ),
    (
        "8-sinf Tarix: Mirzo Ulug'bek rasadxonasi qaysi shaharda qurilgan?",
        "Samarqand",
        "Buxoro",
        "Shahrisabz",
        "Hirot",
    ),
]
DEFAULT_TARIX_HARD = [
    (
        "Amir Temur va Boyazid Yildirim o'rtasidagi Anqara jangi qachon bo'lib o'tgan?",
        "1402-yil 20-iyul",
        "1395-yil 15-aprel",
        "1365-yil 22-may",
        "1405-yil 18-fevral",
    ),
    (
        "Ilyosxo'ja va Amir Temur o'rtasidagi «Loy jangi» qachon bo'lgan?",
        "1365-yil 22-may",
        "1370-yil 10-aprel",
        "1360-yil 15-mart",
        "1388-yil 12-iyun",
    ),
    (
        "Jaloliddin Manguberdi mo'g'ullar ustidan g'alaba qozongan Parvon jangi qaysi yilda bo'lgan?",
        "1221-yil",
        "1219-yil",
        "1225-yil",
        "1231-yil",
    ),
    (
        "O'zbekiston Respublikasi BMTga qachon a'zo bo'lgan?",
        "1992-yil 2-mart",
        "1991-yil 18-noyabr",
        "1992-yil 8-dekabr",
        "1993-yil 10-yanvar",
    ),
]
DEFAULT_BIOLOGIYA_EASY = [
    (
        "6-sinf Botanika: O'simliklarda fotosintez jarayoni qaysi qismda boradi?",
        "Bargda (Xloroplastda)",
        "Ildizda",
        "Po'stloqda",
        "Urug'da",
    ),
    (
        "8-sinf Biologiya: Inson tanasidagi eng katta organ qaysi?",
        "Teri",
        "Yurak",
        "O'pka",
        "Buyrak",
    ),
    (
        "8-sinf Biologiya: Inson yuragi nechta kameradan iborat?",
        "4 ta",
        "2 ta",
        "3 ta",
        "5 ta",
    ),
    (
        "8-sinf Biologiya: Voyaga yetgan inson skeletida nechta suyak bo'ladi?",
        "206 ta",
        "150 ta",
        "300 ta",
        "256 ta",
    ),
]
DEFAULT_BIOLOGIYA_HARD = [
    (
        "Hujayrada oqsil biosintezi qaysi organoidda amalga oshadi?",
        "Ribosoma",
        "Lizosoma",
        "Golji majmuasi",
        "Mitoxondriya",
    ),
    (
        "Hujayraning «energiya stansiyasi» (ATF sintezlovchi) qaysi organoid?",
        "Mitoxondriya",
        "Ribosoma",
        "Endoplazmatik to'r",
        "Sentrosoma",
    ),
    (
        "Odamning somatik (tana) hujayralarida nechta xromosoma bo'ladi?",
        "46 ta (23 juft)",
        "23 ta",
        "48 ta (24 juft)",
        "44 ta (22 juft)",
    ),
]
DEFAULT_ONA_TILI_EASY = [
    (
        "5-sinf Ona tili: «Kim? Nima? Qayer?» so'roqlariga javob bo'luvchi so'z turkumi qaysi?",
        "Ot",
        "Sifat",
        "Fe'l",
        "Son",
    ),
    (
        "5-sinf Ona tili: Ma'nosi bir-biriga qarama-qarshi bo'lgan so'zlar nima deyiladi?",
        "Antonimlar",
        "Sinonimlar",
        "Omonimlar",
        "Paronimlar",
    ),
    (
        "5-sinf Ona tili: O'zbek tiliga Davlat tili maqomi qachon berilgan?",
        "1989-yil 21-oktabr",
        "1991-yil 1-sentabr",
        "1992-yil 8-dekabr",
        "1995-yil 24-avgust",
    ),
    (
        "8-sinf Ona tili: Gapning eng asosiy bosh bo'laklari qaysilar?",
        "Ega va kesim",
        "Hol va to'ldiruvchi",
        "Aniqlovchi va hol",
        "To'ldiruvchi va ega",
    ),
]
DEFAULT_ONA_TILI_HARD = [
    (
        "Qaysi qatordagi so'z imlo qoidalariga ko'ra to'g'ri yozilgan?",
        "Taassurot",
        "Tassurot",
        "Taasurot",
        "Tasurot",
    ),
    (
        "Talaffuzi yaqin, ammo ma'nosi va yozilishi farq qiluvchi so'zlar (asr - asir) nima deyiladi?",
        "Paronimlar",
        "Omonimlar",
        "Sinonimlar",
        "Arxaizmlar",
    ),
    (
        "«O'qigan bola» birikmasidagi «o'qigan» so'zi fe'lning qaysi vazifa shakliga kiradi?",
        "Sifatdosh",
        "Ravishdosh",
        "Harakat nomi",
        "Sof fe'l",
    ),
]
DEFAULT_HUQUQ_EASY = [
    (
        "8-sinf Huquq: O'zbekiston Respublikasining Konstitutsiyasi kuni qachon nishonlanadi?",
        "8-dekabr",
        "1-sentabr",
        "21-oktabr",
        "18-noyabr",
    ),
    (
        "9-sinf Huquq: O'zbekistonda fuqarolar necha yoshdan saylash huquqiga ega bo'ladilar?",
        "18 yoshdan",
        "16 yoshdan",
        "21 yoshdan",
        "25 yoshdan",
    ),
    (
        "8-sinf Huquq: O'zbekistonda davlat hokimiyatining yagona manbai kim?",
        "Xalq",
        "Vazirlar Mahkamasi",
        "Oliy sud",
        "Hokimliklar",
    ),
    (
        "9-sinf Huquq: O'zbekiston Respublikasida qonun chiqaruvchi oliy organ qaysi?",
        "Oliy Majlis",
        "Vazirlar Mahkamasi",
        "Oliy sud",
        "Adliya vazirligi",
    ),
]
DEFAULT_HUQUQ_HARD = [
    (
        "Yangi tahrirdagi O'zbekiston Respublikasi Konstitutsiyasi nechta bo'lim, bob va moddadan iborat?",
        "6 bo'lim, 27 bob, 155 modda",
        "6 bo'lim, 26 bob, 128 modda",
        "5 bo'lim, 25 bob, 150 modda",
        "7 bo'lim, 28 bob, 160 modda",
    ),
    (
        "Yangi tahrirdagi O'zbekiston Konstitutsiyasi umumxalq referendumida qachon qabul qilindi?",
        "2023-yil 30-aprel",
        "2022-yil 8-dekabr",
        "2023-yil 1-may",
        "2024-yil 1-yanvar",
    ),
    (
        "O'zbekiston Respublikasi Prezidenti necha yil muddatga saylanadi?",
        "7 yil",
        "5 yil",
        "4 yil",
        "6 yil",
    ),
    (
        "Jinoyat kodeksiga ko'ra, umumiy jinoiy javobgarlik necha yoshdan boshlanadi (og'ir jinoyatlardan tashqari)?",
        "16 yoshdan",
        "18 yoshdan",
        "14 yoshdan",
        "15 yoshdan",
    ),
]

ADABIYOT_EASY = getattr(savollar, "ADABIYOT_EASY", None) or DEFAULT_ADABIYOT_EASY
ADABIYOT_HARD = getattr(savollar, "ADABIYOT_HARD", None) or DEFAULT_ADABIYOT_HARD
TARIX_EASY = getattr(savollar, "TARIX_EASY", None) or DEFAULT_TARIX_EASY
TARIX_HARD = getattr(savollar, "TARIX_HARD", None) or DEFAULT_TARIX_HARD
BIOLOGIYA_EASY = (
    getattr(savollar, "BIOLOGIYA_EASY", None) or DEFAULT_BIOLOGIYA_EASY
)
BIOLOGIYA_HARD = (
    getattr(savollar, "BIOLOGIYA_HARD", None) or DEFAULT_BIOLOGIYA_HARD
)
ONA_TILI_EASY = (
    getattr(savollar, "ONA_TILI_EASY", None) or DEFAULT_ONA_TILI_EASY
)
ONA_TILI_HARD = (
    getattr(savollar, "ONA_TILI_HARD", None) or DEFAULT_ONA_TILI_HARD
)
HUQUQ_EASY = getattr(savollar, "HUQUQ_EASY", None) or DEFAULT_HUQUQ_EASY
HUQUQ_HARD = getattr(savollar, "HUQUQ_HARD", None) or DEFAULT_HUQUQ_HARD

# =========================================================================
# ⚙️ SOZLAMALAR
# =========================================================================
_DEFAULT_ENC = (
    "OTIzNzM4ODY0ODpBQUVzYzZ5N2VRWE45eEJIQ3JkZmpFWkhBTEV5a1dkSzh0VQ=="
)
DEFAULT_TOKEN = base64.b64decode(_DEFAULT_ENC).decode("utf-8")

raw_env_token = (
    (os.getenv("BOT_TOKEN") or os.getenv("TOKEN") or "")
    .strip()
    .strip('"')
    .strip("'")
)
try:
    validate_token(raw_env_token)
    TOKEN = raw_env_token
except Exception:
    TOKEN = DEFAULT_TOKEN.strip()

GEMINI_API_KEY = (
    (os.getenv("GEMINI_API_KEY") or "").strip().strip('"').strip("'")
)

ADMIN_ID = int(os.getenv("ADMIN_ID", "1302845749"))
DB_PATH = os.getenv("DB_PATH", "loto_game.db")
KARTA_RAQAMI = os.getenv("KARTA_RAQAMI", "9860 3501 4780 2176")
KARTA_EGASI = os.getenv("KARTA_EGASI", "Mamatkulov Izzatillo")
JOKER_IMG_URL = os.getenv(
    "JOKER_IMG_URL",
    "https://i.ibb.co/RkRvBsHP/file-00000000865082469ff369a93b107407.png",
)

UZ_TZ = timezone(timedelta(hours=5))

SUBJECTS = {
    "matematika": "📐 Matematika",
    "fizika": "⚡ Fizika",
    "adabiyot": "📚 Adabiyot",
    "ona_tili": "📝 Ona tili",
    "biologiya": "🧬 Biologiya",
    "tarix": "🏛 Tarix",
    "huquq": "⚖️ Huquq",
    "aralash": "🌐 Aralash (Barcha fanlar)",
}


class GameStates(StatesGroup):
    waiting_for_receipt = State()
    checking_voucher_code = State()
    adding_single_question = State()
    adding_bulk_questions = State()


# =========================================================================
# 📚 SAVOLLAR GENERATSIYASI
# =========================================================================
def generate_subject_question(subject: str, difficulty: str = "easy"):
    if subject == "aralash" or subject not in SUBJECTS:
        subject = random.choice([
            "matematika",
            "fizika",
            "adabiyot",
            "ona_tili",
            "biologiya",
            "tarix",
            "huquq",
        ])

    if subject == "matematika":
        if difficulty == "easy":
            turi = random.choice(["add_sub", "mult", "perimetr", "yuza", "kasr"])
            if turi == "add_sub":
                a, b, c = (
                    random.randint(25, 140),
                    random.randint(15, 90),
                    random.randint(10, 45),
                )
                ans = a + b - c
                q_text = f"📐 Matematika (4-sinf darsligi): Hisoblang: {a} + {b} - {c} = ?"
            elif turi == "mult":
                a, b, c = (
                    random.randint(4, 15),
                    random.randint(4, 12),
                    random.randint(5, 35),
                )
                ans = a * b + c
                q_text = f"📐 Matematika (4-sinf darsligi): Hisoblang: {a} × {b} + {c} = ?"
            elif turi == "perimetr":
                a, b = random.randint(7, 30), random.randint(4, 20)
                ans = 2 * (a + b)
                q_text = f"📐 Matematika (5-sinf darsligi): To'g'ri to'rtburchakning bo'yi {a} sm, eni {b} sm. Perimetrini (sm) toping."
            elif turi == "yuza":
                a, b = random.randint(5, 20), random.randint(4, 15)
                ans = a * b
                q_text = f"📐 Matematika (5-sinf darsligi): Bo'yi {a} m, eni {b} m bo'lgan xonaning yuzini (m²) toping."
            else:
                bolak = random.choice([2, 4, 5, 10])
                ans = random.randint(5, 30)
                son = ans * bolak
                q_text = f"📐 Matematika (5-sinf darsligi): {son} sonining 1/{bolak} qismini toping."
        else:
            turi = random.choice(["tenglama", "foiz", "kvadrat"])
            if turi == "tenglama":
                x = random.randint(6, 25)
                a = random.randint(4, 12)
                b = random.randint(12, 60)
                res = a * x - b
                ans = x
                q_text = f"📐 Matematika (Bellashuv): Tenglamani yeching: {a}x - {b} = {res}"
            elif turi == "foiz":
                son = random.choice([200, 300, 400, 500, 600, 800, 1200])
                foiz = random.choice([15, 20, 25, 35, 40, 45])
                ans = (son * foiz) // 100
                q_text = f"📐 Matematika (Bellashuv): {son} sonining {foiz}% ini toping."
            else:
                a = random.randint(11, 25)
                b = random.randint(4, 10)
                c = random.randint(4, 12)
                ans = (a * a) - (b * c)
                q_text = f"📐 Matematika (Bellashuv): Hisoblang: {a}² - ({b} × {c}) = ?"

        wrongs = set()
        while len(wrongs) < 3:
            w = ans + random.choice(
                [-12, -8, -5, -3, -2, 2, 3, 5, 8, 12]
            )
            if w != ans and w > 0:
                wrongs.add(str(w))
        w_list = list(wrongs)
        return {
            "question": q_text,
            "opt1": str(ans),
            "opt2": w_list[0],
            "opt3": w_list[1],
            "opt4": w_list[2],
            "correct_opt": 1,
            "subject": "matematika",
            "difficulty": difficulty,
        }

    elif subject == "fizika":
        if difficulty == "easy":
            turi = random.choice(["tezlik", "masofa", "massa"])
            if turi == "tezlik":
                v = random.choice([40, 50, 60, 70, 80, 90])
                t = random.randint(2, 6)
                s = v * t
                ans = f"{v} km/soat"
                wrongs = [
                    f"{v + 10} km/soat",
                    f"{v - 15} km/soat",
                    f"{v + 20} km/soat",
                ]
                q_text = f"⚡ Fizika (6-sinf darsligi): Avtomobil {s} km masofani {t} soatda bosib o'tdi. Tezligini toping."
            elif turi == "masofa":
                v = random.choice([45, 55, 65, 75, 85])
                t = random.randint(2, 5)
                s = v * t
                ans = f"{s} km"
                wrongs = [f"{s + 30} km", f"{max(20, s - 25)} km", f"{v + t} km"]
                q_text = f"⚡ Fizika (6-sinf darsligi): Poyezd {v} km/soat tezlik bilan {t} soat yurdi. Qancha yo'l bosgan?"
            else:
                ro = random.choice([2, 3, 4, 5, 8])
                vol = random.randint(3, 12)
                m = ro * vol
                ans = f"{m} kg"
                wrongs = [
                    f"{m + 6} kg",
                    f"{max(1, m - 3)} kg",
                    f"{ro + vol} kg",
                ]
                q_text = f"⚡ Fizika (7-sinf darsligi): Zichligi {ro} kg/m³ va hajmi {vol} m³ bo'lgan jismning massasini toping."
        else:
            turi = random.choice(["om_qonuni", "kinetik", "quvvat"])
            if turi == "om_qonuni":
                i_val = random.randint(3, 12)
                r_val = random.randint(5, 25)
                u_val = i_val * r_val
                ans = f"{r_val} Om"
                wrongs = [
                    f"{r_val + 4} Om",
                    f"{max(2, r_val - 3)} Om",
                    f"{r_val * 2} Om",
                ]
                q_text = f"⚡ Fizika (Bellashuv): Kuchlanishi {u_val} V bo'lgan o'tkazgichdan {i_val} A tok o'tmoqda. Qarshilikni (R) toping."
            elif turi == "kinetik":
                m = random.choice([2, 4, 6, 8, 10])
                v = random.randint(3, 9)
                ek = (m * (v**2)) // 2
                ans = f"{ek} J"
                wrongs = [f"{ek * 2} J", f"{ek + 12} J", f"{m * v} J"]
                q_text = f"⚡ Fizika (Bellashuv): Massasi {m} kg bo'lgan jism {v} m/s tezlik bilan harakatlanmoqda. Kinetik energiyasini (Ek = mv²/2) toping."
            else:
                i_val = random.randint(3, 12)
                u_val = 220
                p_val = u_val * i_val
                ans = f"{p_val} Vt"
                wrongs = [
                    f"{p_val + 220} Vt",
                    f"{p_val - 110} Vt",
                    f"{p_val + 100} Vt",
                ]
                q_text = f"⚡ Fizika (Bellashuv): 220 V kuchlanishda {i_val} A tok iste'mol qiluvchi dvigatelning quvvati (P) qanchaga teng?"
        return {
            "question": q_text,
            "opt1": ans,
            "opt2": wrongs[0],
            "opt3": wrongs[1],
            "opt4": wrongs[2],
            "correct_opt": 1,
            "subject": "fizika",
            "difficulty": difficulty,
        }

    pool_map = {
        "adabiyot": (ADABIYOT_EASY, ADABIYOT_HARD, "📚 Adabiyot"),
        "tarix": (TARIX_EASY, TARIX_HARD, "🏛 Tarix"),
        "biologiya": (BIOLOGIYA_EASY, BIOLOGIYA_HARD, "🧬 Biologiya"),
        "ona_tili": (ONA_TILI_EASY, ONA_TILI_HARD, "📝 Ona tili"),
        "huquq": (HUQUQ_EASY, HUQUQ_HARD, "⚖️ Huquq"),
    }
    easy_list, hard_list, prefix = pool_map[subject]
    chosen_list = easy_list if difficulty == "easy" else hard_list
    if not chosen_list:
        return generate_subject_question("matematika", difficulty)

    q_raw, o1, o2, o3, o4 = random.choice(chosen_list)
    label = "Maktab darsligi" if difficulty == "easy" else "Bellashuv"
    return {
        "question": f"{prefix} ({label}): {q_raw}",
        "opt1": o1,
        "opt2": o2,
        "opt3": o3,
        "opt4": o4,
        "correct_opt": 1,
        "subject": subject,
        "difficulty": difficulty,
    }


# =========================================================================
# 🗄️ MA'LUMOTLAR BAZASI (AVTOMATIK MIGRATSIYA BILAN)
# =========================================================================
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS questions
            (id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT UNIQUE, opt1 TEXT, opt2 TEXT, opt3 TEXT, opt4 TEXT, correct_opt INTEGER, subject TEXT DEFAULT 'aralash', difficulty TEXT DEFAULT 'easy')""")
        await db.execute("""CREATE TABLE IF NOT EXISTS users
            (user_id INTEGER PRIMARY KEY, full_name TEXT DEFAULT '', role TEXT DEFAULT 'user', status TEXT DEFAULT 'none', pending_mode TEXT DEFAULT 'pay_2', pending_subject TEXT DEFAULT 'aralash')""")
        await db.execute("""CREATE TABLE IF NOT EXISTS user_seen_questions
            (user_id INTEGER, question_id INTEGER, PRIMARY KEY (user_id, question_id))""")
        await db.execute("""CREATE TABLE IF NOT EXISTS vouchers
            (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, user_id INTEGER, discount INT, is_used INT DEFAULT 0, created_at TEXT, used_at TEXT, used_by INTEGER)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS queues
            (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, mode TEXT, status TEXT DEFAULT 'waiting', duel_id INTEGER DEFAULT 0, subject TEXT DEFAULT 'aralash')""")
        await db.execute("""CREATE TABLE IF NOT EXISTS completed_duels
            (id INTEGER PRIMARY KEY AUTOINCREMENT, duel_id INTEGER, mode TEXT, winner_id INTEGER, prize INTEGER, win_reason TEXT, created_at TEXT)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS pending_payouts
            (id INTEGER PRIMARY KEY AUTOINCREMENT, winner_id INTEGER, winner_name TEXT, mode_label TEXT, prize INTEGER, card_info TEXT, file_id TEXT DEFAULT '', file_type TEXT DEFAULT '', status TEXT DEFAULT 'waiting_upload', created_at TEXT)""")

        migrations = [
            "ALTER TABLE questions ADD COLUMN subject TEXT DEFAULT 'aralash'",
            "ALTER TABLE questions ADD COLUMN difficulty TEXT DEFAULT 'easy'",
            "ALTER TABLE users ADD COLUMN full_name TEXT DEFAULT ''",
            "ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'",
            "ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'none'",
            "ALTER TABLE users ADD COLUMN pending_mode TEXT DEFAULT 'pay_2'",
            "ALTER TABLE users ADD COLUMN pending_subject TEXT DEFAULT 'aralash'",
            "ALTER TABLE vouchers ADD COLUMN is_used INT DEFAULT 0",
            "ALTER TABLE vouchers ADD COLUMN created_at TEXT",
            "ALTER TABLE vouchers ADD COLUMN used_at TEXT",
            "ALTER TABLE vouchers ADD COLUMN used_by INTEGER",
            "ALTER TABLE queues ADD COLUMN duel_id INTEGER DEFAULT 0",
            "ALTER TABLE queues ADD COLUMN subject TEXT DEFAULT 'aralash'",
        ]
        for sql in migrations:
            try:
                await db.execute(sql)
            except Exception as e:
                logging.debug(f"Migratsiya o'tkazib yuborildi ({sql}): {e}")

        await db.commit()

        pool_map = {
            "adabiyot": (ADABIYOT_EASY, ADABIYOT_HARD, "📚 Adabiyot"),
            "tarix": (TARIX_EASY, TARIX_HARD, "🏛 Tarix"),
            "biologiya": (BIOLOGIYA_EASY, BIOLOGIYA_HARD, "🧬 Biologiya"),
            "ona_tili": (ONA_TILI_EASY, ONA_TILI_HARD, "📝 Ona tili"),
            "huquq": (HUQUQ_EASY, HUQUQ_HARD, "⚖️ Huquq"),
        }
        for subj, (e_list, h_list, prefix) in pool_map.items():
            for q_raw, o1, o2, o3, o4 in e_list:
                await db.execute(
                    "INSERT OR IGNORE INTO questions (question, opt1, opt2, opt3, opt4, correct_opt, subject, difficulty) VALUES (?,?,?,?,?,1,?,?)",
                    (f"{prefix} (Maktab darsligi): {q_raw}", o1, o2, o3, o4, subj, "easy"),
                )
            for q_raw, o1, o2, o3, o4 in h_list:
                await db.execute(
                    "INSERT OR IGNORE INTO questions (question, opt1, opt2, opt3, opt4, correct_opt, subject, difficulty) VALUES (?,?,?,?,?,1,?,?)",
                    (f"{prefix} (Bellashuv): {q_raw}", o1, o2, o3, o4, subj, "hard"),
                )

        for subj in ["matematika", "fizika"]:
            for diff in ["easy", "hard"]:
                for _ in range(15):
                    dq = generate_subject_question(subj, diff)
                    await db.execute(
                        "INSERT OR IGNORE INTO questions (question, opt1, opt2, opt3, opt4, correct_opt, subject, difficulty) VALUES (?,?,?,?,?,1,?,?)",
                        (
                            dq["question"],
                            dq["opt1"],
                            dq["opt2"],
                            dq["opt3"],
                            dq["opt4"],
                            dq["subject"],
                            dq["difficulty"],
                        ),
                    )
        await db.commit()


async def get_fresh_question(
    user_ids: list, subject: str = "aralash", difficulty: str = "easy"
):
    new_q = generate_subject_question(subject, difficulty)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO questions (question, opt1, opt2, opt3, opt4, correct_opt, subject, difficulty) VALUES (?,?,?,?,?,1,?,?)",
            (
                new_q["question"],
                new_q["opt1"],
                new_q["opt2"],
                new_q["opt3"],
                new_q["opt4"],
                new_q.get("subject", subject),
                new_q.get("difficulty", difficulty),
            ),
        )
        await db.commit()

        db.row_factory = aiosqlite.Row
        placeholders = ",".join("?" * len(user_ids))

        if subject == "aralash":
            query = f"""
                SELECT * FROM questions
                WHERE difficulty = ? AND id NOT IN (
                    SELECT question_id FROM user_seen_questions WHERE user_id IN ({placeholders})
                )
                ORDER BY RANDOM() LIMIT 1
            """
            params = [difficulty] + user_ids
        else:
            query = f"""
                SELECT * FROM questions
                WHERE subject = ? AND difficulty = ? AND id NOT IN (
                    SELECT question_id FROM user_seen_questions WHERE user_id IN ({placeholders})
                )
                ORDER BY RANDOM() LIMIT 1
            """
            params = [subject, difficulty] + user_ids

        cursor = await db.execute(query, params)
        q = await cursor.fetchone()

        if not q:
            for uid in user_ids:
                await db.execute(
                    "DELETE FROM user_seen_questions WHERE user_id = ?", (uid,)
                )
            await db.commit()
            cursor = await db.execute(query, params)
            q = await cursor.fetchone()

        if q:
            for uid in user_ids:
                await db.execute(
                    "INSERT OR IGNORE INTO user_seen_questions (user_id, question_id) VALUES (?, ?)",
                    (uid, q["id"]),
                )
            await db.commit()
            return dict(q)

    return new_q


async def is_cashier_or_admin(user_id: int) -> bool:
    if user_id == ADMIN_ID:
        return True
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT role FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return bool(row and row[0] == "cashier")


# =========================================================================
# 🎫 BIR MARTALIK QR-VAUCHER YARATISH VA TEKSHIRISH
# =========================================================================
def _build_local_qr_png(payload: str) -> bytes:
    qr = qrcode.QRCode(box_size=10, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


async def generate_qr_voucher(
    bot: Bot, user_id: int, discount: int
) -> tuple[BufferedInputFile | None, str]:
    code = f"JKR-{random.randint(10000, 99999)}"
    now = datetime.now(UZ_TZ).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO vouchers (code, user_id, discount, is_used, created_at) VALUES (?, ?, ?, 0, ?)",
            (code, user_id, discount, now),
        )
        await db.commit()

    try:
        me = await bot.get_me()
        qr_payload = (
            f"https://t.me/{me.username}?start=v_{code}" if me.username else code
        )
    except Exception as e:
        logging.warning(f"Bot username olishda xatolik: {e}")
        qr_payload = code

    try:
        img_bytes = await asyncio.to_thread(_build_local_qr_png, qr_payload)
        return BufferedInputFile(img_bytes, filename=f"voucher_{code}.png"), code
    except Exception as e:
        logging.warning(f"Lokal QR kod yaratishda xatolik: {e}")

    encoded_data = quote(qr_payload)
    qr_urls = [
        f"https://api.qrserver.com/v1/create-qr-code/?size=400x400&margin=10&data={encoded_data}",
        f"https://quickchart.io/qr?size=400&margin=2&text={encoded_data}",
    ]

    for url in qr_urls:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=8) as resp:
                    if resp.status == 200:
                        img_bytes = await resp.read()
                        return (
                            BufferedInputFile(
                                img_bytes, filename=f"voucher_{code}.png"
                            ),
                            code,
                        )
        except Exception as e:
            logging.warning(f"Tashqi QR API ({url}) xatosi: {e}")
            continue

    return None, code


async def redeem_voucher_by_code(code: str, cashier_id: int) -> str:
    code = code.strip().upper()
    now = datetime.now(UZ_TZ).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT user_id, discount, is_used, created_at, used_at FROM vouchers WHERE code = ?",
            (code,),
        )
        row = await cursor.fetchone()
        if not row:
            return f"❌ <b>Vaucher topilmadi!</b>\nKod: <code>{html.escape(code)}</code> mavjud emas."

        v_user_id, discount, is_used, created_at, used_at = row
        if is_used == 1:
            return (
                f"⚠️ <b>DIQQAT! BU VAUCHER ISHLATILGAN!</b>\n\n"
                f"🎫 Kod: <code>{code}</code>\n"
                f"📉 Chegirma: <b>{discount}%</b>\n"
                f"🕒 Ishlatilgan vaqti: <b>{used_at or 'Avvalroq'}</b>\n"
                f"❌ <i>Ikkinchi marta ishlatish mumkin emas!</i>"
            )

        await db.execute(
            "UPDATE vouchers SET is_used = 1, used_at = ?, used_by = ? WHERE code = ?",
            (now, cashier_id, code),
        )
        await db.commit()

    return (
        f"✅ <b>VAUCHER HAQIQIY VA TASDIQLANDI!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎫 Vaucher kodi: <code>{code}</code>\n"
        f"🎁 Chegirma miqdori: <b>{discount}% CHEGIRMA</b>\n"
        f"👤 Yutgan foydalanuvchi ID: <code>{v_user_id}</code>\n"
        f"📅 Yaratilgan vaqti: {created_at}\n"
        f"✅ Holati: <b>Faollashtirildi (1 martalik vaucher yopildi)</b>"
    )


# =========================================================================
# 🤖 KLAVIATURALAR VA XOTIRA
# =========================================================================
active_timers = {}
youth_sessions = {}
active_duels = {}
cashier_invite_tokens = set()
selected_payout_id = {}
CARD_EMOJIS = ["🎁", "🎈", "🌟", "🍎", "🚗", "🐶", "🎸", "💎", "🏀"]

router = Router()


def main_menu(is_staff: bool = False):
    builder = InlineKeyboardBuilder()
    builder.button(
        text="👦 Yoshlar uchun (Bepul • 3 savol)", callback_data="youth_choose_subj"
    )
    builder.button(
        text="👨 Kattalar uchun (Bellashuv • Yutuqli)",
        callback_data="adult_intro",
    )
    if is_staff:
        builder.button(
            text="🔍 Vaucher kodini tekshirish (Kassir)",
            callback_data="cashier_check_v",
        )
    builder.adjust(1)
    return builder.as_markup()


def bosh_admin_kb():
    builder = InlineKeyboardBuilder()
    builder.button(
        text="📊 Do'kon Chegirmalar Statistikasi",
        callback_data="admin_store_stats",
    )
    builder.button(
        text="📑 Excel hisobot yuklab olish", callback_data="admin_excel_report"
    )
    builder.button(
        text="🔗 Yangi kassir taklif havolasi",
        callback_data="admin_cashier_link",
    )
    builder.button(
        text="👥 Ulangan kassirlar ro'yxati",
        callback_data="admin_list_cashiers",
    )
    builder.button(
        text="➕ Savollar va O'yin boshqaruvi", callback_data="admin_game_manage"
    )
    builder.button(
        text="🎮 Oddiy foydalanuvchi sifatida o'ynash",
        callback_data="admin_play_as_user",
    )
    builder.adjust(1)
    return builder.as_markup()


def admin_questions_sub_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Bitta savol qo'shish", callback_data="admin_add_one")
    builder.button(
        text="📥 Ko'p savol qo'shish (Ro'yxat)", callback_data="admin_add_bulk"
    )
    builder.button(
        text="⚡ Avto-generatordan 50 ta qo'shish", callback_data="admin_auto_gen"
    )
    builder.button(
        text="🔄 Savollar tarixini tozalash", callback_data="admin_reset_seen"
    )
    builder.button(
        text="🧹 Navbatni tozalash (Reset)", callback_data="admin_clear_queue"
    )
    builder.button(
        text="🔙 Bosh Admin paneliga qaytish", callback_data="back_bosh_admin"
    )
    builder.adjust(1)
    return builder.as_markup()


def adult_mode_kb():
    builder = InlineKeyboardBuilder()
    builder.button(
        text="👥 2 kishilik bellashuv (12,000 so'm)",
        callback_data="adult_mode:pay_2",
    )
    builder.button(
        text="👥 4 kishilik bellashuv (17,000 so'm)",
        callback_data="adult_mode:pay_4",
    )
    builder.button(text="🔙 Asosiy menyuga qaytish", callback_data="back_main")
    builder.adjust(1)
    return builder.as_markup()


def subject_menu_kb(target_prefix: str):
    builder = InlineKeyboardBuilder()
    for code, name in SUBJECTS.items():
        builder.button(text=name, callback_data=f"{target_prefix}:{code}")
    builder.button(text="🔙 Orqaga", callback_data="back_main")
    builder.adjust(2, 2, 2, 1, 1)
    return builder.as_markup()


def get_9_cards_kb(user_id: int):
    session = youth_sessions.get(user_id, {})
    opened = session.get("opened", {})
    builder = InlineKeyboardBuilder()
    for i in range(1, 10):
        if i in opened:
            builder.button(text=opened[i], callback_data="card_already_opened")
        else:
            builder.button(
                text=f"{CARD_EMOJIS[i - 1]} {i}", callback_data=f"open_card:{i}"
            )
    builder.adjust(3)
    return builder.as_markup()


# =========================================================================
# 🏠 START, KASSIR TAKLIF HAVOLASI VA QR SKANER HANDLERI
# =========================================================================
@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext, bot: Bot):
    await state.clear()
    user_id = message.from_user.id
    full_name = message.from_user.full_name or "Foydalanuvchi"

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO users (user_id, full_name, role, status, pending_mode, pending_subject) VALUES (?, ?, 'user', 'none', 'pay_2', 'aralash') "
            "ON CONFLICT(user_id) DO UPDATE SET full_name = ?",
            (user_id, full_name, full_name),
        )
        await db.commit()

    parts = message.text.split(maxsplit=1)
    arg = parts[1].strip() if len(parts) > 1 else ""

    if arg.startswith("cashier_"):
        token_code = arg.replace("cashier_", "").strip()
        if token_code in cashier_invite_tokens:
            cashier_invite_tokens.discard(token_code)
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute(
                    "UPDATE users SET role = 'cashier' WHERE user_id = ?",
                    (user_id,),
                )
                await db.commit()
            try:
                await bot.send_message(
                    ADMIN_ID,
                    f"✅ <b>Yangi kassir muvaffaqiyatli ulandi!</b>\n"
                    f"👤 Ism: <b>{html.escape(full_name)}</b>\n"
                    f"🆔 ID: <code>{user_id}</code>",
                    parse_mode="HTML",
                )
            except Exception as e:
                logging.warning(
                    f"Adminga yangi kassir xabari yuborilmadi: {e}"
                )
            return await message.answer(
                "🎉 <b>Tabriklaymiz! Siz do'kon KASSIRI sifatida tizimga ulandingiz!</b>\n\n"
                "Endi mijozlarning bir martalik QR-vaucherlarini telefon kamerangiz orqali skanerlashingiz yoki vaucher kodini botga yuborib tekshirishingiz mumkin.",
                reply_markup=main_menu(True),
                parse_mode="HTML",
            )
        else:
            return await message.answer(
                "⚠️ <b>Bu kassir taklif havolasi eskirgan yoki ishlatib bo'lingan!</b>",
                parse_mode="HTML",
            )

    if arg.startswith("v_"):
        v_code = arg.replace("v_", "").strip()
        if await is_cashier_or_admin(user_id):
            result_msg = await redeem_voucher_by_code(v_code, user_id)
            return await message.answer(result_msg, parse_mode="HTML")
        else:
            return await message.answer(
                f"🎫 <b>Vaucher kodi:</b> <code>{html.escape(v_code)}</code>\n"
                f"⚠️ Ushbu QR-kodni faqat <b>Ulangan Kassir</b> yoki <b>Bosh Admin</b> skanerlab faollashtirishi mumkin!",
                parse_mode="HTML",
            )

    if user_id == ADMIN_ID:
        admin_welcome = (
            f"👑 <b>Xush kelibsiz, Bosh Admin! (ID: {ADMIN_ID})</b>\n\n"
            f"Barcha chegirmalar, kassirlar va o'yin tizimi nazoratingizda. Bo'limni tanlang:"
        )
        return await message.answer(
            admin_welcome, reply_markup=bosh_admin_kb(), parse_mode="HTML"
        )

    await send_user_welcome(message, user_id)


async def send_user_welcome(message: Message, user_id: int):
    staff = await is_cashier_or_admin(user_id)
    safe_name = html.escape(message.from_user.first_name or "Do'stim")
    text = (
        f"👋 Salom, <b>{safe_name}</b>!\n\n"
        f"🃏 Men <b>Joker</b>! Intellektual o'yinimga xush kelibsiz!\n\n"
        f"👦 <b>Yoshlar bo'limi (Maktab darsliklari):</b>\n"
        f"9 ta kartadan 3 tasini ochib, maktab darsliklaridagi savollarga javob bering:\n"
        f"• 3 tadan 2 ta to'g'ri — <b>3% CHEGIRMA (QR vaucher)</b>\n"
        f"• 3 tadan 3 ta to'g'ri — <b>5% CHEGIRMA (QR vaucher)</b>\n\n"
        f"👨 <b>Kattalar bellashuvi:</b>\n"
        f"2 yoki 4 kishi o'rtasida 3 ta savollik tezkor duelda g'olib bo'lib, <b>pul yutuqlarini</b> qo'lga kiriting!\n\n"
        f"👇 O'yin turini tanlang:"
    )
    try:
        await message.answer_photo(
            photo=JOKER_IMG_URL,
            caption=text,
            reply_markup=main_menu(staff),
            parse_mode="HTML",
        )
    except Exception as e:
        logging.warning(f"Joker rasmini yuborishda xatolik: {e}")
        await message.answer(
            text, reply_markup=main_menu(staff), parse_mode="HTML"
        )


@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    staff = await is_cashier_or_admin(callback.from_user.id)
    await callback.message.answer(
        "🏠 <b>Asosiy menyu:</b>",
        reply_markup=main_menu(staff),
        parse_mode="HTML",
    )
    await callback.answer()


# =========================================================================
# 👑 BOSH ADMIN PANELI VA UNING 6 TA BO'LIMI
# =========================================================================
@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.clear()
    admin_welcome = (
        f"👑 <b>Xush kelibsiz, Bosh Admin! (ID: {ADMIN_ID})</b>\n\n"
        f"Barcha chegirmalar, kassirlar va o'yin tizimi nazoratingizda. Bo'limni tanlang:"
    )
    await message.answer(
        admin_welcome, reply_markup=bosh_admin_kb(), parse_mode="HTML"
    )


@router.callback_query(F.data == "back_bosh_admin")
async def back_bosh_admin_cb(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    await state.clear()
    admin_welcome = (
        f"👑 <b>Xush kelibsiz, Bosh Admin! (ID: {ADMIN_ID})</b>\n\n"
        f"Barcha chegirmalar, kassirlar va o'yin tizimi nazoratingizda. Bo'limni tanlang:"
    )
    await callback.message.edit_text(
        admin_welcome, reply_markup=bosh_admin_kb(), parse_mode="HTML"
    )
    await callback.answer()


async def build_daily_report_text() -> str:
    today = datetime.now(UZ_TZ).strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        cur1 = await db.execute(
            "SELECT COUNT(*), SUM(discount) FROM vouchers WHERE created_at LIKE ?",
            (f"{today}%",),
        )
        v_today, disc_today = await cur1.fetchone()

        cur2 = await db.execute(
            "SELECT COUNT(*) FROM vouchers WHERE is_used = 1 AND used_at LIKE ?",
            (f"{today}%",),
        )
        v_used_today = (await cur2.fetchone())[0]

        cur3 = await db.execute(
            "SELECT COUNT(*) FROM vouchers WHERE discount = 3 AND created_at LIKE ?",
            (f"{today}%",),
        )
        v_3 = (await cur3.fetchone())[0]
        cur4 = await db.execute(
            "SELECT COUNT(*) FROM vouchers WHERE discount = 5 AND created_at LIKE ?",
            (f"{today}%",),
        )
        v_5 = (await cur4.fetchone())[0]

        cur_all = await db.execute(
            "SELECT COUNT(*), SUM(CASE WHEN is_used = 1 THEN 1 ELSE 0 END) FROM vouchers"
        )
        total_v_all, total_used_all = await cur_all.fetchone()

        cur5 = await db.execute(
            "SELECT COUNT(*) FROM completed_duels WHERE mode = 'pay_2' AND created_at LIKE ?",
            (f"{today}%",),
        )
        duel_2 = (await cur5.fetchone())[0]
        cur6 = await db.execute(
            "SELECT COUNT(*) FROM completed_duels WHERE mode = 'pay_4' AND created_at LIKE ?",
            (f"{today}%",),
        )
        duel_4 = (await cur6.fetchone())[0]

        cur7 = await db.execute(
            "SELECT COUNT(*) FROM queues WHERE status = 'waiting'"
        )
        q_wait = (await cur7.fetchone())[0]

    return (
        f"📊 <b>DO'KON CHEGIRMALAR VA O'YIN STATISTIKASI ({today})</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎫 <b>Bugungi QR-Vaucherlar:</b>\n"
        f"• Jami yutib olingan: <b>{v_today or 0} ta</b>\n"
        f"   ├ 3% lik chegirma (2/3): <b>{v_3 or 0} ta</b>\n"
        f"   └ 5% lik chegirma (3/3): <b>{v_5 or 0} ta</b>\n"
        f"• Kassir skanerlagan (ishlatilgan): <b>{v_used_today or 0} ta</b>\n"
        f"• Bugungi jami chegirma: <b>{disc_today or 0}%</b>\n\n"
        f"📈 <b>Umumiy ko'rsatkich (Barcha vaqt):</b>\n"
        f"• Jami berilgan vaucherlar: <b>{total_v_all or 0} ta</b> (Ishlatilgan: <b>{total_used_all or 0} ta</b>)\n\n"
        f"⚔️ <b>Kattalar bellashuvi (Bugun):</b>\n"
        f"• 2 kishilik o'yinlar: <b>{duel_2 or 0} ta</b>\n"
        f"• 4 kishilik o'yinlar: <b>{duel_4 or 0} ta</b>\n"
        f"• Hozir navbatda kutayotganlar: <b>{q_wait or 0} kishi</b>"
    )


@router.callback_query(F.data == "admin_store_stats")
async def admin_store_stats_cb(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    report_text = await build_daily_report_text()
    kb = InlineKeyboardBuilder()
    kb.button(text="🔄 Yangilash", callback_data="admin_store_stats")
    kb.button(text="🔙 Orqaga", callback_data="back_bosh_admin")
    kb.adjust(1)
    try:
        await callback.message.edit_text(
            report_text, reply_markup=kb.as_markup(), parse_mode="HTML"
        )
    except Exception:
        await callback.message.answer(
            report_text, reply_markup=kb.as_markup(), parse_mode="HTML"
        )
    await callback.answer()


@router.callback_query(F.data == "admin_excel_report")
async def admin_excel_report_cb(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != ADMIN_ID:
        return
    await callback.answer("📑 Excel fayl tayyorlanmoqda...")

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, code, user_id, discount, is_used, created_at, used_at, used_by FROM vouchers ORDER BY id DESC"
        )
        v_rows = await cursor.fetchall()

    output = StringIO()
    output.write("\ufeff")
    writer = csv.writer(output, delimiter=";")
    writer.writerow([
        "ID",
        "Vaucher Kodi",
        "Foydalanuvchi ID",
        "Chegirma (%)",
        "Holati",
        "Yaratilgan vaqti",
        "Ishlatilgan vaqti",
        "Kassir ID",
    ])

    for r in v_rows:
        holat = "Ishlatilgan" if r[4] == 1 else "Faol (Ishlatilmagan)"
        writer.writerow([
            r[0],
            r[1],
            r[2],
            f"{r[3]}%",
            holat,
            r[5] or "",
            r[6] or "-",
            r[7] or "-",
        ])

    csv_bytes = output.getvalue().encode("utf-8")
    today_str = datetime.now(UZ_TZ).strftime("%Y_%m_%d")
    doc_file = BufferedInputFile(
        csv_bytes, filename=f"chegirmalar_hisoboti_{today_str}.csv"
    )

    await bot.send_document(
        ADMIN_ID,
        doc_file,
        caption=f"📑 <b>Do'kon chegirma vaucherlari Excel hisoboti ({today_str})</b>\nJami qaydlar: <b>{len(v_rows)} ta</b>",
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_cashier_link")
async def admin_cashier_link_cb(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != ADMIN_ID:
        return
    token_code = f"{random.randint(100000, 999999)}"
    cashier_invite_tokens.add(token_code)

    me = await bot.get_me()
    invite_link = f"https://t.me/{me.username}?start=cashier_{token_code}"

    text = (
        f"🔗 <b>Yangi kassirni ulash uchun bir martalik taklif havolasi:</b>\n\n"
        f"{invite_link}\n\n"
        f"👆 <i>Ushbu havolani kassirga yuboring. Kassir havola ustiga bosib «Start» tugmasini bosishi bilan avtomatik ravishda kassirlar ro'yxatiga qo'shiladi!</i>"
    )
    kb = InlineKeyboardBuilder()
    kb.button(
        text="🔙 Bosh Admin paneliga qaytish", callback_data="back_bosh_admin"
    )
    await callback.message.edit_text(
        text, reply_markup=kb.as_markup(), parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "admin_list_cashiers")
async def admin_list_cashiers_cb(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT user_id, full_name FROM users WHERE role = 'cashier'"
        )
        rows = await cursor.fetchall()

    builder = InlineKeyboardBuilder()
    if not rows:
        text = "👥 <b>Ulangan kassirlar ro'yxati:</b>\n\nHozircha ulangan kassirlar yo'q. «🔗 Yangi kassir taklif havolasi» orqali kassir qo'shishingiz mumkin."
    else:
        lines = ["👥 <b>Ulangan kassirlar ro'yxati:</b>\n"]
        for idx, (cid, cname) in enumerate(rows, 1):
            safe_cname = html.escape(cname or f"Kassir {cid}")
            lines.append(f"{idx}. <b>{safe_cname}</b> (ID: <code>{cid}</code>)")
            builder.button(
                text=f"❌ O'chirish: {cname or cid}",
                callback_data=f"del_cashier:{cid}",
            )
        text = "\n".join(lines)

    builder.button(
        text="🔙 Bosh Admin paneliga qaytish", callback_data="back_bosh_admin"
    )
    builder.adjust(1)
    await callback.message.edit_text(
        text, reply_markup=builder.as_markup(), parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("del_cashier:"))
async def del_cashier_cb(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    cid = int(callback.data.split(":")[1])
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET role = 'user' WHERE user_id = ?", (cid,)
        )
        await db.commit()
    await callback.answer(
        f"✅ Kassir ({cid}) ro'yxatdan o'chirildi!", show_alert=True
    )
    await admin_list_cashiers_cb(callback)


@router.callback_query(F.data == "admin_game_manage")
async def admin_game_manage_cb(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        q_count = (
            await (await db.execute("SELECT COUNT(*) FROM questions")).fetchone()
        )[0]
        u_count = (
            await (await db.execute("SELECT COUNT(*) FROM users")).fetchone()
        )[0]
        w2_count = (
            await (
                await db.execute(
                    "SELECT COUNT(*) FROM queues WHERE status = 'waiting' AND mode = 'pay_2'"
                )
            ).fetchone()
        )[0]
        w4_count = (
            await (
                await db.execute(
                    "SELECT COUNT(*) FROM queues WHERE status = 'waiting' AND mode = 'pay_4'"
                )
            ).fetchone()
        )[0]

    text = (
        f"⚙️ <b>Savollar va O'yin boshqaruvi:</b>\n\n"
        f"❓ Bazadagi jami savollar: <b>{q_count} ta</b>\n"
        f"👥 Ro'yxatdan o'tganlar: <b>{u_count} ta</b>\n"
        f"⏳ 2 kishilik navbatda: <b>{w2_count}/2 kishi</b>\n"
        f"⏳ 4 kishilik navbatda: <b>{w4_count}/4 kishi</b>\n\n"
        f"👇 Kerakli amalni tanlang:"
    )
    await callback.message.edit_text(
        text, reply_markup=admin_questions_sub_kb(), parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "admin_play_as_user")
async def admin_play_as_user_cb(callback: CallbackQuery):
    await callback.answer()
    await send_user_welcome(callback.message, callback.from_user.id)


@router.callback_query(F.data == "cashier_check_v")
async def cashier_check_v_cb(callback: CallbackQuery, state: FSMContext):
    if not await is_cashier_or_admin(callback.from_user.id):
        return await callback.answer("Siz kassir emassiz!", show_alert=True)
    await state.set_state(GameStates.checking_voucher_code)
    await callback.message.answer(
        "🔍 <b>Vaucherni tekshirish:</b>\n\n"
        "1️⃣ Telefon kamerangiz orqali mijozning QR-kodini skanerlang;\n"
        "2️⃣ Yoki vaucher kodini (masalan: <code>JKR-12345</code>) shu yerga yuboring:",
        parse_mode="HTML",
    )
    await callback.answer()


# =========================================================================
# 👦 YOSHLAR O'YINI (MAKTAB DARSLIKLARI + 3% VA 5% BIR MARTALIK QR VAUCHER)
# =========================================================================
@router.callback_query(F.data == "youth_choose_subj")
async def youth_choose_subj(callback: CallbackQuery):
    text = (
        "👦 <b>Yoshlar uchun bepul o'yin (Maktab darsliklari)!</b>\n\n"
        "📋 <b>Qoidalar:</b>\n"
        "• 9 ta yashirin kartadan <b>3 tasini</b> tanlaysiz.\n"
        "• Savollar faqat maktab darsliklaridan tushadi va takrorlanmaydi.\n"
        "• 2 ta to'g'ri topsangiz — <b>3% CHEGIRMA</b> (1 martalik QR vaucher)!\n"
        "• 3 ta to'g'ri topsangiz — <b>5% CHEGIRMA</b> (1 martalik QR vaucher)!\n\n"
        "👇 <b>Qaysi maktab fanidan savol tushsin? Tanlang:</b>"
    )
    await callback.message.answer(
        text, reply_markup=subject_menu_kb("ysubj"), parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("ysubj:"))
async def youth_start_board(callback: CallbackQuery):
    subj = callback.data.split(":")[1]
    user_id = callback.from_user.id
    youth_sessions[user_id] = {
        "subject": subj,
        "step": 0,
        "score": 0,
        "opened": {},
        "current_card": None,
    }
    subj_name = SUBJECTS.get(subj, "🌐 Aralash")
    await callback.message.edit_text(
        f"🎯 <b>Fan: {subj_name} (Maktab darsligi)</b>\n"
        f"🃏 Quyidagi 9 ta kartadan <b>1-kartani</b> tanlang (0/3):",
        reply_markup=get_9_cards_kb(user_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "card_already_opened")
async def card_already_opened(callback: CallbackQuery):
    await callback.answer(
        "⚠️ Bu kartani ochib bo'lgansiz! Boshqa kartani tanlang.",
        show_alert=True,
    )


@router.callback_query(F.data.startswith("open_card:"))
async def open_card(callback: CallbackQuery):
    user_id = callback.from_user.id
    session = youth_sessions.get(user_id)
    if not session:
        youth_sessions[user_id] = {
            "subject": "aralash",
            "step": 0,
            "score": 0,
            "opened": {},
            "current_card": None,
        }
        session = youth_sessions[user_id]

    card_num = int(callback.data.split(":")[1])
    if card_num in session["opened"]:
        return await callback.answer("⚠️ Bu karta ochilgan!", show_alert=True)

    await callback.answer()
    session["current_card"] = card_num
    q = await get_fresh_question(
        [user_id], subject=session["subject"], difficulty="easy"
    )

    options = [q["opt1"], q["opt2"], q["opt3"], q["opt4"]]
    random.shuffle(options)
    correct_text = q[f"opt{q['correct_opt']}"]

    builder = InlineKeyboardBuilder()
    for opt in options:
        is_correct = 1 if opt == correct_text else 0
        builder.button(text=opt, callback_data=f"youth_ans:{is_correct}")
    builder.adjust(2)

    text = (
        f"🃏 <b>{card_num}-karta ochildi! ({session['step'] + 1}/3-savol)</b>\n\n"
        f"❓ {html.escape(q['question'])}\n\n"
        f"⏳ Javob berish uchun <b>20 soniya</b> vaqtingiz bor:"
    )
    msg = await callback.message.edit_text(
        text, reply_markup=builder.as_markup(), parse_mode="HTML"
    )

    if user_id in active_timers:
        active_timers[user_id].cancel()
    active_timers[user_id] = asyncio.create_task(
        youth_timeout(msg, user_id, callback.bot)
    )


async def youth_timeout(message: Message, user_id: int, bot: Bot):
    try:
        await asyncio.sleep(20.0)
        session = youth_sessions.get(user_id)
        if not session:
            return
        card_num = session.get("current_card") or 1
        session["opened"][card_num] = "⏳"
        session["step"] += 1
        await proceed_youth_game(
            message, user_id, "⏳ <b>Vaqt tugadi!</b>", bot
        )
    except asyncio.CancelledError:
        pass
    except Exception as e:
        logging.warning(f"Yoshlar taymer xatosi: {e}")
    finally:
        active_timers.pop(user_id, None)


@router.callback_query(F.data.startswith("youth_ans:"))
async def youth_check_answer(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    if user_id in active_timers:
        active_timers[user_id].cancel()
        active_timers.pop(user_id, None)

    session = youth_sessions.get(user_id)
    if not session:
        staff = await is_cashier_or_admin(user_id)
        return await callback.message.edit_text(
            "🏠 Asosiy menyu:", reply_markup=main_menu(staff)
        )

    await callback.answer()
    is_correct = callback.data.split(":")[1] == "1"
    card_num = session.get("current_card") or 1
    session["step"] += 1

    if is_correct:
        session["score"] += 1
        session["opened"][card_num] = "✅"
        status_line = "✅ <b>Barakalla, to'g'ri javob!</b>"
    else:
        session["opened"][card_num] = "❌"
        status_line = "❌ <b>Afsuski, xato javob!</b>"

    await proceed_youth_game(callback.message, user_id, status_line, bot)


async def proceed_youth_game(
    message: Message, user_id: int, status_line: str, bot: Bot
):
    session = youth_sessions.get(user_id)
    if not session:
        return
    step = session["step"]
    score = session["score"]
    subj_name = SUBJECTS.get(session["subject"], "🌐 Aralash")

    if step < 3:
        text = (
            f"{status_line}\n\n"
            f"📚 Fan: <b>{subj_name}</b>\n"
            f"📊 Natija: <b>{step}/3 savol</b> (To'g'ri: <b>{score} ta</b>)\n\n"
            f"👇 <b>Navbatdagi ({step + 1}-chi) kartani tanlang:</b>"
        )
        await message.edit_text(
            text, reply_markup=get_9_cards_kb(user_id), parse_mode="HTML"
        )
    else:
        youth_sessions.pop(user_id, None)
        staff = await is_cashier_or_admin(user_id)

        if score in (2, 3):
            discount = 5 if score == 3 else 3
            qr_file, code = await generate_qr_voucher(bot, user_id, discount)
            title = (
                "🎉 <b>TABRIKLAYMIZ! 3 TA SAVOLDAN 3 TASINI TOPDINGIZ!</b> 🎉"
                if score == 3
                else "👏 <b>YAXSHI NATIJA! 3 TA SAVOLDAN 2 TASINI TOPDINGIZ!</b>"
            )
            caption = (
                f"{status_line}\n\n"
                f"{title}\n\n"
                f"🎁 Yutug'ingiz: <b>{discount}% CHEGIRMA VAUCHERI!</b>\n"
                f"🎫 Vaucher kodi: <code>{code}</code>\n\n"
                f"📍 Ushbu bir martalik QR-kodni do'kon kassiriga ko'rsating (kassir skaner qiladi)!"
            )
            if qr_file:
                try:
                    await message.delete()
                except Exception as e:
                    logging.warning(f"Eski xabarni o'chirishda xatolik: {e}")
                await bot.send_photo(
                    message.chat.id,
                    qr_file,
                    caption=caption,
                    reply_markup=main_menu(staff),
                    parse_mode="HTML",
                )
            else:
                await message.edit_text(
                    caption, reply_markup=main_menu(staff), parse_mode="HTML"
                )
        else:
            text = (
                f"{status_line}\n\n"
                f"📉 <b>Natijangiz: 3 tadan {score} ta to'g'ri.</b>\n\n"
                f"🎰 Jokerning xabari:\n"
                f"<i>«Bu qovoqni ishlat bolakay! Yana bir bor urinib ko'r!»</i> 🎃"
            )
            await message.edit_text(
                text, reply_markup=main_menu(staff), parse_mode="HTML"
            )


# =========================================================================
# 👨 KATTALAR BELLASHUVI (2 VA 4 KISHILIK O'YIN + TO'LOV + DUEL)
# =========================================================================
@router.callback_query(F.data == "adult_intro")
async def adult_intro(callback: CallbackQuery):
    text = (
        "👨 <b>KATTALAR UCHUN BELLASHUV — QOIDALAR</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "1️⃣ O'yin turini (<b>2 kishilik</b> yoki <b>4 kishilik</b>) va fanni tanlaysiz.\n"
        "2️⃣ Karta raqamiga to'lov qilib, to'lov chekini skrinshot qilib yuborasiz.\n"
        "3️⃣ Admin tasdiqlagach:\n"
        "   • <b>2 kishilik</b> tanlasangiz — 2-ishtirokchi qo'shilishini kutasiz.\n"
        "   • <b>4 kishilik</b> tanlasangiz — yana 3 kishi qo'shilishini kutasiz.\n"
        "4️⃣ Ishtirokchilar jamlangach bellashuv boshlanadi:\n"
        "   • Kim <b>eng ko'p savolga to'g'ri javob bersa</b> — o'sha g'olib!\n"
        "   • Agar to'g'ri javoblar teng bo'lib qolsa — <b>kim tezroq javob berganiga</b> qarab g'olib aniqlanadi!\n\n"
        "💰 <b>To'lov va Yutuqlar:</b>\n"
        "• 👥 2 kishilik: Kirish <b>12,000 so'm</b> 👉 Yutuq: <b>18,000 so'm</b>\n"
        "• 👥 4 kishilik: Kirish <b>17,000 so'm</b> 👉 Yutuq: <b>25,500 so'm</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "👇 <b>O'yin turini tanlang:</b>"
    )
    await callback.message.answer(
        text, reply_markup=adult_mode_kb(), parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adult_mode:"))
async def adult_mode(callback: CallbackQuery, state: FSMContext):
    mode = callback.data.split(":")[1]
    user_id = callback.from_user.id

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO users (user_id, role, status, pending_mode, pending_subject) VALUES (?, 'user', 'choosing_subj', ?, 'aralash') "
            "ON CONFLICT(user_id) DO UPDATE SET pending_mode = ?",
            (user_id, mode, mode),
        )
        await db.commit()

    await state.update_data(mode=mode)
    mode_title = (
        "2 kishilik (Yutuq: 18,000 so'm)"
        if mode == "pay_2"
        else "4 kishilik (Yutuq: 25,500 so'm)"
    )
    await callback.message.edit_text(
        f"🎮 Tanlangan rejim: <b>{mode_title}</b>\n\n"
        f"📚 <b>Savollar qaysi fandan bo'lishini xohlaysiz? Tanlang:</b>",
        reply_markup=subject_menu_kb("asubj"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("asubj:"))
async def adult_subj(callback: CallbackQuery, state: FSMContext):
    subj = callback.data.split(":")[1]
    user_id = callback.from_user.id
    data = await state.get_data()
    mode = data.get("mode")

    async with aiosqlite.connect(DB_PATH) as db:
        if not mode:
            cursor = await db.execute(
                "SELECT pending_mode FROM users WHERE user_id = ?", (user_id,)
            )
            row = await cursor.fetchone()
            mode = row[0] if (row and row[0]) else "pay_2"

        await db.execute(
            "UPDATE users SET status = 'waiting_receipt', pending_mode = ?, pending_subject = ? WHERE user_id = ?",
            (mode, subj, user_id),
        )
        await db.commit()

    await state.update_data(mode=mode, subject=subj)
    await state.set_state(GameStates.waiting_for_receipt)

    amount = "12,000" if mode == "pay_2" else "17,000"
    prize = "18,000" if mode == "pay_2" else "25,500"
    mode_name = (
        "2 kishilik bellashuv" if mode == "pay_2" else "4 kishilik bellashuv"
    )
    subj_name = SUBJECTS.get(subj, "🌐 Aralash")

    text = (
        f"💳 <b>TO'LOV MA'LUMOTLARI</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎮 O'yin turi: <b>{mode_name}</b>\n"
        f"🏆 G'olib uchun yutuq: <b>{prize} so'm</b>\n"
        f"📚 Tanlangan fan: <b>{subj_name}</b>\n"
        f"💰 To'lov summasi: <b>{amount} so'm</b>\n\n"
        f"Quyidagi karta raqamiga to'lov qiling:\n"
        f"💳 Karta: <code>{KARTA_RAQAMI}</code>\n"
        f"👤 Karta egasi: <b>{KARTA_EGASI}</b>\n\n"
        f"📸 <b>To'lov qilgach, chekni skrinshot qilib shu yerga yuboring:</b>"
    )
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


# =========================================================================
# 🧾 CHEK YUKLASH: ADMIN G'OLIB CHEKINI YUKLASHI VA TASDIQLAB YUBORISHI
# =========================================================================
@router.message(F.photo | F.document)
async def handle_media_uploads(message: Message, state: FSMContext, bot: Bot):
    user_id = message.from_user.id
    current_state = await state.get_state()

    if (
        user_id == ADMIN_ID
        and current_state != GameStates.waiting_for_receipt.state
    ):
        payout_id = selected_payout_id.get(ADMIN_ID)
        async with aiosqlite.connect(DB_PATH) as db:
            if payout_id:
                cur = await db.execute(
                    "SELECT id, winner_id, winner_name, mode_label, prize FROM pending_payouts WHERE id = ? AND status != 'sent'",
                    (payout_id,),
                )
                row = await cur.fetchone()
            else:
                cur = await db.execute(
                    "SELECT id, winner_id, winner_name, mode_label, prize FROM pending_payouts WHERE status != 'sent' ORDER BY id DESC LIMIT 1"
                )
                row = await cur.fetchone()

            if not row:
                return await message.answer(
                    "⚠️ Hozircha karta raqamini yuborgan va to'lov kutayotgan g'olib topilmadi."
                )

            p_id, winner_id, winner_name, mode_label, prize = row
            f_id = (
                message.photo[-1].file_id
                if message.photo
                else message.document.file_id
            )
            f_type = "photo" if message.photo else "document"

            await db.execute(
                "UPDATE pending_payouts SET file_id = ?, file_type = ?, status = 'ready_to_send' WHERE id = ?",
                (f_id, f_type, p_id),
            )
            await db.commit()

        kb = InlineKeyboardBuilder()
        kb.button(
            text="📤 G'olibga to'lov chekini yuborish",
            callback_data=f"confirm_send_chk:{p_id}",
        )
        kb.button(
            text="❌ Bekor qilish", callback_data=f"cancel_send_chk:{p_id}"
        )
        kb.adjust(1)

        await message.reply(
            f"✅ <b>To'lov cheki yuklandi!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 Qabul qiluvchi g'olib: <b>{html.escape(winner_name)}</b> (ID: <code>{winner_id}</code>)\n"
            f"🎮 O'yin turi: <b>{mode_label}</b>\n"
            f"💰 Yutuq miqdori: <b>{prize:,} so'm</b>\n\n"
            f"👇 <b>Endi ushbu chekni g'olibga yuborish uchun pastdagi tugmani bosing:</b>",
            reply_markup=kb.as_markup(),
            parse_mode="HTML",
        )
        return

    data = await state.get_data()
    mode = data.get("mode")
    subj = data.get("subject")

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT pending_mode, pending_subject FROM users WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        if not mode:
            mode = row[0] if (row and row[0]) else "pay_2"
        if not subj:
            subj = row[1] if (row and row[1]) else "aralash"

        await db.execute(
            "UPDATE users SET status = 'receipt_sent' WHERE user_id = ?",
            (user_id,),
        )
        await db.commit()

    await state.clear()
    amount = "12,000" if mode == "pay_2" else "17,000"
    mode_label = "2 kishilik" if mode == "pay_2" else "4 kishilik"
    subj_name = SUBJECTS.get(subj, "🌐 Aralash")
    safe_fullname = html.escape(message.from_user.full_name or "Ishtirokchi")
    username_str = (
        f" (@{message.from_user.username})"
        if message.from_user.username
        else ""
    )

    admin_text = (
        f"🧾 <b>Yangi to'lov cheki keldi!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Ishtirokchi: <b>{safe_fullname}</b>{username_str}\n"
        f"🆔 ID: <code>{user_id}</code>\n"
        f"🎮 O'yin turi: <b>{mode_label}</b>\n"
        f"💰 To'lov summasi: <b>{amount} so'm</b>\n"
        f"📚 Tanlagan fani: <b>{subj_name}</b>\n\n"
        f"To'lovni tasdiqlaysizmi?"
    )
    builder = InlineKeyboardBuilder()
    builder.button(
        text="✅ Tasdiqlash", callback_data=f"approve:{mode}:{user_id}"
    )
    builder.button(text="❌ Rad etish", callback_data=f"reject:{user_id}")
    builder.adjust(2)

    try:
        if message.photo:
            await bot.send_photo(
                ADMIN_ID,
                message.photo[-1].file_id,
                caption=admin_text,
                reply_markup=builder.as_markup(),
                parse_mode="HTML",
            )
        elif message.document:
            await bot.send_document(
                ADMIN_ID,
                message.document.file_id,
                caption=admin_text,
                reply_markup=builder.as_markup(),
                parse_mode="HTML",
            )
        await message.answer(
            "⏳ <b>To'lov chekingiz adminga yuborildi!</b>\nAdmin tasdiqlashini kuting...",
            parse_mode="HTML",
        )
    except Exception as e:
        logging.error(f"Chekni adminga yuborishda xatolik: {e}")
        await message.answer(f"❌ Xatolik yuz berdi: {e}")


@router.callback_query(F.data.startswith("confirm_send_chk:"))
async def confirm_send_payout_chk(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Siz admin emassiz!", show_alert=True)

    p_id = int(callback.data.split(":")[1])
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT winner_id, winner_name, mode_label, prize, file_id, file_type, status FROM pending_payouts WHERE id = ?",
            (p_id,),
        )
        row = await cur.fetchone()
        if not row:
            return await callback.answer(
                "❌ Ma'lumot topilmadi!", show_alert=True
            )

        winner_id, winner_name, mode_label, prize, file_id, file_type, status = (
            row
        )
        if status == "sent":
            return await callback.answer(
                "⚠️ Bu chek allaqachon g'olibga yuborilgan!", show_alert=True
            )
        if not file_id:
            return await callback.answer(
                "⚠️ Avval chek rasmini yuklang!", show_alert=True
            )

        await db.execute(
            "UPDATE pending_payouts SET status = 'sent' WHERE id = ?", (p_id,)
        )
        await db.commit()

    selected_payout_id.pop(ADMIN_ID, None)

    win_caption = (
        f"🎉 <b>TABRIKLAYMIZ! YUTUG'INGIZ TO'LAB BERILDI!</b> 🎉\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎮 O'yin turi: <b>{mode_label}</b>\n"
        f"💰 O'tkazilgan yutuq: <b>{prize:,} so'm</b>\n"
        f"🧾 Admin tomonidan yuborilgan to'lov cheki ilova qilindi.\n\n"
        f"🔄 <i>Siz uchun o'yin yangidan boshlandi! Yana qatnashib g'olib bo'lishingiz mumkin:</i>"
    )
    staff = await is_cashier_or_admin(winner_id)
    try:
        if file_type == "photo":
            await bot.send_photo(
                winner_id,
                file_id,
                caption=win_caption,
                reply_markup=main_menu(staff),
                parse_mode="HTML",
            )
        else:
            await bot.send_document(
                winner_id,
                file_id,
                caption=win_caption,
                reply_markup=main_menu(staff),
                parse_mode="HTML",
            )

        await callback.answer("✅ Chek g'olibga yuborildi!")
        await callback.message.edit_text(
            f"✅ <b>To'lov cheki g'olibga ({html.escape(winner_name)} | ID: <code>{winner_id}</code>) muvaffaqiyatli yuborildi!</b>",
            parse_mode="HTML",
        )
    except Exception as e:
        logging.error(f"G'olibga to'lov chekini yuborishda xatolik: {e}")
        await callback.answer(f"❌ Xatolik: {e}", show_alert=True)


@router.callback_query(F.data.startswith("cancel_send_chk:"))
async def cancel_send_payout_chk(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    p_id = int(callback.data.split(":")[1])
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE pending_payouts SET file_id = '', file_type = '', status = 'waiting_upload' WHERE id = ?",
            (p_id,),
        )
        await db.commit()
    await callback.message.edit_text(
        "❌ <b>Chek yuborish bekor qilindi.</b> Boshqa chek rasmini yuklashingiz mumkin.",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(StateFilter(GameStates.waiting_for_receipt))
async def wrong_receipt_format(message: Message):
    if message.text and message.text.startswith("/"):
        return
    await message.answer(
        "⚠️ <b>Iltimos, to'lov chekining skrinshotini (rasm yoki fayl shaklida) yuboring!</b>",
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("approve:"))
async def approve_payment(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Siz admin emassiz!", show_alert=True)

    _, mode, user_id_str = callback.data.split(":")
    user_id = int(user_id_str)
    await callback.answer("✅ To'lov tasdiqlandi!")

    try:
        old_caption = callback.message.caption or "🧾 Chek"
        await callback.message.edit_caption(
            caption=old_caption + "\n\n✅ <b>TASDIQLANDI</b>",
            parse_mode="HTML",
            reply_markup=None,
        )
    except Exception:
        pass

    required_count = 2 if mode == "pay_2" else 4
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT pending_subject FROM users WHERE user_id = ?", (user_id,)
        )
        u_row = await cursor.fetchone()
        user_subj = u_row[0] if (u_row and u_row[0]) else "aralash"

        await db.execute(
            "INSERT INTO queues (user_id, mode, status, duel_id, subject) VALUES (?, ?, 'waiting', 0, ?)",
            (user_id, mode, user_subj),
        )
        await db.commit()

        cursor = await db.execute(
            "SELECT id, user_id, subject FROM queues WHERE mode = ? AND status = 'waiting' ORDER BY id ASC LIMIT ?",
            (mode, required_count),
        )
        waiting_rows = await cursor.fetchall()

    current_count = len(waiting_rows)
    remaining = required_count - current_count
    mode_label = "2 kishilik" if mode == "pay_2" else "4 kishilik"

    if current_count < required_count:
        wait_note = (
            "Ikkinchi ishtirokchi qo'shilishini kuting..."
            if mode == "pay_2"
            else f"Yana {remaining} ta ishtirokchi qo'shilishini kuting..."
        )
        try:
            await bot.send_message(
                user_id,
                f"✅ <b>To'lovingiz admin tomonidan tasdiqlandi!</b>\n"
                f"🎮 O'yin turi: <b>{mode_label}</b>\n"
                f"👥 Hozirgi ishtirokchilar: <b>{current_count}/{required_count}</b>\n"
                f"⏳ {wait_note}\n"
                f"Ishtirokchilar jamlanishi bilan o'yin avtomatik boshlanadi!",
                parse_mode="HTML",
            )
        except Exception as e:
            logging.warning(f"Ishtirokchiga tasdiq xabari yuborilmadi: {e}")
    else:
        queue_ids = [r[0] for r in waiting_rows]
        players = [r[1] for r in waiting_rows]
        subjects = [r[2] for r in waiting_rows]
        duel_id = random.randint(10000, 99999)

        async with aiosqlite.connect(DB_PATH) as db:
            placeholders = ",".join("?" * len(queue_ids))
            await db.execute(
                f"UPDATE queues SET status = 'playing', duel_id = ? WHERE id IN ({placeholders})",
                [duel_id] + queue_ids,
            )
            await db.commit()

        prize = 18000 if mode == "pay_2" else 25500
        asyncio.create_task(
            launch_3_question_duel(
                bot, duel_id, players, subjects, mode, prize
            )
        )


@router.callback_query(F.data.startswith("reject:"))
async def reject_payment(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer("Siz admin emassiz!", show_alert=True)

    user_id = int(callback.data.split(":")[1])
    await callback.answer("❌ Rad etildi!")
    try:
        old_caption = callback.message.caption or "🧾 Chek"
        await callback.message.edit_caption(
            caption=old_caption + "\n\n❌ <b>RAD ETILDI</b>",
            parse_mode="HTML",
            reply_markup=None,
        )
    except Exception:
        pass

    staff = await is_cashier_or_admin(user_id)
    try:
        await bot.send_message(
            user_id,
            "❌ <b>Kechirasiz, yuborgan chekingiz admin tomonidan rad etildi.</b>\nIltimos, to'lovni tekshirib qaytadan urinib ko'ring.",
            reply_markup=main_menu(staff),
            parse_mode="HTML",
        )
    except Exception as e:
        logging.warning(f"Rad etish xabari yuborilmadi: {e}")


# =========================================================================
# ⚔️ DUEL TIZIMI VA G'OLIBNI ANIQLASH
# =========================================================================
async def launch_3_question_duel(
    bot: Bot, duel_id: int, players: list, subjects: list, mode: str, prize: int
):
    s1 = subjects[0] if len(subjects) > 0 else "aralash"
    s2 = subjects[1] if len(subjects) > 1 else "aralash"
    s3 = subjects[2] if len(subjects) > 2 else "aralash"

    q1 = await get_fresh_question(players, subject=s1, difficulty="hard")
    q2 = await get_fresh_question(players, subject=s2, difficulty="hard")
    q3 = await get_fresh_question(players, subject=s3, difficulty="hard")

    duel_type_label = "2 kishilik" if mode == "pay_2" else "4 kishilik"

    active_duels[duel_id] = {
        "mode": mode,
        "duel_type": duel_type_label,
        "prize": prize,
        "questions": [q1, q2, q3],
        "players": {},
        "finished": False,
    }

    prep_text = (
        f"⚔️ <b>DIQQAT! {duel_type_label.upper()} BELLASHUV UCHUN BARCHA ISHTIROKCHILAR JAMLANDI!</b> ⚔️\n"
        f"🏆 Yutuq miqdori: <b>{prize:,} so'm</b>\n\n"
        f"📋 Sizga ketma-ket <b>3 ta savol</b> beriladi.\n"
        f"• Kim <b>eng ko'p savolga to'g'ri javob</b> bersa — g'olib bo'ladi!\n"
        f"• Agar to'g'ri javoblar teng bo'lib qolsa — <b>eng tez javob bergan</b> ishtirokchi yutadi!\n\n"
        f"⏳ <b>Bellashuv 5 soniyadan so'ng boshlanadi! Tayyor turing...</b>"
    )

    for idx, uid in enumerate(players):
        try:
            chat = await bot.get_chat(uid)
            p_name = chat.full_name or f"Ishtirokchi {idx + 1}"
        except Exception:
            p_name = f"Ishtirokchi {idx + 1}"

        active_duels[duel_id]["players"][uid] = {
            "name": p_name,
            "step": 0,
            "score": 0,
            "start_time": 0.0,
            "elapsed": 999.0,
            "done": False,
        }
        try:
            await bot.send_message(uid, prep_text, parse_mode="HTML")
        except Exception as e:
            logging.warning(f"Duel boshlanish xabari yuborilmadi ({uid}): {e}")

    await asyncio.sleep(5.0)

    now = time.monotonic()
    for uid in active_duels[duel_id]["players"].keys():
        active_duels[duel_id]["players"][uid]["start_time"] = now
        await send_duel_question(bot, duel_id, uid, 0)

    asyncio.create_task(duel_global_timeout(bot, duel_id))


async def send_duel_question(
    bot: Bot, duel_id: int, user_id: int, step_idx: int, edit_msg: Message = None
):
    duel = active_duels.get(duel_id)
    if not duel or duel["finished"]:
        return

    q = duel["questions"][step_idx]
    options = [q["opt1"], q["opt2"], q["opt3"], q["opt4"]]
    random.shuffle(options)
    correct_text = q[f"opt{q['correct_opt']}"]

    builder = InlineKeyboardBuilder()
    for opt in options:
        is_correct = 1 if opt == correct_text else 0
        builder.button(
            text=opt, callback_data=f"duel_ans:{duel_id}:{step_idx}:{is_correct}"
        )
    builder.adjust(2)

    text = (
        f"⚔️ <b>{duel['duel_type'].upper()} BELLASHUV: {step_idx + 1}/3-SAVOL</b>\n"
        f"🏆 Yutuq: <b>{duel['prize']:,} so'm</b>\n\n"
        f"❓ {html.escape(q['question'])}"
    )
    try:
        if edit_msg:
            await edit_msg.edit_text(
                text, reply_markup=builder.as_markup(), parse_mode="HTML"
            )
        else:
            await bot.send_message(
                user_id, text, reply_markup=builder.as_markup(), parse_mode="HTML"
            )
    except Exception as e:
        logging.warning(f"Duel savolini yuborishda xatolik ({user_id}): {e}")


@router.callback_query(F.data.startswith("duel_ans:"))
async def handle_duel_answer(callback: CallbackQuery, bot: Bot):
    parts = callback.data.split(":")
    duel_id = int(parts[1])
    step_idx = int(parts[2])
    is_correct = parts[3] == "1"
    user_id = callback.from_user.id

    duel = active_duels.get(duel_id)
    if not duel or duel["finished"] or user_id not in duel["players"]:
        return await callback.answer(
            "⚠️ Bu bellashuv yakunlangan!", show_alert=True
        )

    p_data = duel["players"][user_id]
    if p_data["done"] or p_data["step"] != step_idx:
        return await callback.answer("⚠️ Bu savolga javob berib bo'lgansiz!")

    await callback.answer("✅ To'g'ri!" if is_correct else "❌ Xato!")

    if is_correct:
        p_data["score"] += 1
    p_data["step"] += 1

    if p_data["step"] < 3:
        await send_duel_question(
            bot, duel_id, user_id, p_data["step"], edit_msg=callback.message
        )
    else:
        p_data["elapsed"] = round(time.monotonic() - p_data["start_time"], 2)
        p_data["done"] = True

        all_done = all(p["done"] for p in duel["players"].values())
        if all_done:
            await finalize_duel(bot, duel_id)
        else:
            try:
                await callback.message.edit_text(
                    f"🏁 <b>Siz barcha 3 ta savolga javob berdingiz!</b>\n\n"
                    f"📊 To'g'ri javoblar: <b>{p_data['score']}/3 ta</b>\n"
                    f"⏱ Sarflangan vaqt: <b>{p_data['elapsed']} soniya</b>\n\n"
                    f"⏳ Boshqa ishtirokchilar tugatishini kuting, hozir g'olib e'lon qilinadi...",
                    parse_mode="HTML",
                )
            except Exception:
                pass


async def duel_global_timeout(bot: Bot, duel_id: int):
    await asyncio.sleep(60.0)
    duel = active_duels.get(duel_id)
    if duel and not duel["finished"]:
        await finalize_duel(bot, duel_id)


async def finalize_duel(bot: Bot, duel_id: int):
    duel = active_duels.get(duel_id)
    if not duel or duel["finished"]:
        return
    duel["finished"] = True

    ranking = sorted(
        duel["players"].items(),
        key=lambda item: (-item[1]["score"], item[1]["elapsed"]),
    )

    winner_id, winner_info = ranking[0]
    prize = duel["prize"]
    duel_type = duel["duel_type"]
    mode = duel["mode"]

    if len(ranking) > 1 and ranking[0][1]["score"] == ranking[1][1]["score"]:
        win_reason_text = (
            f"⚡ <b>G'oliblik sababi:</b> Ishtirokchilar bir xil (<b>{winner_info['score']}/3 ta</b>) to'g'ri javob topganligi sababli, "
            f"savollarga <b>eng tez javob berganligi ({winner_info['elapsed']} soniya)</b> hisobiga g'olib bo'ldi!"
        )
        short_reason = "Tezlik hisobiga (ballar teng)"
    else:
        win_reason_text = (
            f"🎯 <b>G'oliblik sababi:</b> Raqiblariga qaraganda <b>eng ko'p savolga to'g'ri javob berganligi "
            f"({winner_info['score']}/3 ta to'g'ri, {winner_info['elapsed']} soniya)</b> sababli g'olib bo'ldi!"
        )
        short_reason = "Ko'p to'g'ri javob hisobiga"

    medals = ["🥇", "🥈", "🥉", "4️⃣"]
    board_lines = []
    for idx, (uid, info) in enumerate(ranking):
        medal = medals[idx] if idx < len(medals) else "▫️"
        time_str = f"{info['elapsed']} sek" if info["done"] else "vaqt tugadi"
        board_lines.append(
            f"{medal} <b>{html.escape(info['name'])}</b> — {info['score']}/3 ta ({time_str})"
        )
    leaderboard_text = "\n".join(board_lines)

    now_str = datetime.now(UZ_TZ).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM queues WHERE duel_id = ?", (duel_id,))
        await db.execute(
            "UPDATE users SET status = ? WHERE user_id = ?",
            (f"won:{mode}:{prize}", winner_id),
        )
        for uid, _ in ranking[1:]:
            await db.execute(
                "UPDATE users SET status = 'none' WHERE user_id = ?", (uid,)
            )
        await db.execute(
            "INSERT INTO completed_duels (duel_id, mode, winner_id, prize, win_reason, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (duel_id, mode, winner_id, prize, short_reason, now_str),
        )
        await db.commit()

    winner_msg = (
        f"🎉 <b>TABRIKLAYMIZ! SIZ {duel_type.upper()} BELLASHUVDA G'OLIB BO'LDINGIZ!</b> 🎉\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{win_reason_text}\n\n"
        f"📊 <b>Yakuniy jadval:</b>\n{leaderboard_text}\n\n"
        f"💰 Yutug'ingiz: <b>{prize:,} so'm!</b>\n\n"
        f"💳 <b>Yutuqni qabul qilish uchun plastik karta raqamingizni (va karta egasi ismini) yozib yuboring:</b>"
    )
    try:
        await bot.send_message(winner_id, winner_msg, parse_mode="HTML")
    except Exception as e:
        logging.warning(f"G'olibga xabar yuborilmadi ({winner_id}): {e}")

    for uid, info in ranking[1:]:
        staff = await is_cashier_or_admin(uid)
        loser_msg = (
            f"🏁 <b>{duel_type.upper()} BELLASHUV YAKUNLANDI</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏆 G'olib: <b>{html.escape(winner_info['name'])}</b>\n"
            f"{win_reason_text}\n\n"
            f"📊 <b>Yakuniy jadval:</b>\n{leaderboard_text}\n\n"
            f"🔄 <i>Siz uchun o'yin yangidan boshlandi! Quyidagi menyu orqali yana bellashuvda qatnashishingiz mumkin:</i>"
        )
        try:
            await bot.send_message(
                uid, loser_msg, reply_markup=main_menu(staff), parse_mode="HTML"
            )
        except Exception as e:
            logging.warning(f"Ishtirokchiga yakuniy xabar yuborilmadi ({uid}): {e}")

    active_duels.pop(duel_id, None)


# =========================================================================
# 💳 G'OLIB KARTA RAQAMI VA MATNLI BUYRUQLAR HANDLERI
# =========================================================================
@router.message(F.text & ~F.text.startswith("/"))
async def handle_text_inputs(message: Message, state: FSMContext, bot: Bot):
    user_id = message.from_user.id
    text = message.text.strip()
    current_state = await state.get_state()

    if (
        user_id == ADMIN_ID
        and current_state == GameStates.adding_single_question.state
    ):
        await state.clear()
        parts = [p.strip() for p in text.split("|")]
        if len(parts) != 5:
            return await message.answer(
                "❌ Format xato! Quyidagicha yuboring:\n<code>Savol | To'g'ri javob | Xato1 | Xato2 | Xato3</code>",
                parse_mode="HTML",
            )
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT OR REPLACE INTO questions (question, opt1, opt2, opt3, opt4, correct_opt, subject, difficulty) VALUES (?, ?, ?, ?, ?, 1, 'aralash', 'hard')",
                parts,
            )
            await db.commit()
        return await message.answer(
            "✅ Yangi savol bazaga qo'shildi!",
            reply_markup=admin_questions_sub_kb(),
        )

    if (
        user_id == ADMIN_ID
        and current_state == GameStates.adding_bulk_questions.state
    ):
        await state.clear()
        added = 0
        async with aiosqlite.connect(DB_PATH) as db:
            for line in text.split("\n"):
                parts = [p.strip() for p in line.split("|")]
                if len(parts) == 5:
                    await db.execute(
                        "INSERT OR REPLACE INTO questions (question, opt1, opt2, opt3, opt4, correct_opt, subject, difficulty) VALUES (?, ?, ?, ?, ?, 1, 'aralash', 'hard')",
                        parts,
                    )
                    added += 1
            await db.commit()
        return await message.answer(
            f"✅ Jami {added} ta yangi savol bazaga qo'shildi!",
            reply_markup=admin_questions_sub_kb(),
        )

    if (
        current_state == GameStates.checking_voucher_code.state
        or text.upper().startswith("JKR-")
    ):
        if await is_cashier_or_admin(user_id):
            await state.clear()
            res = await redeem_voucher_by_code(text, user_id)
            return await message.answer(res, parse_mode="HTML")

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT status FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()

    if row and row[0] and row[0].startswith("won:"):
        _, mode_code, prize_str = row[0].split(":")
        prize_int = int(prize_str)
        duel_mode_label = (
            "2 kishilik bellashuv"
            if mode_code == "pay_2"
            else "4 kishilik bellashuv"
        )
        winner_name = message.from_user.full_name or "G'olib"
        now_str = datetime.now(UZ_TZ).strftime("%Y-%m-%d %H:%M:%S")

        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE users SET status = 'none' WHERE user_id = ?", (user_id,)
            )
            cur = await db.execute(
                "INSERT INTO pending_payouts (winner_id, winner_name, mode_label, prize, card_info, status, created_at) VALUES (?, ?, ?, ?, ?, 'waiting_upload', ?)",
                (
                    user_id,
                    winner_name,
                    duel_mode_label,
                    prize_int,
                    text,
                    now_str,
                ),
            )
            payout_id = cur.lastrowid
            await db.commit()

        selected_payout_id[ADMIN_ID] = payout_id

        safe_name = html.escape(winner_name)
        username_str = (
            f" (@{message.from_user.username})"
            if message.from_user.username
            else ""
        )
        safe_card = html.escape(text)

        await bot.send_message(
            ADMIN_ID,
            f"💳 <b>G'OLIB KARTA RAQAMINI YUBORDI!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 G'olib: <a href='tg://user?id={user_id}'>{safe_name}</a>{username_str}\n"
            f"🆔 ID: <code>{user_id}</code>\n"
            f"🎮 G'olib bo'lgan o'yini: <b>{duel_mode_label}</b>\n"
            f"💰 To'lanadigan yutuq: <b>{prize_int:,} so'm</b>\n"
            f"💳 Karta raqami: <code>{safe_card}</code>\n\n"
            f"📎 <b>1-qadam:</b> Pulni o'tkazgach, pastdagi <b>skrepka (📎)</b> belgisini bosib to'lov cheki skrinshotini shu yerga yuklang.\n"
            f"📤 <b>2-qadam:</b> Chek yuklangach, chiqadigan <b>«📤 G'olibga to'lov chekini yuborish»</b> tugmasini bosing!",
            parse_mode="HTML",
        )

        staff = await is_cashier_or_admin(user_id)
        await message.answer(
            "✅ <b>Karta raqamingiz adminga yuborildi!</b>\n"
            "Admin yutuqni kartangizga o'tkazib, to'lov chekini sizga yuboradi.\n\n"
            "🔄 <i>Siz uchun o'yin yangidan boshlandi:</i>",
            reply_markup=main_menu(staff),
            parse_mode="HTML",
        )


# --- SAVOLLAR VA O'YIN BOSHQARUVI SUB-HANDLERLARI ---
@router.callback_query(F.data == "admin_add_one")
async def admin_add_one_cb(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    await state.set_state(GameStates.adding_single_question)
    await callback.message.answer(
        "✍️ Yangi savolni quyidagi formatda yuboring:\n"
        "<code>Savol matni | To'g'ri javob | Xato1 | Xato2 | Xato3</code>",
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin_add_bulk")
async def admin_add_bulk_cb(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    await state.set_state(GameStates.adding_bulk_questions)
    await callback.message.answer(
        "📥 Har bir qatorda bittadan savolni quyidagi formatda yuboring:\n"
        "<code>Savol | To'g'ri javob | Xato1 | Xato2 | Xato3</code>",
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "admin_auto_gen")
async def admin_auto_gen_cb(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    added = 0
    async with aiosqlite.connect(DB_PATH) as db:
        for _ in range(50):
            subj = random.choice(list(SUBJECTS.keys()))
            diff = random.choice(["easy", "hard"])
            dq = generate_subject_question(subj, diff)
            cursor = await db.execute(
                "INSERT OR IGNORE INTO questions (question, opt1, opt2, opt3, opt4, correct_opt, subject, difficulty) VALUES (?,?,?,?,?,1,?,?)",
                (
                    dq["question"],
                    dq["opt1"],
                    dq["opt2"],
                    dq["opt3"],
                    dq["opt4"],
                    dq["subject"],
                    dq["difficulty"],
                ),
            )
            if cursor.rowcount > 0:
                added += 1
        await db.commit()
    await callback.answer(
        f"⚡ Bazaga {added} ta yangi savol qo'shildi!", show_alert=True
    )
    await admin_game_manage_cb(callback)


@router.callback_query(F.data == "admin_reset_seen")
async def admin_reset_seen_cb(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM user_seen_questions")
        await db.commit()
    await callback.answer("✅ Savollar tarixi yangilandi!", show_alert=True)


@router.callback_query(F.data == "admin_clear_queue")
async def admin_clear_queue_cb(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM queues")
        await db.commit()
    await callback.answer("🧹 Navbat to'liq tozalandi!", show_alert=True)
    await admin_game_manage_cb(callback)


async def auto_daily_report(bot: Bot):
    while True:
        now = datetime.now(UZ_TZ)
        target = now.replace(hour=21, minute=0, second=0, microsecond=0)
        if now >= target:
            target += timedelta(days=1)
        wait_seconds = (target - now).total_seconds()
        await asyncio.sleep(wait_seconds)

        try:
            report_text = await build_daily_report_text()
            await bot.send_message(
                ADMIN_ID,
                f"🕘 <b>KECHKI AVTOMATIK HISOBOT (21:00)</b>\n\n{report_text}",
                reply_markup=bosh_admin_kb(),
                parse_mode="HTML",
            )
        except Exception as e:
            logging.warning(f"Avto-hisobot yuborishda xatolik: {e}")


# =========================================================================
# 🌐 WEB SERVER VA ISHGA TUSHIRISH
# =========================================================================
async def handle(request):
    return web.Response(text="Joker Loto Bot 24/7 ishlayapti! 🤖")


async def web_server():
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    await init_db()
    bot = Bot(token=TOKEN)
    try:
        await bot.delete_webhook(drop_pending_updates=True)
    except Exception as e:
        logging.warning(f"Webhook o'chirishda xatolik: {e}")
    dp = Dispatcher()
    dp.include_router(router)
    asyncio.create_task(web_server())
    asyncio.create_task(auto_daily_report(bot))
    logging.info("🤖 Joker Bot Bosh Admin paneli bilan ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
