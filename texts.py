"""
Every message the bot sends, in English, Arabic and Urdu.
Arabic and Urdu drafts: have a native speaker check them before real farmers see them.
"""

from datetime import date

CHOOSE_LANG = "Choose your language\nاختر لغتك\nزبان منتخب کریں"

TEXTS = {
    "en": {
        "ask_location": "Where is your farm? Tap 📎 → Location, then send your current location or move the map to the farm and send that spot. We use it to get your local weather.",
        "bad_location": "I didn't get a location. Send it from 📎 → Location, or type it like: 23.13, 53.77",
        "ask_palms": "How many palm trees do you water? (send a number)",
        "bad_number": "Please send just a number, for example: 200",
        "ask_method": "How do you water the palms?",
        "ask_bucket": "Quick bucket test (1 minute): with the pump on, how many seconds does one palm's water take to fill a 10-liter bucket? This turns the water your palms need into exact pump minutes. Not now? Tap \"Don't know\".",
        "ask_usual": "How many minutes do you usually run the pump each day? (send a number)",
        "ask_ec": "Dip the EC (salt) meter in the well water. What number does it show? Send the number, or tap Skip if you don't have a meter yet.",
        "setup_done": "Setup complete ✅ Every evening at 6 pm you will get tomorrow's pump time. Send HELP to see the options.",
        "ec_saved": "Salt reading saved: {ec} dS/m.",
        "ec_default": "No reading yet, so I am using a typical Liwa value of {ec} dS/m. When you have a meter, send EC and the number, for example: EC 7.5",
        "help": "PLAN – tomorrow's pump time\nEC 7.5 – send a new salt reading\nBUCKET 40 – redo the bucket test (seconds)\nSAVED – water saved this week\nCHECK – see from space if part of your farm is fading\n👍 or DONE – tell us you watered\nWORKER 0501234567 – add a farm worker (gets voice messages)\nWORKERS – list workers, REMOVE 0501234567 – remove one\nRESET – start setup again",
        "tomorrow": "Tomorrow ({day}): run the pump {min} per palm.",
        "tomorrow_flush": "Tomorrow ({day}) is salt-flush day: run the pump {total} per palm ({extra} more than usual) to wash salt below the roots.",
        "next_flush": "Next salt flush: {day}, {total}.",
        "salty": "Your well water is salty ({ec} dS/m): this plan protects about {y}% of the harvest.",
        "ask_done": "Send 👍 after watering.",
        "thanks_done": "Thank you! 🌴",
        "saved": "This week: about {saved} liters saved for the whole farm ({pct}% less than your usual {usual} a day).",
        "needs_more": "This week your palms need about {more} liters more than your usual pump time, to keep salt away from the roots.",
        "no_usual": "I don't know your usual pump time yet. Send RESET to set up again.",
        "no_forecast": "Sorry, there is no weather forecast for tomorrow yet. Please try again later.",
        "weather_down": "Sorry, the weather service is not reachable right now. Please try again soon.",
        "too_salty": "Your well water ({ec} dS/m) is too salty for date palms, even with extra flushing. Please ask an agricultural advisor about a less salty water source or blending.",
        "workers_whatsapp_only": "Adding workers only works on WhatsApp for now.",
        "check_confirm": "🛰️ Is this your farm? The white square is my guess for {palms} palms.",
        "check_move": "Stand in the middle of your palms and send your location: 📎 → Location. You can also move the map to the spot and send it.",
        "check_look": "⚠️ Look here first: the {zone} of your farm.\nIt is about {pct}% less green than at this time last year. The rest of the farm changed less.\n📍 {link}\n\nIf you didn't clear it yourself, check:\n1) blocked bubblers or drippers\n2) a broken pipe, or water not reaching the end of the line\n3) white salt on the soil\n\nA satellite can see that something changed, not why.",
        "check_paler": "⚠️ Your whole farm is about {pct}% less green than at this time last year, with no single worst spot. Check the pump and the well's salt, then send the new reading, for example: EC 7.5",
        "check_steady": "✅ No part of your farm stands out. It looks about as green as at this time last year.\n\nPalms fade slowly, so check again in a few weeks.",
        "check_small": "🤷 I can't tell. Your farm is too small for the satellite, which needs about 60 palms or more.",
        "check_not_green": "🤷 I can't tell. I don't see enough green here, so the pin may be off your palms.\n\n",
        "check_no_images": "🤷 I can't tell right now: I couldn't get enough clear satellite pictures. Please try again later.",
        "unknown": "Sorry, I didn't understand. Send HELP to see the options.",
    },
    "ar": {
        "ask_location": "أين مزرعتك؟ اضغط 📎 ثم «الموقع»، وأرسل موقعك الحالي أو حرّك الخريطة إلى المزرعة وأرسل ذلك المكان. نستخدمه لمعرفة طقس منطقتك.",
        "bad_location": "لم يصلني الموقع. أرسله من 📎 ← الموقع، أو اكتبه هكذا: 23.13, 53.77",
        "ask_palms": "كم نخلة تسقي؟ (أرسل رقماً)",
        "bad_number": "أرسل رقماً فقط، مثل: 200",
        "ask_method": "كيف تسقي النخيل؟",
        "ask_bucket": "اختبار الدلو (دقيقة واحدة): والمضخة تعمل، كم ثانية يحتاج ماء نخلة واحدة ليملأ دلواً سعته 10 لترات؟ هذا يحوّل حاجة النخيل من الماء إلى دقائق تشغيل دقيقة. لست متأكداً؟ اضغط «لا أعرف».",
        "ask_usual": "كم دقيقة تشغّل المضخة عادةً كل يوم؟ (أرسل رقماً)",
        "ask_ec": "اغمس جهاز قياس الملوحة (EC) في ماء البئر. ما الرقم الذي يظهر؟ أرسل الرقم، أو اضغط «تخطي» إذا لم يكن لديك جهاز بعد.",
        "setup_done": "تم التسجيل ✅ كل مساء الساعة 6 ستصلك مدة تشغيل المضخة لليوم التالي. أرسل «مساعدة» لعرض الخيارات.",
        "ec_saved": "تم حفظ قراءة الملوحة: {ec} dS/m.",
        "ec_default": "لا توجد قراءة بعد، لذلك نستخدم قيمة معتادة في ليوا: {ec} dS/m. عندما يتوفر الجهاز أرسل EC والرقم، مثل: EC 7.5",
        "help": "خطة – مدة تشغيل المضخة غداً\nEC 7.5 – إرسال قراءة ملوحة جديدة\nدلو 40 – إعادة اختبار الدلو (بالثواني)\nتوفير – الماء الذي وفّرته هذا الأسبوع\nفحص – هل يضعف جزء من مزرعتك؟ (من القمر الصناعي)\n👍 أو تم – أخبرنا أنك سقيت\nعامل 0501234567 – إضافة عامل (تصله رسائل صوتية)\nWORKERS – قائمة العمال، REMOVE 0501234567 – حذف عامل\nRESET – إعادة التسجيل",
        "tomorrow": "غداً ({day}): شغّل المضخة {min} لكل نخلة.",
        "tomorrow_flush": "غداً ({day}) يوم غسيل الملح: شغّل المضخة {total} لكل نخلة ({extra} زيادة عن المعتاد) لإبعاد الملح عن الجذور.",
        "next_flush": "غسيل الملح القادم: {day}، {total}.",
        "salty": "ماء البئر مالح ({ec} dS/m): هذه الخطة تحمي حوالي {y}% من المحصول.",
        "ask_done": "أرسل 👍 بعد السقي.",
        "thanks_done": "شكراً لك! 🌴",
        "saved": "هذا الأسبوع: توفير حوالي {saved} لتر للمزرعة كلها ({pct}% أقل من المعتاد {usual} يومياً).",
        "needs_more": "هذا الأسبوع يحتاج النخيل حوالي {more} لتر أكثر من تشغيلك المعتاد، لإبعاد الملح عن الجذور.",
        "no_usual": "لا أعرف مدة التشغيل المعتادة بعد. أرسل RESET لإعادة التسجيل.",
        "no_forecast": "عذراً، لا تتوفر توقعات الطقس لغدٍ بعد. حاول لاحقاً.",
        "weather_down": "عذراً، خدمة الطقس غير متاحة الآن. حاول بعد قليل.",
        "too_salty": "ماء البئر ({ec} dS/m) مالح جداً للنخيل حتى مع الغسيل الإضافي. يُرجى استشارة مرشد زراعي حول مصدر ماء أقل ملوحة أو خلط المياه.",
        "workers_whatsapp_only": "إضافة العمال متاحة على واتساب فقط حالياً.",
        "check_confirm": "🛰️ هل هذه مزرعتك؟ المربع الأبيض هو تقديري لمساحة {palms} نخلة.",
        "check_move": "قف في وسط النخيل وأرسل موقعك: 📎 ← الموقع. ويمكنك أيضاً تحريك الخريطة إلى المكان وإرساله.",
        "check_look": "⚠️ ابدأ من هنا: {zone} من مزرعتك.\nخضرتها أقل بحوالي {pct}% من نفس الوقت في العام الماضي، وباقي المزرعة تغيّر أقل.\n📍 {link}\n\nإذا لم تُزل النخيل من هنا بنفسك، فافحص:\n1) انسداد النافورات أو النقاطات\n2) أنبوباً مكسوراً، أو ماءً لا يصل إلى آخر الخط\n3) ملحاً أبيض على التربة\n\nالقمر الصناعي يرى أن شيئاً تغيّر، لكنه لا يعرف السبب.",
        "check_paler": "⚠️ خضرة مزرعتك كلها أقل بحوالي {pct}% من نفس الوقت في العام الماضي، ولا يوجد مكان واحد أسوأ من غيره. افحص المضخة وملوحة البئر، ثم أرسل القراءة الجديدة، مثل: EC 7.5",
        "check_steady": "✅ لا يوجد جزء ملفت في مزرعتك. خضرتها قريبة من نفس الوقت في العام الماضي.\n\nالنخيل يضعف ببطء، فافحص مرة أخرى بعد بضعة أسابيع.",
        "check_small": "🤷 لا أستطيع أن أحدد. مزرعتك صغيرة على القمر الصناعي، فهو يحتاج إلى حوالي 60 نخلة أو أكثر.",
        "check_not_green": "🤷 لا أستطيع أن أحدد. لا أرى خضرة كافية هنا، فقد يكون الموقع بعيداً عن النخيل.\n\n",
        "check_no_images": "🤷 لا أستطيع أن أحدد الآن: لم أحصل على صور واضحة كافية من القمر الصناعي. حاول لاحقاً.",
        "unknown": "عذراً، لم أفهم. أرسل «مساعدة» لعرض الخيارات.",
    },
    "ur": {
        "ask_location": "آپ کا فارم کہاں ہے؟ 📎 دبائیں، پھر Location، اور اپنی موجودہ لوکیشن بھیجیں یا نقشے کو فارم تک لے جا کر وہ جگہ بھیجیں۔ ہم اس سے آپ کے علاقے کا موسم معلوم کرتے ہیں۔",
        "bad_location": "لوکیشن نہیں ملی۔ 📎 ← Location سے بھیجیں، یا اس طرح لکھیں: 23.13, 53.77",
        "ask_palms": "آپ کھجور کے کتنے درختوں کو پانی دیتے ہیں؟ (نمبر بھیجیں)",
        "bad_number": "صرف نمبر بھیجیں، جیسے: 200",
        "ask_method": "آپ درختوں کو پانی کیسے دیتے ہیں؟",
        "ask_bucket": "بالٹی ٹیسٹ (ایک منٹ): پمپ چلا کر ایک درخت کا پانی 10 لیٹر کی بالٹی کتنے سیکنڈ میں بھرتا ہے؟ اس سے درختوں کی پانی کی ضرورت پمپ کے درست منٹوں میں بدلتی ہے۔ ابھی نہیں؟ «معلوم نہیں» دبائیں۔",
        "ask_usual": "آپ عام طور پر روزانہ پمپ کتنے منٹ چلاتے ہیں؟ (نمبر بھیجیں)",
        "ask_ec": "EC (نمک) میٹر کو کنویں کے پانی میں ڈبوئیں۔ کون سا نمبر نظر آتا ہے؟ نمبر بھیجیں، یا اگر ابھی میٹر نہیں ہے تو «نہیں» دبائیں۔",
        "setup_done": "رجسٹریشن مکمل ✅ ہر شام 6 بجے آپ کو اگلے دن پمپ چلانے کا وقت ملے گا۔ آپشنز کے لیے «مدد» بھیجیں۔",
        "ec_saved": "نمک کی ریڈنگ محفوظ ہو گئی: {ec} dS/m۔",
        "ec_default": "ابھی کوئی ریڈنگ نہیں، اس لیے لیوا کی عام قیمت {ec} dS/m استعمال ہو رہی ہے۔ میٹر ملنے پر EC اور نمبر بھیجیں، جیسے: EC 7.5",
        "help": "پلان – کل پمپ چلانے کا وقت\nEC 7.5 – نمک کی نئی ریڈنگ\nبالٹی 40 – بالٹی ٹیسٹ دوبارہ (سیکنڈ)\nبچت – اس ہفتے کتنا پانی بچا\nچیک – کیا فارم کا کوئی حصہ کمزور ہو رہا ہے؟ (سیٹلائٹ سے)\n👍 یا ہو گیا – بتائیں کہ پانی دے دیا\nورکر 0501234567 – مزدور شامل کریں (اسے آواز والے پیغام ملیں گے)\nWORKERS – مزدوروں کی فہرست، REMOVE 0501234567 – ہٹائیں\nRESET – دوبارہ رجسٹریشن",
        "tomorrow": "کل ({day}): ہر درخت کے لیے پمپ {min} چلائیں۔",
        "tomorrow_flush": "کل ({day}) نمک دھونے کا دن ہے: ہر درخت کے لیے پمپ {total} چلائیں (عام دن سے {extra} زیادہ) تاکہ نمک جڑوں سے نیچے چلا جائے۔",
        "next_flush": "اگلی نمک دھلائی: {day}، {total}۔",
        "salty": "کنویں کا پانی نمکین ہے ({ec} dS/m): یہ پلان تقریباً {y}% فصل کو بچاتا ہے۔",
        "ask_done": "پانی دینے کے بعد 👍 بھیجیں۔",
        "thanks_done": "شکریہ! 🌴",
        "saved": "اس ہفتے: پورے فارم کے لیے تقریباً {saved} لیٹر پانی بچا (آپ کے عام {usual} روزانہ سے {pct}% کم)۔",
        "needs_more": "اس ہفتے درختوں کو آپ کے عام وقت سے تقریباً {more} لیٹر زیادہ پانی چاہیے، تاکہ نمک جڑوں سے دور رہے۔",
        "no_usual": "مجھے ابھی آپ کا عام پمپ وقت معلوم نہیں۔ دوبارہ رجسٹریشن کے لیے RESET بھیجیں۔",
        "no_forecast": "معذرت، کل کے موسم کی پیشگوئی ابھی دستیاب نہیں۔ بعد میں کوشش کریں۔",
        "weather_down": "معذرت، موسم کی سروس ابھی دستیاب نہیں۔ تھوڑی دیر بعد کوشش کریں۔",
        "too_salty": "کنویں کا پانی ({ec} dS/m) کھجور کے لیے بہت نمکین ہے، زیادہ دھلائی کے ساتھ بھی۔ کم نمکین پانی یا پانی ملانے کے بارے میں زرعی ماہر سے مشورہ کریں۔",
        "workers_whatsapp_only": "مزدور شامل کرنا ابھی صرف واٹس ایپ پر ممکن ہے۔",
        "check_confirm": "🛰️ کیا یہ آپ کا فارم ہے؟ سفید چوکور {palms} درختوں کے لیے میرا اندازہ ہے۔",
        "check_move": "اپنے درختوں کے درمیان کھڑے ہو کر لوکیشن بھیجیں: 📎 ← Location۔ آپ نقشے کو اس جگہ لے جا کر بھی بھیج سکتے ہیں۔",
        "check_look": "⚠️ پہلے یہاں دیکھیں: آپ کے فارم کا {zone}۔\nیہ پچھلے سال اسی وقت سے تقریباً {pct}% کم سبز ہے۔ باقی فارم کم بدلا ہے۔\n📍 {link}\n\nاگر آپ نے یہ جگہ خود صاف نہیں کی تو دیکھیں:\n1) بند ببلر یا ڈرپر\n2) ٹوٹا ہوا پائپ، یا لائن کے آخر تک پانی نہ پہنچنا\n3) مٹی پر سفید نمک\n\nسیٹلائٹ تبدیلی دیکھ سکتا ہے، وجہ نہیں۔",
        "check_paler": "⚠️ آپ کا پورا فارم پچھلے سال اسی وقت سے تقریباً {pct}% کم سبز ہے، کوئی ایک جگہ زیادہ خراب نہیں۔ پمپ اور کنویں کا نمک چیک کریں، پھر نئی ریڈنگ بھیجیں، جیسے: EC 7.5",
        "check_steady": "✅ آپ کے فارم کا کوئی حصہ الگ نظر نہیں آتا۔ یہ تقریباً پچھلے سال اسی وقت جتنا سبز ہے۔\n\nکھجور کے درخت آہستہ کمزور ہوتے ہیں، اس لیے چند ہفتوں بعد دوبارہ چیک کریں۔",
        "check_small": "🤷 میں بتا نہیں سکتا۔ آپ کا فارم سیٹلائٹ کے لیے بہت چھوٹا ہے، اسے تقریباً 60 یا زیادہ درخت چاہییں۔",
        "check_not_green": "🤷 میں بتا نہیں سکتا۔ یہاں کافی سبزہ نظر نہیں آتا، شاید لوکیشن درختوں پر نہیں ہے۔\n\n",
        "check_no_images": "🤷 ابھی نہیں بتا سکتا: سیٹلائٹ کی کافی صاف تصویریں نہیں ملیں۔ بعد میں کوشش کریں۔",
        "unknown": "معذرت، سمجھ نہیں آیا۔ آپشنز کے لیے «مدد» بھیجیں۔",
    },
}

