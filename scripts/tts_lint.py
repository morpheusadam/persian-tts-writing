# -*- coding: utf-8 -*-
"""tts_lint.py - strict checker for Persian ElevenLabs narration files.

Usage:  python -X utf8 tts_lint.py <narration.txt>
Rules:  references/rules-fa.md (sections 1-4).
Exit code 1 if any ERROR; WARN lines must be reviewed by ear/eye but may stay.
"""
import re
import sys

MAX_CHUNK = 1000          # spoken chars per chunk (tags removed); ERROR above this
WARN_CHUNK = 900          # ElevenLabs troubleshooting: <800-900 chars keeps accent/quality steady
MAX_SENT_WORDS = 20       # words per sentence
MAX_RUN_WORDS = 12        # words in a row without any pause mark
MAX_DOTS_SENT = 1         # "..." per sentence
MAX_DOTS_CHUNK = 6        # "..." per chunk

# nominal part of common compound verbs (the noun+verb pattern that triggers a false ezafe)
NOMINAL = ('نجات|کمک|شلیک|حمله|کار|استفاده|تغییر|شکست|فرار|پیدا|دستگیر|زخمی|منتشر|اضافه|تأسیس|'
           'تمرین|تعریف|بررسی|پیشنهاد|قبول|استعفا|تصمیم|توضیح|دقت|محافظت|عفونت|ترور|سخنرانی|'
           'سرزنش|حفظ|نگه|عوض|ثبت|کنترل|رد|تموم|شروع|خطا|اعتماد|تصور|سقوط|سپر|زنده|ارزش|مرور|'
           'هماهنگ|پیگیری|عمل|جمع|حرکت|صحبت|گریه|زندگی|بازی|پرواز|کمین|دفاع|عبور|ورود|خراب|درست')
LIGHT = r'(?:می‌|نمی‌|ن)?(?:کرد|کن|داد|ده|دید|شد|ش|گرفت|گیر|خورد|زد|زن|رفت|داشت|دار|گذاشت|بود|باش|آورد|آور|اومد|میاد)'
# words after which a following noun cannot take a false ezafe
SAFE_PREV = set('''رو را که هم و یا به از با توی تو در برای تا بی اگه اگر ولی اما چون حتی هنوز دیگه بعد قبل
اون این همین همون من تو ما شما اونا خودش خودشون بهش ازش براش باهاش بهشون ازشون براتون بهتون
هیچ هر چند چه کی کسی همه یه یک دو سه نه نمی اصلاً عملاً بالاخره شاید فقط تنها خیلی کمی زود دیر
داره دارن داشت داشتن نباید باید می‌خواد نمی‌خواد'''.split())
# correct ezafe collocations (the ezafe IS wanted here)
OK_PAIRS = {('قصد', 'حمله'), ('قصد', 'فرار')}

# a "time/condition" opener: the sentence must have a «،» after its opening phrase
OPENER = re.compile(r'(?:^|(?<=[.؟!\]])\s*)(بعد از|قبل از|وقتی|اگه|اگر|چون)\s+([^.؟!]*?)(?=[.؟!]|$)')
NUMW = ('صفر|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده|یازده|دوازده|سیزده|چهارده|پونزده|پانزده|شونزده|هفده|هجده|نوزده|'
        'بیست|سی|چهل|پنجاه|شصت|هفتاد|هشتاد|نود|صد|دویست|سیصد|چهارصد|پونصد|پانصد|ششصد|هفتصد|هشتصد|نهصد|هزار|میلیون|میلیارد')
NUM_RUN = re.compile(r'(?:(?:' + NUMW + r')\s+و\s+)+(?:' + NUMW + r')(?:\s+(?:هزار|میلیون|میلیارد))?')

