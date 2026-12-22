import json
from pathlib import Path

import requests
from flask import current_app, has_request_context, request

from app.utils.formatting import format_inr

SYSTEM_PROMPT_PATH = Path(__file__).resolve().parents[3] / "ai" / "prompts" / "system_prompt.txt"

SUPPORTED_LANGUAGES = {
    "hi": {"name": "हिन्दी", "english_name": "Hindi", "speech_locale": "hi-IN"},
    "en": {"name": "English", "english_name": "English", "speech_locale": "en-IN"},
    "bho": {"name": "भोजपुरी", "english_name": "Bhojpuri", "speech_locale": "hi-IN"},
    "mr": {"name": "मराठी", "english_name": "Marathi", "speech_locale": "mr-IN"},
    "ta": {"name": "தமிழ்", "english_name": "Tamil", "speech_locale": "ta-IN"},
    "te": {"name": "తెలుగు", "english_name": "Telugu", "speech_locale": "te-IN"},
    "bn": {"name": "বাংলা", "english_name": "Bengali", "speech_locale": "bn-IN"},
    "gu": {"name": "ગુજરાતી", "english_name": "Gujarati", "speech_locale": "gu-IN"},
    "kn": {"name": "ಕನ್ನಡ", "english_name": "Kannada", "speech_locale": "kn-IN"},
    "ml": {"name": "മലയാളം", "english_name": "Malayalam", "speech_locale": "ml-IN"},
    "pa": {"name": "ਪੰਜਾਬੀ", "english_name": "Punjabi", "speech_locale": "pa-IN"},
    "or": {"name": "ଓଡ଼ିଆ", "english_name": "Odia", "speech_locale": "or-IN"},
}


def _load_system_prompt() -> str:
    if SYSTEM_PROMPT_PATH.exists():
        return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    return "You are SahiDaam AI, an Indian consumer bill-understanding assistant."


def _generate_deterministic_explanation(bill_dict: dict, calc: dict, comparisons: list[dict], language: str) -> str:
    lang = language if language in SUPPORTED_LANGUAGES else "hi"
    arith = calc.get("arithmetic_status", "insufficient_data")
    totals = calc.get("totals", {})
    items = calc.get("items", [])

    if lang == "en":
        return _explain_en(bill_dict, arith, totals, items, comparisons, calc)
    if lang == "bho":
        return _explain_bho(bill_dict, arith, totals, items, comparisons, calc)
    if lang == "mr":
        return _explain_mr(bill_dict, arith, totals, items, comparisons, calc)
    if lang == "ta":
        return _explain_ta(bill_dict, arith, totals, items, comparisons, calc)
    if lang in ("te", "bn", "gu", "kn", "ml", "pa", "or"):
        return _explain_regional_summary(bill_dict, arith, totals, items, comparisons, calc, lang)
    return _explain_hi(bill_dict, arith, totals, items, comparisons, calc)