# Parts of the farm, for the CHECK reply
ZONES = {
    "en": {"nw": "north-west corner", "n": "north side", "ne": "north-east corner", "w": "west side", "middle": "middle",
           "e": "east side", "sw": "south-west corner", "s": "south side", "se": "south-east corner"},
    "ar": {"nw": "الزاوية الشمالية الغربية", "n": "الجهة الشمالية", "ne": "الزاوية الشمالية الشرقية",
           "w": "الجهة الغربية", "middle": "المنطقة الوسطى", "e": "الجهة الشرقية",
           "sw": "الزاوية الجنوبية الغربية", "s": "الجهة الجنوبية", "se": "الزاوية الجنوبية الشرقية"},
    "ur": {"nw": "شمال مغربی کونا", "n": "شمالی حصہ", "ne": "شمال مشرقی کونا", "w": "مغربی حصہ",
           "middle": "درمیانی حصہ", "e": "مشرقی حصہ", "sw": "جنوب مغربی کونا", "s": "جنوبی حصہ",
           "se": "جنوب مشرقی کونا"},
}

# Monday first, matching date.weekday()
DAYS = {
    "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    "ar": ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"],
    "ur": ["پیر", "منگل", "بدھ", "جمعرات", "جمعہ", "ہفتہ", "اتوار"],
}