ALLOWED_PUNCT = set('،.؟!«»[]-') | {'‌'}
FORBIDDEN = {
    '؛': 'نقطه‌ویرگول ممنوع (مدل یا نادیده می‌گیرد یا مکث نامعلوم می‌گذارد): «.» یا «،» بگذار',
    ':': 'دونقطه ممنوع: «.» یا «...» بگذار',
    '…': 'سه‌نقطه‌ی تک‌کاراکتری ممنوع: سه نقطه‌ی جدا «...» بنویس',
    '—': 'خط تیره ممنوع: «،» بگذار', '–': 'خط تیره ممنوع: «،» بگذار',
    '(': 'پرانتز ممنوع: جمله را جدا کن', ')': 'پرانتز ممنوع',
    '"': 'گیومه‌ی انگلیسی ممنوع: « » بنویس', "'": 'آپاستروف ممنوع',
    ';': 'نقطه‌ویرگول لاتین ممنوع', ',': 'ویرگول لاتین ممنوع: «،» بنویس', '?': 'علامت سؤال لاتین ممنوع: «؟» بنویس',
    '/': 'اسلش ممنوع', '*': 'ستاره ممنوع', '#': 'هشتگ ممنوع', '_': 'زیرخط ممنوع', '%': 'درصد را با حروف بنویس',
    'ي': 'ی عربی: «ی» فارسی بنویس', 'ك': 'ک عربی: «ک» فارسی بنویس',
}
QWORDS = re.compile(r'(^|\s)(?<!هر )(چرا|چطور|چطوری|کدوم|کدام|آیا|چه کسی)(\s|$)|^(کجا|چی|کی)\s')
TAG = re.compile(r'\[[A-Za-z][A-Za-z ,\'-]*\]')
LATIN = re.compile(r'[A-Za-z][A-Za-z0-9.\-]*(?:\s+[A-Z][A-Za-z0-9.\-]*)*')


def split_sentences(text):
    parts = re.split(r'(?<=[.؟!])\s+', text.replace('\n', ' '))
    return [p.strip() for p in parts if p.strip()]