REGIONAL_HEADERS = {
    "te": ("మీ బిల్లు వివరాలు", "లోహం విలువ", "మేకింగ్ ఛార్జీ", "పన్ను / GST", "మొత్తం బిల్లు", "గమనిక: ఇది బిల్లు లెక్క మరియు మార్కెట్ ధర పోలిక మాత్రమే; స్వచ్ఛతకు BIS హాల్‌మార్క్ చూడండి."),
    "bn": ("আপনার বিলের সহজ হিসাব", "ধাতুর দাম", "মেকিং চার্জ", "ট্যাক্স / GST", "মোট বিল", "দ্রষ্টব্য: এটি শুধুমাত্র বিলের হিসাব ও বাজার দরের তুলনা; আসল বিশুদ্ধতার জন্য BIS হলমার্ক দেখুন।"),
    "gu": ("તમારા બિલની સરળ સમજૂતી", "ધાતુની કિંમત", "મેકિંગ ચાર્જ", "ટેક્સ / GST", "કુલ બિલ", "નોંધ: આ માત્ર બિલની ગણતરી અને બજાર ભાવની સરખામणी છે; શુદ્ધતા માટે BIS હોલમાર્ક તપાસો."),
    "kn": ("ನಿಮ್ಮ ಬಿಲ್ ಸರಳ ವಿವರಣೆ", "ಲೋಹದ ಮೌಲ್ಯ", "ಮೇಕಿಂಗ್ ಚಾರ್ಜ್", "ತೆರಿಗೆ / GST", "ಒಟ್ಟು ಬಿಲ್", "ಗಮನಿಸಿ: ಇದು ಬಿಲ್ ಲೆಕ್ಕಾಚಾರ ಮತ್ತು ಮಾರುಕಟ್ಟೆ ದರ ಹೋಲಿಕೆ ಮಾತ್ರ; ಶುದ್ಧತೆಗಾಗಿ BIS ಹಾಲ್‌ಮಾರ್ಕ್ ಪರಿಶೀಲಿಸಿ."),
    "ml": ("നിങ്ങളുടെ ബിൽ ലളിതമായ വിവരണം", "ലോഹത്തിന്റെ വില", "മേക്കിംഗ് ചാർജ്", "നികുതി / GST", "ആകെ തുക", "കുറിപ്പ്: ഇത് ബിൽ കണക്കും വിപണി വിലയും തമ്മിലുള്ള താരതമ്യം മാത്രമാണ്; പരിശുദ്ധിക്ക് BIS ഹാൾമാർക്ക് പരിശോധിക്കുക."),
    "pa": ("ਤੁਹਾਡੇ ਬਿੱਲ ਦਾ ਆਸਾਨ ਹਿਸਾਬ", "ਧਾਤ ਦੀ ਕੀਮਤ", "ਮੇਕਿੰਗ ਚਾਰਜ", "ਟੈਕਸ / GST", "ਕੁੱਲ ਬਿੱਲ", "ਨੋਟ: ਇਹ ਸਿਰਫ਼ ਬਿੱਲ ਦੇ ਹਿਸਾਬ ਅਤੇ ਬਾਜ਼ਾਰ ਭਾਅ ਦੀ ਤੁਲਨਾ ਹੈ; ਸ਼ੁੱਧਤਾ ਲਈ BIS ਹਾਲਮਾਰਕ ਜ਼ਰੂਰ ਦੇਖੋ।"),
    "or": ("ଆପଣଙ୍କ ବିଲ୍‌ର ସରଳ ହିସାବ", "ଧାତୁ ମୂଲ୍ୟ", "ମେକିଂ ଚାର୍ଜ", "ଟ୍ୟାକ୍ସ / GST", "ମୋଟ ବିଲ୍", "ସୂଚନା: ଏହା କେବଳ ବିଲ୍ ଗଣନା ଏବଂ ବଜାର ଦର ତୁଳନା; ଶୁଦ୍ଧତା ପାଇଁ BIS ହଲମାର୍କ ଯାଞ୍ଚ କରନ୍ତୁ।"),
}


def _explain_regional_summary(bill, arith, totals, items, comparisons, calc, lang: str) -> str:
    title, lbl_metal, lbl_making, lbl_tax, lbl_total, note = REGIONAL_HEADERS[lang]
    if arith == "insufficient_data":
        return f"{title}:\n" + _explain_en(bill, arith, totals, items, comparisons, calc)
    lines = [
        f"{title}:",
        f"• {lbl_metal}: {format_inr(totals.get('metal_value'))}",
        f"• {lbl_making}: {format_inr(totals.get('making_charge', 0))}",
        f"• {lbl_tax}: {format_inr(totals.get('tax_amount', 0))}",
        f"• {lbl_total}: {format_inr(totals.get('billed_amount'))}",
        note,
    ]
    return "\n".join(lines)