def t(lang: str, key: str, **values) -> str:
    return TEXTS.get(lang, TEXTS["en"])[key].format(**values)


def day_label(iso: str, lang: str) -> str:
    """'Sun 13/12' style, numbers as digits so every language reads them the same."""
    d = date.fromisoformat(iso)
    return f"{DAYS.get(lang, DAYS['en'])[d.weekday()]} {d.day}/{d.month}"


# --- Minutes, with correct grammar ---------------------------------------------

def minutes(n: int, lang: str) -> str:
    if lang == "ar":
        if n == 1:
            return "دقيقة واحدة"
        if n == 2:
            return "دقيقتان"
        return f"{n} دقائق" if 3 <= n % 100 <= 10 else f"{n} دقيقة"
    if lang == "ur":
        return f"{n} منٹ"
    return f"{n} min"


def spoken_minutes(n: int, lang: str) -> str:
    if lang == "en":
        return f"{n} minute" if n == 1 else f"{n} minutes"
    return minutes(n, lang)


# --- Owner messages about workers ----------------------------------------------

TEXTS["en"].update({
    "worker_added": "Added {phone} ✅ Ask them to send any message to this WhatsApp number (a 👋 is enough). They will hear a voice message, and get a voice message and a picture every evening. No reading needed.",
    "worker_removed": "Removed {phone}.",
    "workers_list": "Workers on your farm:\n{list}",
    "no_workers": "No workers added yet. Send WORKER and their number, for example: WORKER 0501234567",
    "bad_phone": "That doesn't look like a phone number. Example: WORKER 0501234567",
    "worker_not_found": "{phone} is not on your farm's list.",
    "worker_taken": "{phone} is already registered as a farm owner.",
})
TEXTS["ar"].update({
    "worker_added": "تمت إضافة {phone} ✅ اطلب منه إرسال أي رسالة إلى هذا الرقم (👋 تكفي). ستصله رسالة صوتية، ثم كل مساء رسالة صوتية وصورة. لا يحتاج إلى القراءة.",
    "worker_removed": "تم حذف {phone}.",
    "workers_list": "عمال مزرعتك:\n{list}",
    "no_workers": "لم تتم إضافة عمال بعد. أرسل «عامل» ورقمه، مثل: عامل 0501234567",
    "bad_phone": "هذا لا يبدو رقم هاتف. مثال: عامل 0501234567",
    "worker_not_found": "{phone} ليس في قائمة مزرعتك.",
    "worker_taken": "{phone} مسجّل كصاحب مزرعة.",
})
TEXTS["ur"].update({
    "worker_added": "{phone} شامل ہو گیا ✅ انہیں کہیں کہ اس واٹس ایپ نمبر پر کوئی بھی پیغام بھیجیں (👋 کافی ہے)۔ انہیں آواز والا پیغام ملے گا، اور ہر شام آواز والا پیغام اور تصویر۔ پڑھنے کی ضرورت نہیں۔",
    "worker_removed": "{phone} ہٹا دیا گیا۔",
    "workers_list": "آپ کے فارم کے مزدور:\n{list}",
    "no_workers": "ابھی کوئی مزدور شامل نہیں۔ «ورکر» اور ان کا نمبر بھیجیں، جیسے: ورکر 0501234567",
    "bad_phone": "یہ فون نمبر نہیں لگتا۔ مثال: ورکر 0501234567",
    "worker_not_found": "{phone} آپ کے فارم کی فہرست میں نہیں۔",
    "worker_taken": "{phone} پہلے سے فارم کے مالک کے طور پر رجسٹرڈ ہے۔",
})

