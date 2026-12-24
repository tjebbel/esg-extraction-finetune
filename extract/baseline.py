"""A rule-based baseline: regular expressions and keyword proximity, no model at all.

A fine-tuned model only earns its place if it beats what an afternoon of rules achieves on the
same test sets, and a strong prompted model as well. This extractor reads English and Dutch number
formats (1,234.5 / 1.234,5 / 1 234 / 1.2 million), converts MWh to kWh and kg to tonnes, adds up
hazardous and non-hazardous waste, and skips sentences about other years ("In 2023 it was ...").
It runs in milliseconds and needs no GPU, which is the bar the fine-tune has to clear.

    python -m extract.evaluate --rules
"""
from __future__ import annotations

import re

from .schema import empty, normalize, to_json

_NUMBER = r"(?<![\w.,])(\d{1,3}(?:[ .,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)(?:\s*(million|miljoen|mln))?"
_UNITS = {
    "mwh": r"mwh|megawatt-?hours?|megawattuur",
    "kwh": r"kwh|kilowatt-?hours?|kilowattuur",
    "m3": r"m3|m³|cubic met(?:re|er)s?|kubieke meters?",
    "litres": r"lit(?:re|er)s?|l\b",
    "gj": r"gj|gigajoules?",
    "kg": r"kg|kilos?|kilograms?",
    "tonnes": r"tonnes?|tons?|t\b",
    "fte": r"fte|full-time equivalents?",
    "people": r"people|persons|employees|staff|colleagues|medewerkers|werknemers|mensen|collega'?s|personeelsleden|man\b",
}
_MENTION = re.compile(_NUMBER + r"\s*(" + "|".join(f"(?P<{k}>{v})" for k, v in _UNITS.items()) + r")", re.IGNORECASE)
_YEAR = re.compile(r"\b(20[12]\d)\b")

_KEYWORDS = {
    "gas": r"gas|aardgas|ketel|boiler",
    "water": r"water",
    "diesel": r"diesel",
    "petrol": r"petrol|benzine|gasoline|euro ?95",
    "heat": r"district heat|stadswarmte|stadsverwarming|warmtenet|warmte|heat network|heating network",
    "waste": r"waste|afval",
    "renewable": r"renewable|hernieuwbaar|groene stroom|green electricity|solar|zonne|zonnepane|zondak|zonnedak|wind|eigen opwek|self-generated|own generation",
    "subset": r"of which|waarvan|daarvan|thereof|of it\b|of the electricity|van de stroom",
    "total": r"in total|in totaal|totaal|total|combined|samen",
    "other_year": r"last year|previous year|prior year|vorig jaar|het jaar ervoor|a year earlier|een jaar eerder",
}
_DUTCH = re.compile(
    r"\b(de|het|een|en|van|waarvan|daarvan|verbruik\w*|medewerkers|werknemers|collega'?s|groet\w*|jaar|bedroeg|kwam|uit|"
    r"elektriciteit|stroom|liter|kubieke|ging|leverde|btw|totaal|stadswarmte|ketels?|bedragen|onttrokken|afval|zonnedak|"
    r"zonnepanelen|aardgas|benzine|kilowattuur|ton|overzicht|kalenderjaar)\b",
    re.IGNORECASE,
)
_LABELLED_COUNT = re.compile(r"\b(medewerkers|werknemers|personeel|employees|staff|headcount|people)\s*[-:–]\s*(\d{1,5})\b", re.IGNORECASE)


def _value(raw: str, scale: str | None, dutch: bool) -> float:
    text = raw.replace(" ", "")
    if "." in text and "," in text:  # both: the last one is the decimal mark
        decimal = "," if text.rfind(",") > text.rfind(".") else "."
        text = text.replace("." if decimal == "," else ",", "").replace(decimal, ".")
    elif "," in text or "." in text:
        mark = "," if "," in text else "."
        groups = text.split(mark)
        thousands = len(groups) > 2 or (len(groups[-1]) == 3 and (dutch if mark == "." else not dutch))
        text = text.replace(mark, "") if thousands else text.replace(mark, ".")
    value = float(text)
    return value * 1_000_000 if scale else value


