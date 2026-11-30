#!/usr/bin/env python3
"""
Visual beat finder: scans the transcript of one or more intel JSONs (from analyze_gameplay.py) for the
moments that deserve a graphic, and writes a compact Markdown table (source seconds) for planning:

- `change`: "de 100.000 a 245.000", "from 2M to 5M" -> both values and the % change
- `number`: amounts, money and percentages ("245 mil dólares", "30%", "1.5M")
- `compare`: "A vs B", "frente a", "más que", "compared to", "antes ... ahora"
- `list`: announced lists ("3 razones", "five steps") and their items ("primero", "second", "paso 2")
- `date`: years and month dates
- `entities`: names the speaker says (people, brands, places), for B-roll, logos and cutouts

Spanish and English. It reads digits and spelled-out numbers ("doscientos cuarenta y cinco mil").
It only proposes beats: the planner picks which ones get an effect.

    python3 beats.py --intel talk_intel.json [--intel narration_intel.json] [--out talk_beats.md]
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def norm(w: str) -> str:
    w = unicodedata.normalize("NFKD", w.lower())
    return "".join(c for c in w if not unicodedata.combining(c)).strip(".,;:!?¡¿\"'()[]«»…—–-")


UNITS = {
    "cero": 0, "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
    "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
    "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiuno": 21,
    "veintidos": 22, "veintitres": 23, "veinticuatro": 24, "veinticinco": 25, "treinta": 30, "cuarenta": 40,
    "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100, "ciento": 100,
    "doscientos": 200, "trescientos": 300, "cuatrocientos": 400, "quinientos": 500, "seiscientos": 600,
    "setecientos": 700, "ochocientos": 800, "novecientos": 900, "doscientas": 200, "trescientas": 300,
    "cuatrocientas": 400, "quinientas": 500, "seiscientas": 600, "setecientas": 700, "ochocientas": 800,
    "novecientas": 900,
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
SCALES = {"mil": 1e3, "thousand": 1e3, "k": 1e3, "millon": 1e6, "millones": 1e6, "million": 1e6,
          "millions": 1e6, "m": 1e6, "billion": 1e9, "billions": 1e9, "bn": 1e9, "billon": 1e12, "billones": 1e12}
WORD_SCALES = set(SCALES) - {"k", "m", "bn"}  # "m" alone is a letter, not "million"
HUNDRED = {"hundred", "hundreds"}
JOINERS = {"y", "and"}
PCT = {"%", "porciento", "percent"}
MONEY = {"dolares": "$", "dolar": "$", "usd": "$", "dollars": "$", "dollar": "$", "bucks": "$", "pesos": "$",
         "peso": "$", "euros": "€", "euro": "€", "eur": "€", "libras": "£", "pounds": "£", "soles": "S/"}
ORDINALS = {"primero", "primera", "segundo", "segunda", "tercero", "tercera", "cuarto", "cuarta", "quinto",
            "quinta", "first", "second", "third", "fourth", "fifth", "firstly", "secondly", "finally", "ultimo"}
STEP_WORDS = {"paso", "step", "numero", "number", "punto", "regla", "rule"}
LIST_NOUNS = {"razones", "cosas", "pasos", "tips", "consejos", "errores", "formas", "maneras", "claves", "trucos",
              "ideas", "reglas", "puntos", "reasons", "things", "steps", "ways", "mistakes", "rules", "tricks",
              "secrets", "secretos", "lessons", "lecciones", "herramientas", "tools", "decisiones",
              "decisions", "habitos", "habits", "preguntas", "questions", "motivos", "claves"}
COMPARE = {"vs", "versus", "frente", "comparado", "comparada", "compared", "than", "mientras", "contra",
           "against", "diferencia", "difference"}
COMPARE_PAIRS = {("mas", "que"), ("menos", "que"), ("en", "cambio"), ("a", "diferencia"), ("more", "than"),
                 ("less", "than"), ("instead", "of")}
MONTHS = {"enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre", "january", "february", "march", "april", "june", "july", "august",
          "september", "october", "november", "december"}
FROM, TO = {"de", "from", "desde"}, {"a", "to", "hasta", "al"}
STOP_CAPS = {"yo", "i", "el", "la", "los", "las", "un", "una", "y", "o", "pero", "que", "es", "en", "de", "si",
             "no", "ok", "okay", "bueno", "entonces", "the", "a", "and", "so", "but", "it", "this", "that"}
DIGITS = re.compile(r"^([$€£])?(\d+(?:[.,]\d+)*)(%|k|m|bn)?$", re.I)


def parse_digits(raw: str) -> Optional[Tuple[float, str]]:
    m = DIGITS.match(raw.strip(".,;:!?¡¿\"'()"))
    if not m:
        return None
    cur, body, suf = m.group(1), m.group(2), (m.group(3) or "").lower()
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", body):  # thousands separators: 100.000 / 100,000
        val = float(re.sub(r"[.,]", "", body))
    else:
        val = float(body.replace(",", "."))
    kind = f"money{cur}" if cur else "num"
    if suf == "%":
        kind = "pct"
    elif suf:
        val *= SCALES[suf]
    return val, kind


def read_number(toks: List[str], i: int) -> Optional[Tuple[float, str, int]]:
    """Parse a number starting at token i: (value, kind, index after it). kind: num | pct | money."""
    n = len(toks)
    first = parse_digits(toks[i])
    if first:
        val, kind = first
        j = i + 1
    elif norm(toks[i]) in UNITS or norm(toks[i]) in WORD_SCALES:
        total, group, j, seen = 0.0, 0.0, i, False
        while j < n:
            w = norm(toks[j])
            if w in UNITS:
                group += UNITS[w]
            elif w in HUNDRED and seen:
                group = max(group, 1) * 100
            elif w in WORD_SCALES:
                total += max(group, 1) * SCALES[w]
                group = 0.0
            elif w in JOINERS and seen and j + 1 < n and norm(toks[j + 1]) in UNITS:
                pass
            else:
                break
            seen, j = True, j + 1
        if not seen:
            return None
        val, kind = total + group, "num"
        if val == 1 and norm(toks[i]) in ("un", "una", "one") and j == i + 1:
            return None  # "un video", "one thing": an article, not an amount
    else:
        return None
    while j < n and norm(toks[j]) in WORD_SCALES:  # "100 mil", "2 millones"
        val *= SCALES[norm(toks[j])]
        j += 1
    w = norm(toks[j]) if j < n else ""
    if w in PCT:
        kind, j = "pct", j + 1
    elif w == "por" and j + 1 < n and norm(toks[j + 1]) == "ciento":
        kind, j = "pct", j + 2
    elif w in MONEY:
        kind, j = f"money{MONEY[w]}", j + 1
    return val, kind, j


def fmt_num(v: float, kind: str) -> str:
    s = f"{v:,.0f}".replace(",", ".") if v >= 1000 or v == int(v) else f"{v:g}"
    return s + "%" if kind == "pct" else (kind[5:] + s if kind.startswith("money") else s)


def words_of(intel_path: Path) -> List[Dict[str, Any]]:
    data = json.loads(intel_path.read_text(encoding="utf-8"))
    out = []
    for seg in data.get("segments", []):
        for k, w in enumerate(seg.get("words") or []):
            out.append({"w": w["w"], "s": float(w["s"]), "first": k == 0})
    return out


def find_beats(words: List[Dict[str, Any]]) -> Tuple[List[Tuple[float, str, str, int]], Dict[str, List[float]]]:
    toks = [w["w"] for w in words]
    beats: List[Tuple[float, str, str, int]] = []
    entities: Dict[str, List[float]] = {}
    used = set()
    numbers: List[Tuple[int, int, float, str]] = []
    i = 0
    while i < len(toks):
        r = read_number(toks, i)
        if r and r[2] > i:
            numbers.append((i, r[2], r[0], r[1]))
            i = r[2]
        else:
            i += 1
    # changes: "de A a B"
    for a, b in zip(numbers, numbers[1:]):
        between = [norm(t) for t in toks[a[1]:b[0]]]
        before = [norm(t) for t in toks[max(0, a[0] - 3):a[0]]]
        if b[0] - a[1] <= 4 and FROM & set(before) and TO & set(between):
            delta = (b[2] - a[2]) / a[2] * 100 if a[2] else 0.0
            kind = a[3] if a[3] != "num" else b[3]
            beats.append((words[a[0]]["s"], "change",
                          f"{fmt_num(a[2], kind)} → {fmt_num(b[2], kind)} ({delta:+.0f}%)", a[0]))
            used.update({a[0], b[0]})
    for start, end, val, kind in numbers:
        if start in used:
            continue
        nxt = norm(toks[end]) if end < len(toks) else ""
        if nxt in LIST_NOUNS:
            beats.append((words[start]["s"], "list", f"{fmt_num(val, 'num')} {nxt}", start))
        elif (start > 0 and norm(toks[start - 1]) in STEP_WORDS) and val < 20:
            beats.append((words[start]["s"], "list", f"{norm(toks[start - 1])} {fmt_num(val, 'num')}", start))
        elif kind == "num" and 1900 <= val <= 2100 and re.fullmatch(r"\d{4}", toks[start].strip(".,")):
            beats.append((words[start]["s"], "date", toks[start].strip(".,"), start))
        elif kind == "num" and val <= 31 and {norm(t) for t in toks[max(0, start - 1):end + 2]} & MONTHS:
            beats.append((words[start]["s"], "date", " ".join(toks[max(0, start - 1):end + 2]), start))
        elif kind != "num" or val >= 10:
            beats.append((words[start]["s"], "number", fmt_num(val, kind), start))
    for i, t in enumerate(toks):
        w = norm(t)
        pair = (w, norm(toks[i + 1])) if i + 1 < len(toks) else None
        if w in COMPARE or pair in COMPARE_PAIRS:
            beats.append((words[i]["s"], "compare", " ".join(toks[i:i + 2]), i))
        elif w in ORDINALS and (i == 0 or words[i]["first"] or toks[i - 1][-1:] in ".,:"):
            beats.append((words[i]["s"], "list", t.strip(".,:"), i))
        # entities: capitalized words that do not start a sentence
        raw = t.strip(".,;:!?¡¿\"'()")
        if raw[:1].isupper() and len(raw) > 2 and w not in STOP_CAPS and not words[i]["first"] \
                and toks[i - 1][-1:] not in ".!?" and not DIGITS.match(raw):
            entities.setdefault(raw, []).append(words[i]["s"])
    beats.sort()
    deduped = []
    for b in beats:  # one compare/list beat per 4 s is enough
        if deduped and b[1] == deduped[-1][1] and b[1] in ("compare", "list") and b[0] - deduped[-1][0] < 4:
            continue
        deduped.append(b)
    return deduped, entities


def context(toks: List[str], i: int, span: int = 6) -> str:
    text = " ".join(toks[max(0, i - span):i + span + 2]).replace("|", "/")
    return text if len(text) <= 70 else text[:67] + "…"


def main() -> None:
    ap = argparse.ArgumentParser(description="Find numbers, changes, comparisons, lists, dates and names to show on screen.")
    ap.add_argument("--intel", action="append", required=True, help="intel JSON (repeat for several sources)")
    ap.add_argument("--out", help="Markdown output (default: <first intel>_beats.md)")
    args = ap.parse_args()
    out = Path(args.out) if args.out else Path(re.sub(r"(_intel)?\.json$", "", args.intel[0]) + "_beats.md")
    lines = ["# Visual beats (source seconds)", ""]
    for path in map(Path, args.intel):
        if not path.is_file():
            sys.exit(f"Error: intel not found: {path}")
        words = words_of(path)
        toks = [w["w"] for w in words]
        beats, entities = find_beats(words)
        counts = {k: sum(1 for b in beats if b[1] == k) for k in ("change", "number", "compare", "list", "date")}
        lines += [f"## {path.name}: " + ", ".join(f"{v} {k}" for k, v in counts.items() if v), "",
                  "| t | kind | value | said |", "| --- | --- | --- | --- |"]
        lines += [f"| {t:.1f} | {k} | {v} | {context(toks, i)} |" for t, k, v, i in beats]
        top = sorted(entities.items(), key=lambda kv: (-len(kv[1]), kv[1][0]))[:25]
        if top:
            lines += ["", "Names: " + " · ".join(f"{n} ({', '.join(f'{t:.0f}' for t in ts[:3])})" for n, ts in top)]
        lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out} ({sum(1 for l in lines if l.startswith('| ') and not l.startswith('| t ') and not l.startswith('| ---'))} beats)")


if __name__ == "__main__":
    main()
