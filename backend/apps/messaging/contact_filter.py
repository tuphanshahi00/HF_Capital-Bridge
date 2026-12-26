"""Blocks personal contact details in chat. Reduces leakage; no text filter is perfect."""
import re
import unicodedata

WORDS = "zero one two three four five six seven eight nine shunya ek dui tin char panch chha saat aath nau".split()
PLATFORMS = r"whats\s*app|viber|telegram|instagram|insta|facebook|fb|messenger|snapchat|linked\s*in|twitter|tiktok|discord|skype|wechat|gmail|yahoo|hotmail|outlook"


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text if unicodedata.category(c) != "Cf")
    text = text.lower()
    text = re.sub(r"\s*[\(\[\{]\s*(at|dot)\s*[\)\]\}]\s*", lambda m: "@" if m[1] == "at" else ".", text)
    text = re.sub(r"\s+dot\s+(?=(com|net|org|np)\b)", ".", text)
    return re.sub(r"\s*\.\s*(?=(com|net|org|np)\b)", ".", text)


def find_contact(text):
    """Return what was found ("email", "link", ...) or None."""
    t = normalize(text)
    if re.search(r"[\w.+-]+\s*@\s*[\w-]+\.\w+|\b[\w.+-]+\s+at\s+(gmail|yahoo|hotmail|outlook)\b", t):
        return "email address"
    if re.search(r"https?://|\bwww\.|\b[a-z0-9-]+\.(com|np|net|org|io|me|in|co|app|xyz|info|ly)\b", t):
        return "link or website"
    if re.search(r"(^|\s)@\s?[a-z0-9_.]{3,}|\b(user\s?name|user\s?id)\b", t):
        return "username"
    if re.search(rf"\b({PLATFORMS})\b", t):
        return "social media or mail app"
    # Dates and comma-grouped money (5,00,000) are fine; short plain amounts need a currency prefix.
    n = re.sub(r"\b20\d\d-\d\d-\d\d\b|\b\d{1,3}(,\d{2,3})*,\d{3}\b|(\b(rs|npr)\.?|रु\.?)\s*\d{1,9}\b", " x ", t)
    n = re.sub(rf"\b({'|'.join(WORDS)})\b", "0", n)
    if re.search(r"\d(?:[\W_]{0,3}\d){6,}", n):
        return "phone or account number"
    return None