def _explain_hi(bill, arith, totals, items, comparisons, calc) -> str:
    lines = []
    shop = bill.get("shop_name") or "दुकान"
    if arith == "insufficient_data":
        lines.append(f"{shop} के इस बिल की पूरी जांच के लिए कुछ ज़रूरी जानकारी अधूरी है।")
        if calc.get("missing_fields"):
            lines.append("कृपया शुद्धता (22K/18K/925), नेट वज़न, दर और कुल बिल राशि भरकर दोबारा जांच करें।")
        lines.append("नोट: हम बिना पक्की जानकारी के कोई कीमत या हिसाब अनुमान से नहीं बनाते।")
        return "\n".join(lines)

    if items:
        it = items[0]
        metal_hi = "सोना" if it.get("metal") == "gold" else ("चांदी" if it.get("metal") == "silver" else "सामान")
        purity_txt = f"{it.get('purity')} शुद्धता" if it.get("purity") else "अस्पष्ट शुद्धता"
        lines.append(f"आपने {shop} से {it.get('net_weight_g')} ग्राम {metal_hi} ({purity_txt}) खरीदा है।")
        lines.append(f"धातु की कीमत: {format_inr(totals.get('metal_value'))}।")

    if totals.get("making_charge", 0) > 0:
        lines.append(f"बनाने की मजदूरी (मेकिंग चार्ज): {format_inr(totals.get('making_charge'))}।")
    if totals.get("wastage_charge", 0) > 0:
        lines.append(f"वेस्टेज चार्ज: {format_inr(totals.get('wastage_charge'))}।")
    if totals.get("stone_charge", 0) > 0:
        lines.append(f"नग/स्टोन चार्ज: {format_inr(totals.get('stone_charge'))}।")
    if totals.get("discount", 0) > 0:
        lines.append(f"छूट (डिस्काउंट): -{format_inr(totals.get('discount'))}।")
    if totals.get("tax_amount", 0) > 0:
        lines.append(f"टैक्स / GST: {format_inr(totals.get('tax_amount'))}।")

    if arith == "calculation_error":
        diff = totals.get("difference", 0)
        direction = "ज़्यादा" if diff > 0 else "कम"
        lines.append(
            f"ध्यान दें (हिसाब में अंतर): सही जोड़ {format_inr(totals.get('expected_amount'))} बनता है, "
            f"जबकि बिल पर {format_inr(totals.get('billed_amount'))} लिखा है ({format_inr(abs(diff))} {direction})। "
            "दुकानदार से इसका विवरण शांति से पूछ लें।"
        )
    else:
        lines.append(f"हिसाब सही है: कुल बिल {format_inr(totals.get('billed_amount'))} जोड़ से मेल खाता है।")

    for cmp_item in comparisons:
        if cmp_item.get("price_status") == "insufficient_data":
            lines.append(f"बाज़ार भाव तुलना: {cmp_item.get('reason')}")
        else:
            mode_txt = "लाइव भाव" if cmp_item.get("is_live") else "रेफरेंस स्नैपशॉट (GST और मेकिंग छोड़कर)"
            pct = cmp_item.get("difference_pct", 0)
            cmp_word = "ऊपर" if pct > 0 else ("नीचे" if pct < 0 else "बराबर")
            lines.append(
                f"बाज़ार भाव तुलना ({cmp_item.get('purity')}, {mode_txt}, {cmp_item.get('observed_at_ist')}): "
                f"आपसे {format_inr(cmp_item.get('billed_rate_per_g'))}/ग्राम लिया गया, "
                f"रेफरेंस भाव {format_inr(cmp_item.get('reference_rate_per_g'))}/ग्राम है "
                f"({abs(pct):.2f}% {cmp_word})। स्रोत: {cmp_item.get('source_name')}।"
            )
            if cmp_item.get("is_purity_adjusted"):
                lines.append("नोट: 925 चांदी की तुलना 999 के 92.5% अनुमानित भाव से की गई है।")
            if abs(pct) > cmp_item.get("threshold_pct", 5.0):
                lines.append("यह अंतर स्थानीय दर, मेकिंग या डिज़ाइन के कारण हो सकता है — इसे सीधे धोखा न मानें, बस दुकानदार से रेट का आधार पूछें।")

    lines.append("महत्वपूर्ण: यह जांच केवल बिल के हिसाब और रेफरेंस भाव के लिए है; असली धातु की शुद्धता की पुष्टि केवल BIS हॉलमार्क / जांच केंद्र से होती है।")
    return "\n".join(lines)


