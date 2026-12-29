"""Election-text sentiment v2.

v1 trusted SnowNLP or VADER and then added a small lexicon nudge. On political
text SnowNLP sits near 0 or 1, so the nudge disappeared. v2 treats a negation-aware
lexicon as the main signal when it fires, and shrinks the general-purpose score
when it does not. PTT push/boo is a second signal, blended only for that platform.

Scores stay on [-1, 1]. This is an Extension scorer, not a county forecast.
"""
from __future__ import annotations

ZH_POS = (
    "凍蒜 支持 加油 當選 勝選 穩贏 必勝 看好 信任 清廉 給力 翻轉 希望 優秀 團結 改革 推爆 讚"
).split()
ZH_NEG = (
    "賣台 腐敗 貪污 黑金 可惡 垃圾 騙子 舔共 無能 下台 背叛 謊言 骯髒 討厭 腦殘 "
    "網軍 側翼 詐騙 黑箱 獨裁 大撒幣 仇恨 滾"
).split()
EN_POS = (
    "landslide victory win winner support endorse hopeful optimistic "
    "trust honest reform turnout"
).split()
EN_NEG = (
    "corrupt corruption liar fraud scandal incompetent disaster "
    "hate racist fascist crook loser rigged"
).split()
ZH_NEGATION = ("不", "沒", "未", "別", "非", "勿")
EN_NEGATION = ("not", "no", "never", "n't", "without")

# Markers used only to drop posts that talk about both camps at once.
TW_LEFT = ("蔡英文", "小英", "賴清德", "民進黨")
TW_RIGHT = ("朱立倫", "韓國瑜", "韓總", "侯友宜", "國民黨")
US_LEFT = ("clinton", "hillary", "biden", "harris", "kamala", "democrat")
US_RIGHT = ("trump", "republican", "gop")


def _hits(text: str, words: tuple[str, ...], negations: tuple[str, ...], sign: float) -> tuple[float, int]:
    total = 0.0
    n = 0
    lower = text.lower()
    for w in sorted(words, key=len, reverse=True):
        needle = w.lower()
        start = 0
        while True:
            i = lower.find(needle, start)
            if i < 0:
                break
            pre = lower[max(0, i - 3):i]
            flipped = any(mark in pre for mark in negations)
            total += -sign if flipped else sign
            n += 1
            start = i + len(needle)
    return total, n


def lexicon_score(text: str, lang: str) -> tuple[float | None, int]:
    if not text:
        return None, 0
    if lang == "zh":
        pos, n_pos = _hits(text, ZH_POS, ZH_NEGATION, 1.0)
        neg, n_neg = _hits(text, ZH_NEG, ZH_NEGATION, -1.0)
    else:
        pos, n_pos = _hits(text, EN_POS, EN_NEGATION, 1.0)
        neg, n_neg = _hits(text, EN_NEG, EN_NEGATION, -1.0)
    n = n_pos + n_neg
    if n == 0:
        return None, 0
    return max(-1.0, min(1.0, (pos + neg) / n)), n


def blend_text(base: float, lex: float | None) -> float:
    """Lexicon leads when it matches. Otherwise shrink the generic score."""
    base = max(-1.0, min(1.0, float(base)))
    if lex is None:
        return max(-1.0, min(1.0, 0.55 * base))
    return max(-1.0, min(1.0, 0.70 * lex + 0.30 * base))


def blend_push(text_score: float, push_balance: float | None) -> float:
    if push_balance is None:
        return text_score
    push_balance = max(-1.0, min(1.0, float(push_balance)))
    return max(-1.0, min(1.0, 0.65 * text_score + 0.35 * push_balance))


def cross_camp(text: str, country: str) -> bool:
    blob = (text or "").lower()
    if country == "TW":
        return any(w in text for w in TW_LEFT) and any(w in text for w in TW_RIGHT)
    return any(w in blob for w in US_LEFT) and any(w in blob for w in US_RIGHT)


def label(score: float) -> str:
    if score > 0.05:
        return "pos"
    if score < -0.05:
        return "neg"
    return "neu"