# --- Spoken scripts for voice notes (short, no symbols) --------------------------

DAYS_FULL = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "ar": DAYS["ar"],
    "ur": DAYS["ur"],
}

SPOKEN = {
    "en": {
        "plan": "Tomorrow, {weekday}, run the pump for {min} for each palm.",
        "plan_flush": "Tomorrow, {weekday}, is salt washing day. Run the pump for {total} for each palm.",
        "next_flush": "On {weekday}, wash out the salt: run the pump for {total}.",
        "thumbs": "After watering, send a thumbs up.",
        "thanks": "Thank you. Well done.",
        "welcome_worker": "Hello. Every evening you will get a voice message telling you how long to run the pump tomorrow.",
        "lang_prompt": "For English, send the British flag.",
        "weather_down": "Sorry, the weather is not available right now. We will try again later.",
        "no_forecast": "Sorry, tomorrow's weather is not available yet.",
        "too_salty": "The well water is too salty. Please tell the farm owner.",
    },
    "ar": {
        "plan": "غداً، يوم {weekday}، شغّل المضخة {min} لكل نخلة.",
        "plan_flush": "غداً، يوم {weekday}، هو يوم غسيل الملح. شغّل المضخة {total} لكل نخلة.",
        "next_flush": "ويوم {weekday} هو يوم غسيل الملح: شغّل المضخة {total}.",
        "thumbs": "بعد السقي، أرسل علامة الإعجاب.",
        "thanks": "شكراً لك، أحسنت.",
        "welcome_worker": "مرحباً. كل مساء ستصلك رسالة صوتية فيها مدة تشغيل المضخة لليوم التالي.",
        "lang_prompt": "للعربية، أرسل علم الإمارات.",
        "weather_down": "عذراً، معلومات الطقس غير متاحة الآن. سنحاول لاحقاً.",
        "no_forecast": "عذراً، طقس الغد غير متاح بعد.",
        "too_salty": "ماء البئر مالح جداً. يرجى إبلاغ صاحب المزرعة.",
    },
    "ur": {
        "plan": "کل، {weekday} کو، ہر درخت کے لیے پمپ {min} چلائیں۔",
        "plan_flush": "کل، {weekday} کو، نمک دھونے کا دن ہے۔ ہر درخت کے لیے پمپ {total} چلائیں۔",
        "next_flush": "اور {weekday} کو نمک دھونے کا دن ہے: پمپ {total} چلائیں۔",
        "thumbs": "پانی دینے کے بعد انگوٹھے کا نشان بھیجیں۔",
        "thanks": "شکریہ، شاباش۔",
        "welcome_worker": "السلام علیکم۔ ہر شام آپ کو آواز والا پیغام ملے گا کہ کل پمپ کتنے منٹ چلانا ہے۔",
        "lang_prompt": "اردو کے لیے پاکستان کا جھنڈا بھیجیں۔",
        "weather_down": "معذرت، ابھی موسم کی معلومات نہیں مل رہیں۔ ہم بعد میں دوبارہ کوشش کریں گے۔",
        "no_forecast": "معذرت، کل کے موسم کی معلومات ابھی نہیں ملیں۔",
        "too_salty": "کنویں کا پانی بہت نمکین ہے۔ فارم کے مالک کو بتائیں۔",
    },
}