def _explain_en(bill, arith, totals, items, comparisons, calc) -> str:
    lines = []
    shop = bill.get("shop_name") or "the shop"
    if arith == "insufficient_data":
        lines.append(f"Some essential details are missing to verify this bill from {shop}.")
        lines.append("Please confirm purity (22K/18K/925), net weight, billed rate, and grand total, then re-run verification.")
        lines.append("SahiDaam AI never guesses or invents missing financial figures.")
        return "\n".join(lines)

    if items:
        it = items[0]
        purity_txt = it.get("purity") or "unspecified purity"
        lines.append(f"You purchased {it.get('net_weight_g')}g of {it.get('metal')} ({purity_txt}) from {shop}.")
        lines.append(f"Metal value: {format_inr(totals.get('metal_value'))}.")

    if totals.get("making_charge", 0) > 0:
        lines.append(f"Making charges: {format_inr(totals.get('making_charge'))}.")
    if totals.get("wastage_charge", 0) > 0:
        lines.append(f"Wastage charges: {format_inr(totals.get('wastage_charge'))}.")
    if totals.get("stone_charge", 0) > 0:
        lines.append(f"Stone/other charges: {format_inr(totals.get('stone_charge'))}.")
    if totals.get("discount", 0) > 0:
        lines.append(f"Discount applied: -{format_inr(totals.get('discount'))}.")
    if totals.get("tax_amount", 0) > 0:
        lines.append(f"Tax / GST: {format_inr(totals.get('tax_amount'))}.")

    if arith == "calculation_error":
        diff = totals.get("difference", 0)
        word = "higher" if diff > 0 else "lower"
        lines.append(
            f"Calculation mismatch: The deterministic sum is {format_inr(totals.get('expected_amount'))}, "
            f"while the printed bill shows {format_inr(totals.get('billed_amount'))} "
            f"({format_inr(abs(diff))} {word}). Politely ask the jeweller to review the total."
        )
    else:
        lines.append(f"Arithmetic verified: The final total of {format_inr(totals.get('billed_amount'))} matches the itemized calculation.")

    for cmp_item in comparisons:
        if cmp_item.get("price_status") == "insufficient_data":
            lines.append(f"Market comparison: {cmp_item.get('reason')}")
        else:
            mode_txt = "live feed" if cmp_item.get("is_live") else "cached benchmark snapshot (excl. GST & making)"
            pct = cmp_item.get("difference_pct", 0)
            cmp_word = "above" if pct > 0 else ("below" if pct < 0 else "equal to")
            lines.append(
                f"Market comparison ({cmp_item.get('purity')}, {mode_txt}, {cmp_item.get('observed_at_ist')}): "
                f"billed {format_inr(cmp_item.get('billed_rate_per_g'))}/g vs benchmark "
                f"{format_inr(cmp_item.get('reference_rate_per_g'))}/g ({abs(pct):.2f}% {cmp_word}). "
                f"Source: {cmp_item.get('source_name')}."
            )
            if cmp_item.get("is_purity_adjusted"):
                lines.append("Note: Silver 925 is compared against a 92.5% purity-adjusted estimate of Silver 999.")
            if abs(pct) > cmp_item.get("threshold_pct", 5.0):
                lines.append("A rate difference can reflect local market margins or design pricing — it does not automatically indicate dishonesty.")

    lines.append("Disclaimer: This report checks arithmetic and reference prices only. It does not certify physical purity or BIS hallmark authenticity.")
    return "\n".join(lines)


def _explain_bho(bill, arith, totals, items, comparisons, calc) -> str:
    if arith == "insufficient_data":
        return "एह बिल के पूरा जांच खातिर कुछ जानकारी कम बा (शुद्धता, वज़न, भा भाव)। कृपया फोटो से देख के सही जानकारी भरीं।"
    base = _explain_hi(bill, arith, totals, items, comparisons, calc)
    return "राउर बिल के सरल भोजपुरी-हिन्दी हिसाब:\n" + base