def _clauses(text: str) -> list[str]:
    parts = re.split(r"\n+|(?<=[a-z0-9³)%])\.\s+(?=[A-Z])|;\s*", text)
    return [p.strip() for p in parts if p.strip()]


def _has(name: str, text: str) -> bool:
    return re.search(_KEYWORDS[name], text, re.IGNORECASE) is not None


def reporting_year(text: str) -> int | None:
    labelled = re.search(r"(?:year|jaar|over|for|in|overview of|overzicht|figures for|gegevens over|boekjaar)\W{0,3}(20[12]\d)", text, re.IGNORECASE)
    if labelled:
        return int(labelled.group(1))
    years = _YEAR.findall(text)
    return int(years[0]) if years else None


def extract(text: str) -> dict:
    record = empty()
    dutch = len(_DUTCH.findall(text)) >= 2
    year = reporting_year(text)
    record["reporting_year"] = year
    waste_parts: list[float] = []
    waste_total: float | None = None

    for clause in _clauses(text):
        other_years = {int(y) for y in _YEAR.findall(clause)} - ({year} if year else set())
        if other_years or _has("other_year", clause):
            continue  # a comparison with another year, not this year's figure
        for m in _MENTION.finditer(clause):
            unit = next(k for k in _UNITS if m.group(k))
            value = _value(m.group(1), m.group(2), dutch)
            before = clause[max(0, m.start() - 60): m.start()]
            near = clause[max(0, m.start() - 60): m.end() + 40]
            if unit in ("kwh", "mwh"):
                kwh = value * 1000 if unit == "mwh" else value
                if _has("heat", near) and unit == "mwh" and record["district_heat_gj"] is None:
                    record["district_heat_gj"] = value * 3.6
                elif record["electricity_kwh"] is None and not (_has("subset", before) and _has("renewable", near)):
                    record["electricity_kwh"] = kwh  # the first electricity figure is the total
                elif _has("renewable", near) and record["renewable_electricity_kwh"] is None:
                    record["renewable_electricity_kwh"] = kwh  # a later figure about solar, wind or green power
            elif unit == "m3":
                if _has("water", near) and not _has("gas", before[-25:]):
                    record["water_m3"] = record["water_m3"] or value
                elif _has("gas", near):
                    record["natural_gas_m3"] = record["natural_gas_m3"] or value
            elif unit == "litres":
                if _has("diesel", near):
                    record["diesel_litres"] = record["diesel_litres"] or value
                elif _has("petrol", near):
                    record["petrol_litres"] = record["petrol_litres"] or value
                elif _has("water", near):
                    record["water_m3"] = record["water_m3"] or value / 1000
            elif unit == "gj":
                record["district_heat_gj"] = record["district_heat_gj"] or value
            elif unit in ("kg", "tonnes") and _has("waste", near):
                tonnes = value / 1000 if unit == "kg" else value
                if _has("total", before):
                    waste_total = tonnes
                else:
                    waste_parts.append(tonnes)
            elif unit == "fte":
                record["employees_fte"] = record["employees_fte"] or value
            elif unit == "people" and value == int(value):
                record["employees_headcount"] = record["employees_headcount"] or int(value)

    if record["employees_headcount"] is None and (labelled := _LABELLED_COUNT.search(text)):
        record["employees_headcount"] = int(labelled.group(2))
    if waste_total is not None or waste_parts:
        record["waste_tonnes"] = waste_total if waste_total is not None else sum(waste_parts)
    return normalize(record)


class RulePredictor:
    name = "rules (regex, no model)"

    def predict(self, text: str) -> str:
        return to_json(extract(text))
