#!/usr/bin/env python3
"""Count plain facts about a text: pronouns, hedges, and details that can be checked.

It does NOT detect lies, and no text counter can. Use it to find what to verify and to
see how one person's text differs from their own usual writing.

Standard library only, no network, writes nothing. Handles English, Hindi (Devanagari)
and Hinglish. Other languages still get length and checkable details.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

WORD = re.compile(r"[^\W\d_](?:[^\W\d_]|[\u0900-\u0903\u093a-\u094f\u0962\u0963\u200c\u200d']|[\u0300-\u036f])*")
SENTENCE = re.compile(r"(?:[.!?]+(?=\s|$)|[\u0964\u0965]+|\n+)")

SELF = {
    "english": {"i", "me", "my", "mine", "myself", "i'm", "i've", "i'd", "i'll"},
    "hindi": set("मैं मैंने मुझे मुझको मेरा मेरी मेरे मुझसे मुझमें".split()),
    "hinglish": set("maine mujhe mujhko mera meri mere mujhse main mai".split()),
}
GROUP = {
    "english": {"we", "us", "our", "ours", "ourselves", "we're", "we've", "we'd", "we'll"},
    "hindi": set("हम हमने हमें हमको हमारा हमारी हमारे हमसे".split()),
    "hinglish": set("hum humne hume humein humko hamara hamari hamare humse".split()),
}
HEDGES = {
    "english": ["maybe", "perhaps", "probably", "possibly", "i think", "i guess", "sort of", "kind of", "as far as i know",
                "i don't remember", "i can't recall", "not sure"],
    "hindi": ["शायद", "लगभग", "मुझे लगता है", "याद नहीं", "पता नहीं"],
    "hinglish": ["shayad", "lagbhag", "mujhe lagta hai", "yaad nahi", "pata nahi"],
}
HINGLISH_MARKERS = set("hai hain nahi nahin kya kyu kyun ka ki ke ko se tha thi the aur bhi toh mein raha rahi kar karo".split())
UNAMBIGUOUS_HINGLISH = HINGLISH_MARKERS - {"the", "ka", "ki", "ke", "ko", "se"}

# "Main" is both the English adjective and Hinglish for "I". These neighbours mark the adjective.
BEFORE_ENGLISH_MAIN = set("the a an my our your his her their its these those another other".split())
AFTER_ENGLISH_MAIN = set(
    "reason reasons road gate point points thing things problem problems issue issues door market course idea entrance "
    "branch topic cause purpose goal concern character role menu page folder file event task part focus question street "
    "bazaar bazar chowk line switch difference source stage city target aim theme function floor hall".split())
# After these, "main" can be either: "main office gaya tha" (I went) or "main office band hai" (the head office).
UNCLEAR_AFTER_MAIN = set("office building baat kaam block station team meeting account".split())

# \b does not work after Hindi vowel signs, so these mark the edges of a word in both scripts.
LEFT, RIGHT = r"(?<![\w\u0900-\u0963\u0970-\u097f])", r"(?![\w\u0900-\u0963\u0970-\u097f])"
DAY = r"(?:0?[1-9]|[12]\d|3[01])"
MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?"
         r"|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
MONTH_HINDI = ("(?:जनवरी|फरवरी|फ़रवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|सितम्बर|अक्टूबर|अक्तूबर|नवंबर|नवम्बर|दिसंबर|दिसम्बर)")
DAY_WORDS = (
    "yesterday today tomorrow monday tuesday wednesday thursday friday saturday sunday "
    "aaj kal parso parson narso "
    "somvar somwar somvaar somwaar mangalvar mangalwar mangalvaar mangalwaar budhvar budhwar budhvaar budhwaar "
    "guruvar guruwar guruvaar guruwaar brihaspativar brihaspatiwar veervar veerwar virvar "
    "shukravar shukrawar shukravaar shukrawaar shukrvar shukrwar shanivar shaniwar shanivaar shaniwaar "
    "ravivar raviwar ravivaar raviwaar itvar itwar itvaar itwaar "
    "आज कल परसों नरसों सोमवार मंगलवार बुधवार गुरुवार गुरूवार बृहस्पतिवार वीरवार शुक्रवार शनिवार रविवार इतवार").split()
ONLY_IF_HINDI = {"parson"}  # also an English word
# A number pair or decimal followed by one of these is an amount, a range or a score, not a date or a time.
UNITS = (r"\s?(?:%|(?:people|persons?|days?|weeks?|months?|years?|hours?|hrs?|minutes?|mins?|seconds?|times|marks|points"
         r"|inch(?:es)?|cm|mm|km|kms|kg|kgs|gm|grams?|ml|litres?|liters?|feet|ft|met(?:er|re)s?|gb|mb|cups?|percent|stars?"
         r"|lakhs?|lacs?|crores?|rupees|rupaye|rupay|log|din|dino|hafte|mahine|saal|ghante|ghanta|baar|baje)"
         r"(?!\w)|(?:लोग|दिन|हफ्ते|महीने|साल|घंटे|मिनट|बार|बजे|रुपये|रुपए|लाख|करोड़))")

CHECKABLE = {
    "times": r"\b\d{1,2}:\d{2}\s?(?:am|pm)?\b"
             rf"|(?<![₹$€£\d.,])(?<!\brs)(?<!\brs[\s.])(?<!\brs\.\s)\b\d{{1,2}}\.\d{{2}}(?:\s?(?:am|pm)\b|\b(?!{UNITS.replace('|baje', '').replace('|बजे', '')}))"
             r"|\b\d{1,2}\s?(?:am|pm|baje)\b|\d{1,2}\s?बजे",
    "dates": r"\b(?:19|20)\d{2}-\d{1,2}-\d{1,2}\b"
             r"|\b\d{1,2}([/-])\d{1,2}\1\d{2,4}\b"
             rf"|\b(?!24/7\b)(?:{DAY}[/-](?:0?[1-9]|1[0-2])|(?:0?[1-9]|1[0-2])[/-]{DAY})\b(?![/-]\d)(?!{UNITS})"
             rf"|\b{DAY}(?:st|nd|rd|th)?\s{MONTH}\b"
             rf"|\b{MONTH}\s{DAY}(?:st|nd|rd|th)?\b"
             rf"|(?<!\d)\d{{1,2}}\s?{MONTH_HINDI}{RIGHT}|{LEFT}{MONTH_HINDI}\s\d{{1,2}}(?!\d)"
             rf"|{LEFT}(?:{'|'.join(sorted(DAY_WORDS, key=len, reverse=True))}){RIGHT}",
    "money": r"(?:₹|(?<!\w)rs\.?\s?|(?<!\w)inr\s?|\$|€|£)\s?\d(?:[\d,]{0,20}\d)?(?:\.\d+)?\s?(?:k|lakh|lac|crore|cr|m)?\b"
             r"|\b\d(?:[\d,]{0,20}\d)?(?:\.\d+)?\s?(?:lakh|lac|crore|rupees|rupaye|rupay|rs)\b"
             r"|(?<!\d)\d(?:[\d,]{0,20}\d)?(?:\.\d+)?\s?(?:लाख|करोड़|रुपये|रुपए|रुपया|रुपयों)" + RIGHT,
    "links": r"https?://\S+",
}
# Text is normalised before matching, so the patterns must be too: "ड़" can be stored in two ways.
CHECKABLE = {k: unicodedata.normalize("NFC", v) for k, v in CHECKABLE.items()}


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    return text.translate({0x2018: "'", 0x2019: "'", 0x02BC: "'", 0x201C: '"', 0x201D: '"'})


def languages(text: str, words: list[str]) -> list[str]:
    found = []
    if re.search(r"[\u0900-\u097f]", text):
        found.append("hindi")
    if len(UNAMBIGUOUS_HINGLISH & set(words)) >= 2:
        found.append("hinglish")
    latin = [w for w in words if w.isascii()]
    english = {"the", "and", "is", "was", "to", "of", "a", "in", "it", "that", "you", "i", "for", "not", "this"}
    if latin and (len(english & set(latin)) >= 2 or (not found and english & set(latin))):
        found.append("english")
    return found


def english_main(words: list[str], i: int) -> bool:
    """True if words[i], which is "main", is the English adjective and not Hinglish for "I"."""
    before = words[i - 1] if i else ""
    after = words[i + 1] if i + 1 < len(words) else ""
    if before in BEFORE_ENGLISH_MAIN or after in AFTER_ENGLISH_MAIN:
        return True
    if after in UNCLEAR_AFTER_MAIN:
        # "I" takes hoon, tha, gaya and so on. A plain "hai" that comes first belongs to the office, not to me.
        for word in words[i + 2:i + 7]:
            if word in {"hai", "hain"}:
                return True
            if word in {"hoon", "hun", "hu", "tha", "thi", "gaya", "gayi"} or word.endswith(("unga", "ungi", "oonga", "oongi")):
                return False
    return False


def analyse(raw: str) -> dict[str, Any]:
    text = clean(raw)
    lower = text.lower()
    words = [w.lower() for w in WORD.findall(text)]
    total = len(words)
    sents = [n for n in (len(WORD.findall(s)) for s in SENTENCE.split(text)) if n]
    langs = languages(text, words)
    per100 = lambda n: round(100 * n / total, 1) if total else 0.0  # noqa: E731

    not_me = {i for i, w in enumerate(words) if w == "main" and english_main(words, i)}

    def pick(table: dict[str, set[str]]) -> int:
        vocab = set().union(*(table[x] for x in langs)) if langs else set()
        return sum(w in vocab for i, w in enumerate(words) if i not in not_me)

    hedges = {}
    for lang in langs:
        for phrase in HEDGES[lang]:
            n = len(re.findall(rf"(?<!\w){re.escape(phrase)}(?!\w)", lower))
            if n:
                hedges[phrase] = n
    details = {k: sorted({m.group(0).strip() for m in re.finditer(p, lower)}) for k, p in CHECKABLE.items()}
    if not {"hindi", "hinglish"} & set(langs):
        details["dates"] = [d for d in details["dates"] if d not in ONLY_IF_HINDI]
    details = {k: v for k, v in details.items() if v}
    count = sum(len(v) for v in details.values())
    return {
        "languages_handled": langs or ["none: only length and checkable details are valid"],
        "words": total, "sentences": len(sents),
        "words_per_sentence": round(sum(sents) / len(sents), 1) if sents else 0,
        "i_me_my_per_100_words": per100(pick(SELF)) if langs else None,
        "we_us_our_per_100_words": per100(pick(GROUP)) if langs else None,
        "hedges_per_100_words": per100(sum(hedges.values())) if langs else None,
        "hedges_found": hedges,
        "checkable_details": details, "checkable_details_per_100_words": per100(count),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--text-file", required=True)
    p.add_argument("--baseline-file", help="the same person's ordinary writing, same language and setting")
    a = p.parse_args()

    def read(name: str) -> str:
        try:
            return Path(name).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            sys.exit(f"Error: cannot read {name} as UTF-8 text ({exc.__class__.__name__})")

    target = analyse(read(a.text_file))
    out: dict[str, Any] = {"text": target}
    warnings = ["These counts cannot show whether someone is lying."]
    if target["words"] < 100:
        warnings.append(f"Only {target['words']} words. Rates from so little text are noise.")
    if a.baseline_file:
        base = analyse(read(a.baseline_file))
        out["baseline"] = base
        if base["words"] < 300:
            warnings.append(f"Baseline is only {base['words']} words. Under about 300 it does not show a habit.")
        if base["languages_handled"] != target["languages_handled"]:
            warnings.append("The two texts use different languages, so do not compare the rates.")
        else:
            out["difference_from_baseline"] = {
                k: round(target[k] - base[k], 1) for k in target
                if (k.endswith("per_100_words") or k == "words_per_sentence")
                and target[k] is not None and base[k] is not None
            }
    out["warnings"] = warnings
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