def _explain_mr(bill, arith, totals, items, comparisons, calc) -> str:
    if arith == "insufficient_data":
        return "या बिलाची पूर्ण तपासणी करण्यासाठी शुद्धता (22K/18K/925), निव्वळ वजन आणि दर यांची माहिती आवश्यक आहे. कृपया ती भरून पुन्हा तपासा."
    lines = [
        f"धातूची किंमत: {format_inr(totals.get('metal_value'))}.",
        f"मेकिंग चार्ज: {format_inr(totals.get('making_charge', 0))}.",
        f"कर / GST: {format_inr(totals.get('tax_amount', 0))}.",
    ]
    if arith == "calculation_error":
        lines.append(
            f"गणितात फरक आढळला: योग्य बेरीज {format_inr(totals.get('expected_amount'))}, "
            f"बिलावरील रक्कम {format_inr(totals.get('billed_amount'))}."
        )
    else:
        lines.append(f"बिलाची बेरीज योग्य आहे: एकूण {format_inr(totals.get('billed_amount'))}.")
    lines.append("टीप: ही केवळ बिल गणित व संदर्भ दराची माहिती आहे; प्रत्यक्ष शुद्धतेची खात्री BIS हॉलमार्कनेच होते.")
    return "\n".join(lines)


def _explain_ta(bill, arith, totals, items, comparisons, calc) -> str:
    if arith == "insufficient_data":
        return "இந்த பில்லை சரிபார்க்க தூய்மை (22K/18K/925), நிகர எடை மற்றும் விலை விவரங்கள் தேவை. அவற்றை உள்ளிட்டு மீண்டும் சரிபார்க்கவும்."
    lines = [
        f"உலோக மதிப்பு: {format_inr(totals.get('metal_value'))}.",
        f"செய்கூலி (Making charge): {format_inr(totals.get('making_charge', 0))}.",
        f"வரி / GST: {format_inr(totals.get('tax_amount', 0))}.",
    ]
    if arith == "calculation_error":
        lines.append(
            f"கணக்கீட்டு வித்தியாசம்: சரியான கூட்டுத்தொகை {format_inr(totals.get('expected_amount'))}, "
            f"பில் தொகை {format_inr(totals.get('billed_amount'))}."
        )
    else:
        lines.append(f"கணக்கீடு சரியாக உள்ளது: மொத்தம் {format_inr(totals.get('billed_amount'))}.")
    lines.append("குறிப்பு: இது பில் கணக்கீடு மற்றும் சந்தை குறிப்பு விலை ஒப்பீடு மட்டுமே. BIS ஹால்மார்க் மூலம் மட்டுமே தூய்மையை உறுதி செய்ய முடியும்.")
    return "\n".join(lines)


def _get_gemini_key() -> str:
    key = (current_app.config.get("GEMINI_API_KEY") or "").strip()
    if not key and has_request_context():
        key = (request.headers.get("X-Gemini-Key") or "").strip()
    return key


