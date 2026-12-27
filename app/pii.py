"""PII masking for logs, timelines and anything sent to a model."""
import logging, re

PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
UPI = re.compile(r"\b[\w.-]{2,}@[a-z]{2,}\b", re.I)
LONGNUM = re.compile(r"\d{5,}")
ADDRESSY = re.compile(
    r"\b(flat|house|plot|door|no\.|sector|lane|road|street|cross|main road|nagar|colony|apartment|apartments|"
    r"building|floor|block|gali|mohalla|near|opposite|behind|landmark|pin ?code|pincode|address|pata)\b"
    r"|के पास|पिनकोड|पता|गली|मकान|அருகில்|பின்கோடு|முகவரி|தெரு|\d+\s*[,/-]", re.I)


def mask(text, names=()):
    text = PHONE.sub("[PHONE]", str(text))
    text = EMAIL.sub("[EMAIL]", text)
    text = UPI.sub("[UPI]", text)
    text = LONGNUM.sub("[NUMBER]", text)
    for n in names:
        for part in str(n or "").split():
            if len(part) > 2:
                text = re.sub(re.escape(part), "[NAME]", text, flags=re.I)
    return text


def looks_like_address(text):
    return bool(ADDRESSY.search(text))


class MaskingFilter(logging.Filter):
    def filter(self, record):
        record.msg, record.args = mask(record.getMessage()), ()
        return True
