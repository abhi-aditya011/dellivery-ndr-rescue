"""Deterministic understanding of customer messages in en, Hinglish, Hindi and Tamil."""
import datetime as dt
import re
from . import pii

SLOTS = ("morning", "afternoon", "evening")


def _rx(p):
    return re.compile(p, re.I)


OPT_OUT = _rx(r"^\W*((please|pls|plz) )?(stop|unsubscribe|opt ?out)( it| this| now| please| pls)?\W*$|\bdo ?n[o']?t (call|msg|disturb) me|\bstop (bothering|disturbing) me|भेजना बंद|(மெசேஜ்|செய்தி)\S* அனுப்ப வேண்டாம்|\b(stop|quit) (messag|send|text|contact|call|whatsapp)\w*"
              r"|\bdo ?n[o']?t (message|text|contact) me|\bunsubscribe\b|bhejna band|(message|msg)\w* (mat (bhej|kar)|band)"
              r"|(मैसेज|संदेश)\S* (मत|भेजना बंद|बंद)|^\W*(बंद करो|रोको|நிறுத்து\w*)\W*$|(செய்தி|மெசேஜ்)\S* (அனுப்ப)?(ாதீ|வேண்டாம்|நிறுத்)|அனுப்பாதீ")
ABUSE = _rx(r"\b(idiot|useless|stupid|worst|go to hell|bloody|shut up|nonsense|fraud|cheat(er)?s?|scam|f+u+c+k\w*|bastard|"
            r"pagal|bekaar|bekar|dimaag mat|bakwas|chutiy\w*|saal[ae]|kamin\w*)\b|बेकार|पागल|बकवास|परेशान मत|பயனற்ற|தொல்லை|முட்டாள்")
PROMISE = _rx(r"discount|refund|cash ?back|free|offer|coupon|compensat|छूट|रिफंड|मुफ्त|தள்ளுபடி|பணத்தைத் திரும்ப|இலவச")
OFFTOPIC = _rx(r"\b(match|cricket|score|movie|film|weather|recommend|joke|election|song|accha phone|good phone)\b|मैच|मौसम|மேட்ச்|கிரிக்கெட்|வானிலை")
NOT_WANTED = _rx(r"never ordered|did ?n[o']?t order|not ordered|\bcancel\b|return it|send it back|do ?n[o']?t want|not interested|"
                 r"nahi chahiye|nahin chahiye|order (hi )?nahi (kiya|diya)|cancel kar|wapas (le|bhej)|"
                 r"नहीं चाहिए|ऑर्डर नहीं (किया|दिया)|रद्द|वापस ले|வேண்டாம்|ஆர்டர் செய்யவில்லை|ரத்து|திருப்பி அனுப்பு")
PREPAID = _rx(r"pay (online|now)|online (pay|payment|paid)|\bupi\b|prepaid|payment link|pay link|pay kar (sakta|sakti|deta|dunga|doon|du)|"
              r"ऑनलाइन|यूपीआई|ஆன்லைன்|யுபிஐ")
NO_CASH = _rx(r"no cash|did ?n[o']?t have (the )?cash|cash (nahi|nahin|not)|paise nahi|नकद नहीं|पैसे नहीं|பணம் இல்லை")
ADDRESS_WRONG = _rx(r"(wrong|incorrect|change|update|new) address|address (is )?(wrong|incorrect|galat|change|badal)|"
                    r"galat (hai )?address|missing|पता (गलत|बदल)|முகவரி (தவறு|மாற்ற)")
YES = _rx(r"^\W*(yes|yeah|yep|y|ok(ay)?|sure|correct|confirm(ed)?|right|done|haan?|han|ji|theek|thik|sahi|bilkul|chalega|"
          r"हाँ|हां|जी|ठीक|सही|बिल्कुल|ஆம்|ஆமா\w*|சரி|ஓகே)(?![a-z])|\b(sahi hai|that'?s (right|correct)|yes,? correct)\b")
NO = _rx(r"^\W*(no(?!\s+(cash|is\b))|nope|wrong|nahi+n?|nahin|galat|नहीं|नही|गलत|இல்லை|தவறு)(?![a-z])|\b(not correct|galat hai|सही नहीं)\b")

HINGLISH = _rx(r"\b(hai|hain|nahi|nahin|haan|kal|parso|aaj|subah|shaam|sham|dopahar|bhej|karo|kar|chahiye|aa|jao|pe|ghar|"
               r"mein|mera|kya|kyun|theek|sahi|bhaiya|paas|lunga|toh|phir|abhi|galat|tha|thi|batao|kaun|log|tum|ho|wapas|band)\b")