def _call_gemini(user_prompt: str) -> str | None:
    api_key = _get_gemini_key()
    if not api_key:
        return None
    model = current_app.config.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "system_instruction": {"parts": [{"text": _load_system_prompt()}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    try:
        resp = requests.post(url, json=payload, timeout=25)
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as exc:
        current_app.logger.warning("Gemini explanation failed, falling back to template: %s", exc)
        return None


def generate_bill_explanation(bill_dict: dict, calc: dict, comparisons: list[dict], language: str = "hi") -> tuple[str, str]:
    lang = language if language in SUPPORTED_LANGUAGES else "hi"
    lang_name = SUPPORTED_LANGUAGES[lang]["english_name"]

    if _get_gemini_key():
        context = {
            "bill": {"shop_name": bill_dict.get("shop_name"), "bill_date": bill_dict.get("bill_date")},
            "deterministic_calculation": calc,
            "benchmark_comparisons": comparisons,
        }
        prompt = (
            f"Explain this verified bill analysis in simple {lang_name} for an everyday Indian consumer. "
            "Use ONLY the numbers below. Mention source name, purity, timestamp, and whether the rate is live or a snapshot. "
            "Never accuse the shopkeeper of fraud.\n\n"
            + json.dumps(context, ensure_ascii=False, indent=2)
        )
        llm_text = _call_gemini(prompt)
        if llm_text:
            return llm_text, current_app.config.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

    return _generate_deterministic_explanation(bill_dict, calc, comparisons, lang), "deterministic-template-v1"


def _answer_general_question(q_lower: str, lang: str) -> str:
    from app.services.price_service import get_latest_rates

    rates = get_latest_rates()
    rate_map = {(r["product"], r["purity"]): r for r in rates}
    g24 = rate_map.get(("gold", "24K"))
    g22 = rate_map.get(("gold", "22K"))
    g18 = rate_map.get(("gold", "18K"))
    s999 = rate_map.get(("silver", "999"))
    s925 = rate_map.get(("silver", "925"))

    if any(w in q_lower for w in ("rate", "price", "भाव", "दाम", "आज", "today", "market")):
        if g22 and s999:
            if lang == "en":
                return (
                    f"Reference Bullion Benchmark ({g22['observed_at_ist']}, Excl. 3% GST & Making):\n"
                    f"• Gold 24K (999): {format_inr(g24['reference_price'])} / 10g\n"
                    f"• Gold 22K (916): {format_inr(g22['reference_price'])} / 10g\n"
                    f"• Gold 18K (750): {format_inr(g18['reference_price'])} / 10g\n"
                    f"• Silver 999: {format_inr(s999['reference_price'])} / kg\n"
                    f"• Silver 925 (purity-adjusted): {format_inr(s925['reference_price'])} / kg\n"
                    f"Source: {g22['source_name']} (cached snapshot)."
                )
            return (
                f"रेफरेंस बाज़ार भाव ({g22['observed_at_ist']}, 3% GST व मेकिंग छोड़कर):\n"
                f"• सोना 24K (999): {format_inr(g24['reference_price'])} / 10 ग्राम\n"
                f"• सोना 22K (916): {format_inr(g22['reference_price'])} / 10 ग्राम\n"
                f"• सोना 18K (750): {format_inr(g18['reference_price'])} / 10 ग्राम\n"
                f"• चांदी 999: {format_inr(s999['reference_price'])} / किलो\n"
                f"• चांदी 925 (अनुमानित): {format_inr(s925['reference_price'])} / किलो\n"
                f"स्रोत: {g22['source_name']}।"
            )

    if any(w in q_lower for w in ("925", "999", "purity", "शुद्धता", "carat", "कैरेट", "22k", "24k", "18k", "hallmark", "हॉलमार्क", "huid")):
        if lang == "en":
            return (
                "Gold & Silver Purity Guide:\n"
                "• 24K (999): 99.9% pure gold (coins/bars, too soft for most jewellery).\n"
                "• 22K (916): 91.6% pure gold — standard for Indian wedding jewellery.\n"
                "• 18K (750): 75% pure gold — common for studded/diamond rings.\n"
                "• Silver 999 vs 925: 999 is fine silver; 925 (Sterling) is 92.5% silver, common in anklets/ornaments.\n"
                "Always check the 6-digit BIS HUID hallmark on gold jewellery using the BIS Care app."
            )
        return (
            "सोने-चांदी की शुद्धता की पहचान:\n"
            "• 24K (999): 99.9% शुद्ध सोना (सिक्के/बिस्कुट के लिए, गहने कम बनते हैं)।\n"
            "• 22K (916): 91.6% शुद्ध सोना — शादी के गहनों के लिए सबसे आम।\n"
            "• 18K (750): 75% शुद्ध सोना — नग/हीरे वाली अंगूठी में उपयोग होता है।\n"
            "• चांदी 999 बनाम 925: 999 शुद्ध चांदी है; 925 (स्टर्लिंग) में 92.5% चांदी होती है (पायल आदि में)।\n"
            "हमेशा गहनों पर 6-अंकों का BIS HUID हॉलमार्क नंबर BIS Care ऐप से जांचें।"
        )

    if any(w in q_lower for w in ("gst", "tax", "टैक्स", "जीएसटी")):
        if lang == "en":
            return (
                "In India, gold and silver jewellery generally attracts 3% GST calculated on (Metal Value + Making Charges). "
                "Making charges themselves are not taxed separately at 5% when billed as part of the finished jewellery invoice — total GST on the jewellery bill is typically 3%."
            )
        return (
            "भारत में सोने-चांदी के गहनों पर आमतौर पर कुल (धातु की कीमत + मेकिंग चार्ज) पर 3% GST लगता है। "
            "बिल में यह हमेशा धातु की कीमत और मेकिंग चार्ज के बाद जोड़ा जाता है।"
        )

    if any(w in q_lower for w in ("making", "मजदूरी", "मेकिंग", "wastage", "वेस्टेज", "banwai", "बनवाई")):
        if lang == "en":
            return (
                "Making charges (बनवाई / मजदूरी) are the jeweller's craftsmanship fee, charged either per gram (₹/g) or as a percentage (%) of metal value. "
                "Wastage (छीजन) covers metal loss during crafting. Always confirm whether making is flat per gram or % before buying, and scan your bill here to verify the exact math."
            )
        return (
            "मेकिंग चार्ज (बनवाई/मजदूरी) गहने बनाने की फीस होती है — यह या तो प्रति ग्राम (₹/ग्राम) या सोने के भाव के प्रतिशत (%) में ली जाती है। "
            "वेस्टेज (छीजन) बनाने में होने वाले नुकसान के नाम पर जोड़ा जाता है। खरीद से पहले रेट पूछ लें और अपना बिल यहाँ स्कैन करके पूरा जोड़ जांचें।"
        )

    if lang == "en":
        return (
            "I can help you with:\n"
            "1. Today's Gold (24K/22K/18K) & Silver (999/925) benchmark rates\n"
            "2. Explaining GST (3%), making charges, wastage & BIS HUID hallmark\n"
            "3. Checking your own bill — scan a bill or load a Sample Bill to verify every rupee!"
        )
    return (
        "मैं आपकी इन बातों में मदद कर सकता हूँ:\n"
        "1. सोने (24K/22K/18K) और चांदी (999/925) का रेफरेंस बाज़ार भाव\n"
        "2. GST (3%), मेकिंग चार्ज, वेस्टेज और BIS HUID हॉलमार्क की जानकारी\n"
        "3. आपके बिल की पूरी जांच — ऊपर 'उदाहरण बिल लोड करें' या 'बिल स्कैन' से शुरू करें!"
    )


def answer_user_question(question: str, language: str = "hi", analysis_context: dict | None = None, bill_dict: dict | None = None) -> tuple[str, str]:
    lang = language if language in SUPPORTED_LANGUAGES else "hi"
    q_lower = (question or "").strip().lower()

    if _get_gemini_key():
        if analysis_context:
            ctx_str = json.dumps({"bill": bill_dict, "analysis": analysis_context}, ensure_ascii=False)
        else:
            from app.services.price_service import get_latest_rates
            ctx_str = json.dumps({"note": "No specific bill selected", "reference_rates": get_latest_rates()}, ensure_ascii=False)
        prompt = (
            f"User language: {SUPPORTED_LANGUAGES[lang]['english_name']}.\n"
            f"Verified backend context: {ctx_str}\n\n"
            f"Customer question: {question}\n"
            "Answer concisely, politely, strictly grounded in the context."
        )
        llm_text = _call_gemini(prompt)
        if llm_text:
            return llm_text, current_app.config.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

    # Deterministic grounded Q&A fallback
    if not analysis_context:
        return _answer_general_question(q_lower, lang), "deterministic-qa-v1"

    breakdown = analysis_context.get("breakdown") or {}
    totals = breakdown.get("totals") or {}
    items = breakdown.get("items") or []
    comparisons = analysis_context.get("comparisons") or []
    arith = analysis_context.get("arithmetic_status")

    if any(w in q_lower for w in ("making", "मजदूरी", "मेकिंग", "wastage", "वेस्टेज", "banwai", "बनवाई")):
        mc = totals.get("making_charge", 0)
        wc = totals.get("wastage_charge", 0)
        if lang == "en":
            return f"Making charge on this bill is {format_inr(mc)}" + (f" and wastage charge is {format_inr(wc)}." if wc else ".") + " This is separate from the metal value.", "deterministic-qa-v1"
        return f"इस बिल में आपसे {format_inr(mc)} मेकिंग चार्ज लिया गया है" + (f" और {format_inr(wc)} वेस्टेज चार्ज जोड़ा गया है।" if wc else "।") + " यह धातु की कीमत से अलग है।", "deterministic-qa-v1"

    if any(w in q_lower for w in ("gst", "tax", "टैक्स", "जीएसटी")):
        tx = totals.get("tax_amount", 0)
        if lang == "en":
            return f"Total tax/GST on this bill is {format_inr(tx)}. Jewellery in India commonly attracts 3% GST on metal value + making charges.", "deterministic-qa-v1"
        return f"इस बिल में कुल टैक्स/GST {format_inr(tx)} जोड़ा गया है। भारत में आमतौर पर सोने-चांदी के गहनों पर 3% GST लगता है।", "deterministic-qa-v1"

    if any(w in q_lower for w in ("weight", "वज़न", "वजन", "purity", "शुद्धता", "carat", "कैरेट", "22k", "18k", "925", "hallmark", "हॉलमार्क")):
        if items:
            it = items[0]
            if lang == "en":
                return (
                    f"Extracted net weight is {it.get('net_weight_g')}g with purity '{it.get('purity') or 'unspecified'}'. "
                    "Note: SahiDaam AI cannot verify physical purity or BIS hallmark authenticity from a bill photo.",
                    "deterministic-qa-v1",
                )
            return (
                f"बिल के अनुसार नेट वज़न {it.get('net_weight_g')} ग्राम और शुद्धता '{it.get('purity') or 'अस्पष्ट'}' है। "
                "नोट: बिल देखकर असली धातु की शुद्धता की गारंटी नहीं दी जा सकती — इसके लिए BIS हॉलमार्क (HUID) जांचें।",
                "deterministic-qa-v1",
            )

    if any(w in q_lower for w in ("rate", "price", "भाव", "दाम", "ज़्यादा", "ज्यादा", "overcharge", "fair", "सही", "महंगा", "extra")):
        if comparisons and comparisons[0].get("price_status") != "insufficient_data":
            c = comparisons[0]
            pct = c.get("difference_pct", 0)
            src = c.get("source_name")
            ts = c.get("observed_at_ist")
            word_hi = "ऊपर" if pct > 0 else "नीचे"
            word_en = "above" if pct > 0 else "below"
            if lang == "en":
                return (
                    f"The billed rate is {format_inr(c.get('billed_rate_per_g'))}/g vs benchmark {format_inr(c.get('reference_rate_per_g'))}/g "
                    f"({abs(pct):.2f}% {word_en}). Source: {src} ({ts}, excl. GST & making). "
                    "A difference alone does not mean dishonesty — retail rates vary by location and design.",
                    "deterministic-qa-v1",
                )
            return (
                f"आपसे {format_inr(c.get('billed_rate_per_g'))}/ग्राम दर लगाई गई है, जबकि रेफरेंस भाव {format_inr(c.get('reference_rate_per_g'))}/ग्राम है "
                f"({abs(pct):.2f}% {word_hi})। स्रोत: {src} ({ts}, GST व मेकिंग छोड़कर)। "
                "केवल दर के अंतर को धोखा नहीं मानना चाहिए — स्थानीय बाजार और डिज़ाइन से भाव बदल सकता है।",
                "deterministic-qa-v1",
            )

    if any(w in q_lower for w in ("total", "sum", "calculation", "हिसाब", "जोड़", "error", "गलती", "correct")):
        if arith == "calculation_error":
            if lang == "en":
                return (
                    f"Calculation error detected: expected total is {format_inr(totals.get('expected_amount'))}, "
                    f"but printed total is {format_inr(totals.get('billed_amount'))} (difference: {format_inr(abs(totals.get('difference', 0)))}).",
                    "deterministic-qa-v1",
                )
            return (
                f"हिसाब में अंतर मिला है: सही जोड़ {format_inr(totals.get('expected_amount'))} होना चाहिए, "
                f"जबकि बिल पर {format_inr(totals.get('billed_amount'))} लिखा है ({format_inr(abs(totals.get('difference', 0)))} का अंतर)।",
                "deterministic-qa-v1",
            )
        if arith == "verified":
            if lang == "en":
                return f"The bill arithmetic is verified: calculated total {format_inr(totals.get('expected_amount'))} matches printed total {format_inr(totals.get('billed_amount'))}.", "deterministic-qa-v1"
            return f"बिल का जोड़ पूरी तरह सही है: कुल {format_inr(totals.get('billed_amount'))} हिसाब से मेल खाता है।", "deterministic-qa-v1"

    return analysis_context.get("explanation") or _generate_deterministic_explanation(bill_dict or {}, breakdown, comparisons, lang), "deterministic-qa-v1"