def lint_chunk(name, raw, out):
    def add(level, msg, where=''):
        out.append((level, name, msg, where[:90]))

    spoken = TAG.sub('', raw)
    # 1. size
    n = len(re.sub(r'\s+', ' ', spoken).strip())
    if n > MAX_CHUNK:
        add('ERROR', f'تکه {n} کاراکتر است (سقف {MAX_CHUNK}): دو تکه کن')
    elif n > WARN_CHUNK:
        add('WARN', f'تکه {n} کاراکتر است (بهتر زیر {WARN_CHUNK})')
    tags = len(TAG.findall(raw))
    sents = len(split_sentences(spoken))
    if tags and sents and tags > (sents + 1) // 2:
        add('WARN', f'{tags} تگ برای {sents} جمله: حداکثر یک تگ برای هر دو جمله')
    # 2. forbidden characters
    for ch, why in FORBIDDEN.items():
        for m in re.finditer(re.escape(ch), spoken):
            add('ERROR', why, spoken[max(0, m.start() - 30):m.end() + 30])
    # 3. digits outside Latin codes
    for m in re.finditer(r'\d+', spoken):
        left = spoken[max(0, m.start() - 12):m.start()]
        if not re.search(r'[A-Za-z][A-Za-z\-]*-?$', left):
            add('ERROR', 'عدد با رقم: با حروف بنویس', spoken[max(0, m.start() - 25):m.end() + 25])
    # 3b. abbreviations and units (TTS normalizer is weak outside English)
    for m in re.finditer(r'(?<!\S)(?:ه\.ش|ه\.ق|ق\.م|م\.|ص\.|ج\.|km|kg|cm|mm|m|kw|mph)(?=\s|$|[،.])', spoken):
        add('ERROR', 'مخفف یا واحد: کامل بنویس (هجری شمسی، پیش از میلاد، میلادی، کیلومتر، کیلوگرم ...)', spoken[max(0, m.start() - 20):m.end() + 20])
    # 3c. missing half-space (read as two words)
    for m in re.finditer(r'(?<![\w‌])(?:ن?می) (?=[آ-ی])|(?<=[آ-ی]) (?:ها|های|هایی|تر|ترین)(?![\w‌])', spoken):
        add('WARN', 'نیم‌فاصله‌ی جاافتاده («می‌»، «‌ها»، «‌تر»): با نیم‌فاصله بچسبان', spoken[max(0, m.start() - 20):m.end() + 20])
    # 4. spacing around marks
    for m in re.finditer(r'\s[،.؟!]', spoken):
        add('ERROR', 'فاصله قبل از علامت', spoken[max(0, m.start() - 25):m.end() + 10])
    for m in re.finditer(r'[،؟!](?=[^\s«»\].])', spoken):
        add('ERROR', 'بعد از علامت فاصله نیست', spoken[max(0, m.start() - 20):m.end() + 20])
    for m in re.finditer(r'(?<!\.)\.\.(?!\.)|\.{4,}|،،|،\.|\.،|،\s*\.\.\.|\.\.\.\s*،', spoken):
        add('ERROR', 'علامت تکراری یا ترکیب غلط (فقط «.» یا «...» یا «،» به‌تنهایی)', spoken[max(0, m.start() - 25):m.end() + 10])
    if spoken.count('«') != spoken.count('»'):
        add('ERROR', 'گیومه‌ی « » جفت نیست')
    # 5. dots per chunk
    d = spoken.count('...')
    if d > MAX_DOTS_CHUNK:
        add('ERROR', f'{d} بار «...» در تکه (سقف {MAX_DOTS_CHUNK}): بیشترشان را «.» یا «،» کن')
    # 6. tags: one per sentence, at sentence start, before text
    for line in raw.split('\n'):
        for m in TAG.finditer(line):
            before = line[:m.start()].strip()
            if before and not re.search(r'[.؟!]$|\]$', before):
                add('ERROR', 'تگ وسط جمله: تگ فقط اول جمله', line[max(0, m.start() - 30):m.end() + 10])
    # 7. sentence checks
    for s in split_sentences(spoken):
        words = re.findall(r'[\w‌\-]+', NUM_RUN.sub('عدد', s))
        if len(words) > MAX_SENT_WORDS:
            add('ERROR', f'جمله‌ی {len(words)} کلمه‌ای (سقف {MAX_SENT_WORDS}): بشکن', s)
        for run in re.split(r'[،.؟!«»]|\.\.\.', s):
            rw = re.findall(r'[\w‌\-]+', NUM_RUN.sub('عدد', run))
            if len(rw) > MAX_RUN_WORDS:
                add('WARN', f'{len(rw)} کلمه پشت هم بی‌مکث: یک «،» بگذار', run.strip())
        if s.count('...') > MAX_DOTS_SENT:
            add('ERROR', 'بیش از یک «...» در یک جمله', s)
        if s.endswith('.') and not s.endswith('...') and QWORDS.search(s) and not re.search(r'(اینکه|که|نمی‌دونه|بپرسید|سؤال اینه)', s):
            add('WARN', 'شبیه پرسش است ولی «؟» ندارد', s)
        lat = [x for x in LATIN.findall(s) if len(x) > 1]
        if len(lat) > 2:
            add('ERROR', 'بیش از دو تکه‌ی لاتین در یک جمله', s)
        for m in re.finditer(r'[A-Za-z0-9](?:ها|های|ی|ه|ش|شون|رو)(?=[\s،.؟]|$)', s):
            add('ERROR', 'پسوند فارسی چسبیده به کلمه‌ی لاتین', s)
    # 8. false-ezafe risk: bare word + nominal part of compound verb + light verb
    pat = re.compile(r'(\S+)\s+((?:' + NOMINAL + r')(?:ش|شون|م|ت|ش رو)?)\s+(' + LIGHT + r')')
    for m in pat.finditer(spoken):
        prev = m.group(1)
        if re.search(r'([،.؟!»\]]|اً)$', prev) or prev in SAFE_PREV or (prev, re.sub(r'(ش|شون|م|ت| رو)+$', '', m.group(2))) in OK_PAIRS:
            continue
        if re.search(r'(ش|شون|م|ت|مون|تون|ی)$', prev) and not re.search(r'(طولانی|نهایی|عالی|خالی|جانی)$', prev):
            # pronoun suffix or indefinite -i usually blocks ezafe
            continue
        add('ERROR', f'خطر کسره‌ی اضافه‌ی اشتباه: «{prev} {m.group(2)}» ممکن است «{prev}ِ {m.group(2)}» خوانده شود. جمله را بازچینی کن یا «،/رو/که/به» بگذار',
            spoken[max(0, m.start() - 20):m.end() + 5])
    # 9. opener without comma (بعد از کندی ماشین ... )
    for m in OPENER.finditer(spoken):
        seg = m.group(0).strip()
        if '،' not in seg and len(seg.split()) > 5:
            add('ERROR', f'جمله با «{m.group(1)} …» شروع شده ولی «،» بعد از عبارت اول ندارد', seg)