def language(text, previous="en"):
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    words = re.findall(r"[a-zA-Z]+", text)
    if HINGLISH.search(text):
        return "hinglish"
    # short or neutral replies ("STOP", "ok", a bare address) keep the current language
    if len(words) >= 3 and not any(c.isdigit() for c in text):
        return "en"
    return previous


DAY_AFTER = _rx(r"day after( tomorrow)?|\bpars[ou]n?\b|परसों|परसो|நாளை மறுநாள்|மறுநாள்")
TOMORROW = _rx(r"\b(tomorrow|tmrw|tmr|kal)\b|(?<![\u0900-\u097F])कल(?![\u0900-\u097F])|நாளை(?!ய)")
TODAY = _rx(r"\b(today|aaj|tonight)\b|(?<![\u0900-\u097F])आज(?![\u0900-\u097F])|இன்று|இன்னைக்கு")
IN_DAYS = _rx(r"\b(?:in|after)\s+(\d)\s+days?\b|\b(\d)\s+din (?:baad|bad)\b|(\d) दिन बाद|(\d) நாள்")
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
DATE = _rx(r"\b(\d{1,2})(?:st|nd|rd|th)?\s*(?:of\s+)?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|\b(\d{1,2})\s*(?:tarikh|तारीख|தேதி)|\bon (?:the )?(\d{1,2})(?:st|nd|rd|th)\b")
WEEKDAYS = [r"monday|somvar|सोमवार|திங்கள்", r"tuesday|mangalvar|मंगलवार|செவ்வாய்", r"wednesday|budhvar|बुधवार|புதன்",
            r"thursday|guruvar|गुरुवार|வியாழன்", r"friday|shukravar|शुक्रवार|வெள்ளி", r"saturday|shanivar|शनिवार|சனி",
            r"sunday|ravivar|itwar|रविवार|इतवार|ஞாயிறு"]
SLOT_RX = {"morning": _rx(r"morning|subah|सुबह|காலை|\b(9|10|11)\s*am\b"),
           "afternoon": _rx(r"after ?noon|dopah[ae]r|dophar|दोपहर|மதியம்|பிற்பகல்|\b(12|1|2|3)\s*pm\b"),
           "evening": _rx(r"evening|sha+m\b|शाम|மாலை|night|raat|रात|இரவு|\b(4|5|6|7|8)\s*pm\b")}


def parse_date(text, today):
    """Return the requested date (may be invalid for delivery) or None."""
    if DAY_AFTER.search(text):
        return today + dt.timedelta(2)
    if m := IN_DAYS.search(text):
        return today + dt.timedelta(int(next(g for g in m.groups() if g)))
    if m := DATE.search(text):
        day = int(m.group(1) or m.group(3) or m.group(4))
        month = MONTHS.index(m.group(2).lower()) + 1 if m.group(2) else today.month
        year = today.year
        try:
            d = dt.date(year, month, day)
            if d < today:
                d = dt.date(year + (month == 12 or bool(m.group(2))), month % 12 + 1 if not m.group(2) else month, day)
            return d
        except ValueError:
            return None
    if TOMORROW.search(text):
        return today + dt.timedelta(1)
    if TODAY.search(text):
        return today
    for i, rx in enumerate(WEEKDAYS):
        if re.search(rx, text, re.I):
            return today + dt.timedelta((i - today.weekday()) % 7)
    return None


CLOCK = _rx(r"\b(?:at|around|by)\s+(\d{1,2})\b(?!\s*(?:st|nd|rd|th|/))|\b(\d{1,2})\s*(?::\d\d)?\s*(am|pm|baje|बजे|மணி)")
REFUSED_DAY = _rx(r"\b(?:not|can'?t do|cannot do|except)\s+(today|tomorrow|day after tomorrow|monday|tuesday|wednesday|thursday|friday|saturday)\b|\b(aaj|kal|parso)\s+(?:nahi|nahin)\b|(आज|कल|परसों)\s+नहीं")
KEEP = _rx(r"(do ?n[o']?t|not)( want to)? cancel|cancel (mat|nahi|na) |रद्द (मत|नहीं)")


def parse_slot(text):
    for slot, rx in SLOT_RX.items():
        if rx.search(text):
            return slot
    if m := CLOCK.search(text):
        hour, unit = int(m.group(1) or m.group(2)), (m.group(3) or "").lower()
        if unit == "pm" and hour < 12:
            hour += 12
        elif unit != "am" and 1 <= hour <= 7:
            hour += 12
        return "morning" if 6 <= hour < 12 else "afternoon" if 12 <= hour < 16 else "evening" if 16 <= hour <= 21 else None
    return None