# Worker language prompt: shown as flags, spoken in each language
LANG_FLAGS_TEXT = "🇵🇰 اردو     🇦🇪 العربية"
WORKER_LANG_PROMPT_LANGS = ("ur", "ar")


def say(lang: str, key: str, **values) -> str:
    return SPOKEN.get(lang, SPOKEN["en"])[key].format(**values)


def weekday_name(iso: str, lang: str) -> str:
    return DAYS_FULL.get(lang, DAYS_FULL["en"])[date.fromisoformat(iso).weekday()]


# --- Pump flow not measured yet -------------------------------------------------
TEXTS["en"].update({
    "flow_default": "No problem: I'm using a typical flow for {method} until you do the bucket test. When you can, send BUCKET and the seconds, for example: BUCKET 40",
    "flow_estimate": "Pump times are estimates until you do the bucket test (send BUCKET and the seconds, e.g. BUCKET 40).",
    "flow_saved": "Bucket test saved: {flow} liters per minute per palm.",
})
TEXTS["ar"].update({
    "flow_default": "لا مشكلة: نستخدم تدفقاً معتاداً لـ{method} حتى تُجري اختبار الدلو. عندما تستطيع، أرسل «دلو» وعدد الثواني، مثل: دلو 40",
    "flow_estimate": "مدد التشغيل تقديرية حتى تُجري اختبار الدلو (أرسل «دلو» وعدد الثواني، مثل: دلو 40).",
    "flow_saved": "تم حفظ اختبار الدلو: {flow} لتر في الدقيقة لكل نخلة.",
})
TEXTS["ur"].update({
    "flow_default": "کوئی بات نہیں: بالٹی ٹیسٹ تک {method} کا عام بہاؤ استعمال ہو رہا ہے۔ جب ممکن ہو، «بالٹی» اور سیکنڈ بھیجیں، جیسے: بالٹی 40",
    "flow_estimate": "بالٹی ٹیسٹ تک پمپ کے اوقات اندازہ ہیں («بالٹی» اور سیکنڈ بھیجیں، جیسے: بالٹی 40)۔",
    "flow_saved": "بالٹی ٹیسٹ محفوظ ہو گیا: ہر درخت کے لیے {flow} لیٹر فی منٹ۔",
})
METHOD_NAMES = {
    "en": {"flood": "flood", "bubbler": "bubblers", "drip": "drip"},
    "ar": {"flood": "الغمر", "bubbler": "النافورات", "drip": "التنقيط"},
    "ur": {"flood": "کیاری", "bubbler": "ببلر", "drip": "ڈرپ"},
}