# energy of a tag: 1 calm/soft, 2 normal, 3 tense, 4 peak. Every chunk is generated
# alone and starts cold, so a chunk may not open on a peak and may not jump up 2+ levels
# from where the previous chunk ended (chunk 13 «یهو اوج میگیره»).
ENERGY = [(4, r'urgent\b|fast|excit|shout|panic|intense|dramatic|frantic|loud|scream'),
          (3, r'tense|tension|urgency|suspense|ominous'),
          (1, r'quiet|soft|reflect|grave|reverent|warm|relieved|sincere|whisper|calm|gentle')]


def energy(tag):
    t = tag.lower()
    if 'pause' in t or not re.search(r'[a-z]', t):
        return None
    for lvl, pat in ENERGY:
        if re.search(pat, t):
            return lvl
    return 2


def lint_energy(name, raw, prev_last, out):
    lv = [e for e in (energy(m.group()) for m in TAG.finditer(raw)) if e]
    if not lv:
        return prev_last
    if lv[0] == 4:
        out.append(('ERROR', name, 'تکه با تگ اوج شروع شده (هر تکه جدا و از صفر ساخته می‌شود، صدا یهو بالا می‌رود): تگ اول حداکثر tense باشد و اوج وسط تکه بیاید', ''))
    elif prev_last and lv[0] - prev_last >= 2:
        out.append(('ERROR', name, f'پرش انرژی بین دو تکه (سطح {prev_last} به {lv[0]}): تگ اول این تکه هم‌سطح انتهای تکه‌ی قبل باشد', ''))
    for a, b in zip(lv, lv[1:]):
        if b - a >= 2:
            out.append(('WARN', name, f'پرش انرژی داخل تکه (سطح {a} به {b}): یک پله‌ی tense بین‌شان بگذار', ''))
    if lv[-1] == 4:
        out.append(('WARN', name, 'تکه روی اوج تمام شده: اوج را داخل همین تکه فرود بیاور یا مرز تکه را جابه‌جا کن', ''))
    return lv[-1]


# foreign proper names written in Persian script get misread («رگان»).
# Write them in Latin. Fully naturalized ones stay Persian: آمریکا، واشنگتن، کنگره، لندن.
# Add every newly misread name here.
FOREIGN_FA = '''رگان ریگان جکسون لارنس لینکلن بوث گارفیلد گیتو مک‌کینلی مک‌کارتی چولگوش کندی اسوالد
دالاس هیلتون ترامپ باتلر پنسیلوانیا روزولت فورد ترومن هینکلی کروکس پار بوفالو شرانک
اسکوئیکی کلینتون اوباما بایدن نیکسون آیزنهاور میلواکی چیتل رونالد اندرو ریچارد تئودور
جرالد دونالد آبراهام ویلیام جیمز هریس ونس پینکرتون'''.split()
FOREIGN_RE = re.compile(r'(?<![\w‌])(' + '|'.join(map(re.escape, FOREIGN_FA)) + r')(?![\w])')