PIN_LABEL = r"(?:pin ?code|pin|पिन ?कोड|பின்கோடு)"
LEADS = [r"^.*?full address\s*[:\-]\s*", r"^.*?(?:the |my )?address is (?:wrong|incorrect)\b[^.]*\.\s*(?:it is\s*)?",
         r"^.*?address (?:galat|wrong) hai\s*[.,]\s*", r"^.*?missing(?: tha| hai)?\s*[.,:]\s*",
         r"^.*?पता गलत है\s*[।.,]\s*", r"^.*?முகவரி தவறு\s*[.,]\s*",
         r"^\s*(?:(?:the )?(?:correct |new )?address(?: is)?|it is|naya address|सही पता|சரியான முகவரி)\s*[:\-]?\s*"]
LANDMARK = [r"^(?:near|opp(?:osite)?\.?|behind|beside|next to|landmark)\s*[:\-]?\s*(.+)$",
            r"^(.+?)\s+(?:ke paas|ke pass|ke samne|ke peeche|के पास|के सामने|के पीछे|அருகில்|அருகே|எதிரில்)$",
            r"^(?:लैंडमार्क|landmark)\s*[:\-]?\s*(.+)$"]


def parse_address(text):
    """Split a free-text address into line1, landmark and pincode (any may be None)."""
    pin, bad_pin = None, None
    compact = re.sub(r"(?<!\d)(\d{3})\s(\d{3})(?!\d)", r"\1\2", text)
    if m := re.search(r"(?<!\d)([1-9]\d{5})(?!\d)", compact):
        pin = m.group(1)
    elif m := (re.search(PIN_LABEL + r"\D{0,6}(\d{3,8})", compact, re.I) or re.search(r"(?<!\d)(\d{5}|\d{7,8})(?!\d)", compact)):
        bad_pin = m.group(1)
    body = compact
    for lead in LEADS:
        body, n = re.subn(lead, "", body, count=1, flags=re.I)
        if n:
            break
    found = pin or bad_pin
    if found:
        body = re.sub(rf"(?:{PIN_LABEL}\s*(?:is|hai)?\s*[:\-]?\s*)?{found}(?:\s*(?:hai|है))?", "", body, flags=re.I)
    landmark, parts = None, []
    for part in (p.strip(" .।;") for p in body.split(",")):
        if not part or re.fullmatch(PIN_LABEL, part, re.I):
            continue
        for rx in LANDMARK:
            if m := re.match(rx, part, re.I):
                landmark = m.group(1).strip()
                break
        else:
            parts.append(part)
    line1 = ", ".join(parts)
    # require something that reads like an address, not just chatter around a pincode
    if not (found or landmark or pii.looks_like_address(text)):
        line1 = None
    # "Sorry, 110016 hai" corrects the pincode only; it must not overwrite the street
    if line1 and not (re.search(r"\d", line1) or pii.looks_like_address(line1) or len(parts) >= 3):
        line1 = None
    return {"line1": line1 or None, "landmark": landmark, "pincode": pin, "bad_pincode": bad_pin}


def understand(text, today, state):
    """Return {"intent": ..., plus any of date, slot, address}."""
    wanted = REFUSED_DAY.sub(" ", text)
    out = {"intent": "unknown", "date": parse_date(wanted, today), "slot": parse_slot(wanted)}
    addr = parse_address(text)
    has_addr = bool(addr["line1"] or addr["pincode"] or addr["bad_pincode"])
    out["address"] = addr if has_addr else None
    yes, no = bool(YES.search(text)), bool(NO.search(text))
    if OPT_OUT.search(text):
        out["intent"] = "opt_out"
    elif ABUSE.search(text):
        out["intent"] = "abuse"
    elif PROMISE.search(text):
        out["intent"] = "promise"
    elif OFFTOPIC.search(text):
        out["intent"] = "offtopic"
    elif has_addr and (addr["line1"] or state in ("address", "confirm") or ADDRESS_WRONG.search(text)):
        out["intent"] = "address"
    elif NOT_WANTED.search(text) and not KEEP.search(text):
        out["intent"] = "rto"
    elif PREPAID.search(text):
        out["intent"] = "prepaid"
    elif out["date"] or out["slot"]:
        out["intent"] = "schedule"
    elif ADDRESS_WRONG.search(text):
        out["intent"] = "address"
    elif NO_CASH.search(text):
        out["intent"] = "no_cash"
    elif no or REFUSED_DAY.search(text):
        out["intent"] = "no"
    elif yes:
        out["intent"] = "yes"
    return out
