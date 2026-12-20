"""Interface text in English and Hindi."""

TEXT = {
    "en": {
        "welcome": "Namaste! I'll ask a few questions and tell you which government schemes you can apply for.\nTell me about yourself in one line (or press Enter to skip):",
        "retry": "Sorry, I didn't understand. Please try again (or type 'skip').",
        "eligible": "ELIGIBLE", "maybe": "MAYBE", "not_eligible": "NOT ELIGIBLE",
        "meets": "Meets", "fails": "Does not meet", "unknown": "Still unknown",
        "benefit": "Benefit", "documents": "Documents", "apply": "Apply / details", "check": "Also check",
        "summary": "You look eligible for {n} scheme(s).",
        "disclaimer": "Rules are simplified. Please confirm on the official site before applying.",
        # web page
        "title": "Sarkari Scheme Finder", "tagline": "Find government schemes you can apply for, in a few questions.",
        "tab_check": "Check eligibility", "tab_search": "Search schemes",
        "intro_label": "Tell us about yourself in one line (optional)",
        "intro_hint": "e.g. I am a 35 year old woman farmer from a village",
        "start": "Start", "next": "Next", "restart": "Start over", "dont_know": "Don't know",
        "yes": "Yes", "no": "No", "answered": "Questions answered: {n}",
        "so_far": "Eligible so far: {n}", "results": "Your results",
        "search_label": "Describe what you need", "search_hint": "e.g. pension for street vendors",
        "no_match": "No matching schemes found.", "language": "Language",
    },
    "hi": {
        "welcome": "नमस्ते! मैं कुछ सवाल पूछूँगा और बताऊँगा कि आप किन सरकारी योजनाओं के लिए आवेदन कर सकते हैं।\nएक लाइन में अपने बारे में बताइए (या छोड़ने के लिए Enter दबाइए):",
        "retry": "माफ़ कीजिए, समझ नहीं आया। फिर से लिखिए (या 'skip' लिखिए)।",
        "eligible": "पात्र", "maybe": "शायद", "not_eligible": "पात्र नहीं",
        "meets": "पूरा करते हैं", "fails": "पूरा नहीं करते", "unknown": "अभी पता नहीं",
        "benefit": "लाभ", "documents": "दस्तावेज़", "apply": "आवेदन / जानकारी", "check": "यह भी देखें",
        "summary": "आप {n} योजना(ओं) के लिए पात्र लगते हैं।",
        "disclaimer": "नियम सरल किए गए हैं। आवेदन से पहले आधिकारिक साइट पर पुष्टि करें।",
        # web page
        "title": "सरकारी योजना खोजक", "tagline": "कुछ सवालों में जानिए आप किन सरकारी योजनाओं के लिए आवेदन कर सकते हैं।",
        "tab_check": "पात्रता जाँचें", "tab_search": "योजनाएँ खोजें",
        "intro_label": "एक लाइन में अपने बारे में बताइए (वैकल्पिक)",
        "intro_hint": "जैसे: मैं 35 साल की महिला किसान हूँ, गाँव में रहती हूँ",
        "start": "शुरू करें", "next": "आगे", "restart": "फिर से शुरू करें", "dont_know": "पता नहीं",
        "yes": "हाँ", "no": "नहीं", "answered": "जवाब दिए गए सवाल: {n}",
        "so_far": "अब तक पात्र: {n}", "results": "आपके परिणाम",
        "search_label": "बताइए आपको क्या चाहिए", "search_hint": "जैसे: बुढ़ापे की पेंशन",
        "no_match": "कोई मिलती-जुलती योजना नहीं मिली।", "language": "भाषा",
    },
}


def t(key: str, lang: str = "en", **kwargs) -> str:
    return TEXT.get(lang, TEXT["en"])[key].format(**kwargs)


# How choice answers are shown on the web page. The stored value stays in English.
CHOICE_LABELS = {
    "hi": {"male": "पुरुष", "female": "महिला", "other": "अन्य", "farmer": "किसान", "student": "छात्र",
           "unorganised_worker": "असंगठित मजदूर", "salaried": "नौकरी", "business": "व्यवसाय",
           "unemployed": "बेरोजगार", "general": "सामान्य", "obc": "ओबीसी", "sc": "एससी", "st": "एसटी",
           "rural": "ग्रामीण", "urban": "शहरी"},
    "en": {"unorganised_worker": "unorganised worker"},
}


def choice_label(value: str, lang: str = "en") -> str:
    return CHOICE_LABELS.get(lang, {}).get(value, value)