# homographs: same spelling, two readings; diacritics do not fix them (
# «نُه‌تنی» was read «تَن» = body). Rewrite with an unambiguous word. Add new ones here.
HOMOGRAPHS = [
    (r'(?<![\w])تُ?ن(?:ی|ه)?(?![\w‌])|[‌\s]تُ?نی(?![\w])', 'تن (تُن/تَن): «… هزار کیلو» یا «… هزار کیلویی» بنویس'),
    # rare words: Persian script drops short vowels, the model guesses them from frequency;
    # a rare word gets the wrong vowels («کمونه» kamune → komune).
    # «ترک» = tarak (crack) / tark (leaving) / Tork (Turk): read tark.
    (r'(?<![\w])ترک(?![\w])', 'هم‌نویسه‌ی «ترک» (غلط tark خوانده شد): «شکاف داره / شکاف برمی‌داره» بنویس'),
    (r'کمانه|کمونه', 'کلمه‌ی کم‌کاربرد «کمونه» (غلط komune خوانده شد): «برگشت» / «از … برگشت و به … خورد» بنویس'),
]


COPULA_RE = re.compile(r'(?:^|(?<=[.؟!،:]))\s*([^\s.؟!،:«»]+)\s+([^\s.؟!،:«»]+?(‌ست|ست|‌اس|یه))(?=\s*[.؟!،:]|\s*$)', re.M)
COPULA_OK = set('''یه این اون همین همون هر همه چی کی هم این‌یکی اون‌یکی دیگه خیلی واقعاً فقط یعنی'''.split())


def lint_names(name, raw, out):
    spoken = TAG.sub('', raw)
    for m in FOREIGN_RE.finditer(spoken):
        out.append(('ERROR', name, f'اسم خارجی با خط فارسی «{m.group()}»: با حروف لاتین بنویس (مثلاً Reagan)', ''))
    for pat, why in HOMOGRAPHS:
        for m in re.finditer(pat, spoken):
            out.append(('ERROR', name, f'هم‌نویسه‌ی دوخوانشی: {why}', spoken[max(0, m.start() - 25):m.end() + 10]))
    # copula clitic right after the subject, at clause start: «حفاظت لایه‌لایه‌ست» was read
    # «حفاظتِ لایه‌لایه‌ست». Fix: «حفاظت، لایه‌لایه هستش».
    for m in COPULA_RE.finditer(spoken):
        if m.group(1) in COPULA_OK:
            continue
        lvl = 'ERROR' if m.group(3) in ('‌ست', 'ست', '‌اس') else 'WARN'
        out.append((lvl, name, f'فاعل + گزاره‌ی «‌ست/یه» بی‌فاصله ({m.group(1)} {m.group(2)}): کسره‌ی اضافه‌ی اشتباه؛ بعد از فاعل «،» بذار و «هستش/هست» بنویس',
                    spoken[max(0, m.start() - 20):m.end() + 5]))


def main(path):
    txt = open(path, encoding='utf-8-sig').read().replace('\r', '')
    parts = re.split(r'^=====\s*(.*?)\s*=====\s*$', txt, flags=re.M)
    out = []
    if len(parts) < 3:
        out.append(('ERROR', '-', 'هیچ تکه‌ای با «===== عنوان =====» پیدا نشد', ''))
    prev_last = None
    for k in range(1, len(parts), 2):
        name, raw = parts[k].split('·')[0].strip(), parts[k + 1].strip()
        lint_chunk(name, raw, out)
        lint_names(name, raw, out)
        prev_last = lint_energy(name, raw, prev_last, out)
    errs = [o for o in out if o[0] == 'ERROR']
    for lvl, name, msg, where in out:
        print(f'{lvl} | {name} | {msg}' + (f' | «{where}»' if where else ''))
    print(f'\n{len(errs)} ERROR, {len(out) - len(errs)} WARN, {len(parts) // 2} chunks')
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
