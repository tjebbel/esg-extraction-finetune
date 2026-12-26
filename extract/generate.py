"""Synthetic training data: texts an SME might send, in English and Dutch, with known answers.

Each example is drawn as a record of true values first, then written out as an email, a
note, a paragraph or a small table. The writing varies the things that trip up small
models: units (kWh or MWh, kg or tonnes, litres or m3 of water), number formats
(1,234.5 against 1.234,5, "1.2 million", spaces as thousands separators), word order,
and distractors such as invoice totals, VAT, postcodes, targets and last year's figures.

Every list of phrasings is split: the last two phrasings of each list are only used
for the test set, so the test measures phrasing the model never saw in training.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .schema import clean_text, normalize

HELD_OUT = 2  # phrasings per list reserved for the test split

# ----------------------------------------------------------------------------- phrasings

FACTS: dict[str, dict[str, list[str]]] = {
    "electricity_kwh": {
        "en": ["Electricity consumption came to {q}.", "We used {q} of electricity.", "Electricity: {q}",
               "Our power use was {q}.", "The electricity meter shows {q} for the year.", "Total electricity use: {q}.",
               "We consumed {q} of grid and solar electricity combined.", "Electricity purchased and self-generated: {q}."],
        "nl": ["Het stroomverbruik kwam uit op {q}.", "We verbruikten {q} elektriciteit.", "Elektriciteit: {q}",
               "Ons elektriciteitsverbruik was {q}.", "De meter gaf {q} stroom aan over het jaar.", "Totaal stroomverbruik: {q}.",
               "In totaal ging er {q} aan elektriciteit doorheen.", "Verbruik elektra: {q}."],
    },
    "renewable_electricity_kwh": {
        "en": ["Our panels generated {q}.", "Solar generation on site: {q}.", "Of that, {q} was renewable.", "Renewable electricity: {q}.", "{q} came from our own solar panels.",
               "Green electricity accounted for {q}.", "Our solar roof supplied {q} of it.", "{q} of the electricity was certified green power."],
        "nl": ["Onze panelen wekten {q} op.", "Eigen opwek met zon: {q}.", "Daarvan was {q} groene stroom.", "Hernieuwbare elektriciteit: {q}.", "{q} kwam van onze eigen zonnepanelen.",
               "Het groene deel bedroeg {q}.", "Ons zonnedak leverde daarvan {q}.", "{q} van de stroom was gecertificeerd groen."],
    },
    "natural_gas_m3": {
        "en": ["The building is heated with gas: {q}.", "Gas for space heating: {q}.", "Natural gas use was {q}.", "Gas: {q}", "We burned {q} of natural gas for heating.", "The gas bill covers {q}.",
               "Gas consumption for the year: {q}.", "Our boilers used {q} of gas.", "Heating gas came to {q}."],
        "nl": ["Het pand wordt met gas verwarmd: {q}.", "Gas voor het verwarmen van de hal: {q}.", "Het gasverbruik was {q}.", "Gas: {q}", "We stookten {q} aardgas.", "De gasrekening gaat over {q}.",
               "Aardgasverbruik over het jaar: {q}.", "De ketels verbruikten {q} gas.", "Voor verwarming ging er {q} gas doorheen."],
    },
    "diesel_litres": {
        "en": ["The vans used {q} of diesel.", "Diesel: {q}", "Diesel consumption was {q}.", "Our trucks burned {q} of diesel.",
               "We fuelled {q} of diesel for the fleet.", "Diesel for machinery and vehicles: {q}.", "The fuel card shows {q} of diesel."],
        "nl": ["De bussen verbruikten {q} diesel.", "Diesel: {q}", "Het dieselverbruik was {q}.", "Onze vrachtwagens tankten {q} diesel.",
               "Voor het wagenpark tankten we {q} diesel.", "Diesel voor machines en voertuigen: {q}.", "De tankpas laat {q} diesel zien."],
    },
    "petrol_litres": {
        "en": ["Petrol use was {q}.", "Petrol: {q}", "The lease cars used {q} of petrol.", "We bought {q} of petrol.",
               "Company cars ran on {q} of petrol.", "Gasoline: {q}."],
        "nl": ["Het benzineverbruik was {q}.", "Benzine: {q}", "De leaseauto's verbruikten {q} benzine.", "We kochten {q} benzine.",
               "De bedrijfsauto's reden op {q} benzine.", "Euro 95: {q}."],
    },
    "district_heat_gj": {
        "en": ["District heating: {q}.", "We took {q} of heat from the district heating network.", "Heat supplied by the city network came to {q}.",
               "District heat use was {q}.", "{q} of heat came in through the district heating connection.", "Heat from the network: {q}.",
               "The heat supplier invoiced {q}.", "The heat network delivered {q}.", "Purchased heat: {q}."],
        "nl": ["Stadsverwarming: {q}.", "We namen {q} warmte af van het warmtenet.", "De warmtelevering kwam uit op {q}.",
               "Het verbruik van stadswarmte was {q}.", "{q} warmte via het warmtenet.", "Warmte van het net: {q}.",
               "De warmteleverancier factureerde {q}.", "Het warmtenet leverde {q}.", "Ingekochte warmte: {q}."],
    },
    "employees_headcount": {
        "en": ["We employ {q} people.", "Headcount: {q}.", "The company has {q} employees.", "There are {q} people on the payroll.",
               "Staff: {q}.", "Our team counts {q} employees.", "{q} people work for us."],
        "nl": ["We hebben {q} medewerkers in dienst.", "Aantal medewerkers: {q}.", "Het bedrijf telt {q} werknemers.",
               "Er staan {q} mensen op de loonlijst.", "Personeel: {q}.", "Ons team bestaat uit {q} collega's.", "Er werken {q} mensen bij ons."],
    },
    "employees_fte": {
        "en": ["FTE: {q}.", "The workforce equals {q} FTE.", "We have {q} FTE on staff.", "In full-time equivalents: {q}.", "{q} FTE in total."],
        "nl": ["Fte: {q}.", "Het personeelsbestand is {q} fte.", "We hebben {q} fte in dienst.", "Omgerekend naar voltijd: {q} fte.", "In totaal {q} fte."],
    },
    "waste_tonnes": {
        "en": ["We produced {q} of waste.", "Waste: {q}.", "Total waste came to {q}.", "Our waste contractor collected {q}.",
               "{q} of commercial waste.", "Residual and recyclable waste together: {q}.", "The waste statement adds up to {q}.",
               "The skips held {q} of waste this year.", "Waste disposed of and recycled: {q}."],
        "nl": ["We produceerden {q} afval.", "Afval: {q}.", "Het totale afval kwam uit op {q}.", "De afvalverwerker haalde {q} op.",
               "{q} bedrijfsafval.", "Restafval en gescheiden stromen samen: {q}.", "De afvalopgave telt op tot {q}.",
               "In de containers ging dit jaar {q} afval.", "Afgevoerd en gerecycled afval: {q}."],
    },
    "water_m3": {
        "en": ["Water use was {q}.", "Water: {q}.", "We drew {q} of water from the mains.", "The water bill shows {q}.",
               "Tap water consumption came to {q}.", "Water withdrawn: {q}."],
        "nl": ["Het waterverbruik was {q}.", "Water: {q}.", "We gebruikten {q} leidingwater.", "De waterrekening toont {q}.",
               "Het verbruik van kraanwater kwam uit op {q}.", "Onttrokken water: {q}."],
    },
}

SPLIT_WASTE = {
    "en": ["Hazardous waste was {a} and non-hazardous waste {b}.", "Waste: {a} hazardous, {b} other.",
           "Hazardous waste {a}, non-hazardous waste {b}.", "The waste log shows {a} hazardous and {b} non-hazardous.",
           "Of the waste, {a} was hazardous and {b} non-hazardous.", "We disposed of {a} of hazardous and {b} of regular waste."],
    "nl": ["Gevaarlijk afval: {a}, overig afval: {b}.", "Afval: {a} gevaarlijk en {b} overig.",
           "Gevaarlijk afval {a}, niet-gevaarlijk afval {b}.", "Volgens het afvalregister {a} gevaarlijk en {b} niet-gevaarlijk.",
           "Daarvan was {a} gevaarlijk afval en {b} overig afval.", "We voerden {a} gevaarlijk en {b} gewoon afval af."],
}

YEAR_INTROS = {
    "en": ["Figures for {y}.", "Here are our numbers for {y}.", "Reporting year: {y}.", "Below the data for financial year {y}.",
           "Our {y} figures:", "Overview of {y}.", "This covers calendar year {y}."],
    "nl": ["Cijfers over {y}.", "Hierbij onze gegevens over {y}.", "Verslagjaar: {y}.", "Hieronder de gegevens over boekjaar {y}.",
           "Onze cijfers van {y}:", "Overzicht {y}.", "Dit betreft kalenderjaar {y}."],
}

PREVIOUS = {
    "en": [" ({py}: {q})", " Compared with {q} in {py}.", " In {py} it was {q}."],
    "nl": [" ({py}: {q})", " Vergeleken met {q} in {py}.", " In {py} was dat {q}."],
}

DISTRACTORS = {
    "en": ["The invoice total was EUR {m}.", "Invoice number {inv}.", "Prices include 21% VAT.", "Address: {street} {nr}, {pc} {city}.",
           "Questions? Call +31 6 {phone}.", "Our target is {p}% less CO2 by 2030.", "Energy costs were EUR {m}."],
    "nl": ["Het factuurbedrag was € {m}.", "Factuurnummer {inv}.", "Bedragen zijn inclusief 21% btw.", "Adres: {street} {nr}, {pc} {city}.",
           "Vragen? Bel 06-{phone}.", "Ons doel is {p}% minder CO2 in 2030.", "De energiekosten bedroegen € {m}."],
}

TABLE_LABELS = {
    "en": {"reporting_year": "Year", "electricity_kwh": "Electricity", "renewable_electricity_kwh": "Renewable electricity",
           "natural_gas_m3": "Natural gas", "diesel_litres": "Diesel", "petrol_litres": "Petrol", "district_heat_gj": "District heat",
           "employees_headcount": "Employees", "employees_fte": "FTE", "waste_tonnes": "Waste", "water_m3": "Water"},
    "nl": {"reporting_year": "Jaar", "electricity_kwh": "Elektriciteit", "renewable_electricity_kwh": "Groene stroom",
           "natural_gas_m3": "Aardgas", "diesel_litres": "Diesel", "petrol_litres": "Benzine", "district_heat_gj": "Stadswarmte",
           "employees_headcount": "Medewerkers", "employees_fte": "Fte", "waste_tonnes": "Afval", "water_m3": "Water"},
}

GREETINGS = {"en": ["Hi {n},", "Dear {n},", "Hello,"], "nl": ["Hoi {n},", "Beste {n},", "Hallo,"]}
SIGN_OFFS = {"en": ["Best regards,\n{n}", "Thanks,\n{n}", "Kind regards, {n}"], "nl": ["Met vriendelijke groet,\n{n}", "Groet,\n{n}", "Groetjes, {n}"]}
NAMES = ["Sanne", "Peter", "Fatima", "Joris", "Anouk", "Mehmet", "Linda", "Bas", "Yara", "Kees", "Noor", "Daan"]
CITIES = ["Zwolle", "Utrecht", "Tilburg", "Groningen", "Arnhem", "Haarlem", "Breda", "Leiden", "Delft", "Venlo"]
STREETS = ["Industrieweg", "Stationsstraat", "Havenkade", "Kerkstraat", "Molenweg", "Ambachtsweg"]

UNITS = {
    "kwh": {"en": ["kWh", "kWh", "kilowatt-hours"], "nl": ["kWh", "kWh", "kilowattuur"]},
    "mwh": {"en": ["MWh"], "nl": ["MWh"]},
    "m3": {"en": ["m3", "m³", "cubic metres"], "nl": ["m3", "m³", "kubieke meter"]},
    "litres": {"en": ["litres", "liters", "l"], "nl": ["liter", "liter", "l"]},
    "gj": {"en": ["GJ", "GJ", "gigajoules"], "nl": ["GJ", "GJ", "gigajoule"]},
    "tonnes": {"en": ["tonnes", "t", "tons"], "nl": ["ton", "ton", "t"]},
    "kg": {"en": ["kg"], "nl": ["kg"]},
}


# ----------------------------------------------------------------------------- numbers


def fmt(value: float, lang: str, rng: random.Random, decimals: int = 0) -> str:
    """Write a number the way people do: 1,234.5 / 1234.5 / 1 234.5, or 1.234,5 / 1234,5 / 1 234,5 in Dutch."""
    text = f"{value:,.{decimals}f}"
    roll = rng.random()
    if value >= 10_000 and roll < 0.15:
        text = text.replace(",", " ")
    elif value < 100_000 and roll < 0.35:
        text = text.replace(",", "")
    if lang == "nl":
        text = text.translate(str.maketrans({",": ".", ".": ","}))
    return text


def decimals_of(value: float) -> int:
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return len(text.split(".")[1]) if "." in text else 0


def big(value: float, lang: str, rng: random.Random) -> str | None:
    """1.2 million / 1,2 miljoen for round large numbers, sometimes."""
    if value >= 1_000_000 and value % 100_000 == 0 and rng.random() < 0.4:
        millions = value / 1_000_000
        number = f"{millions:g}" if lang == "en" else f"{millions:g}".replace(".", ",")
        return f"{number} {'million' if lang == 'en' else 'miljoen'}"
    return None


def log_uniform(rng: random.Random, low: float, high: float) -> float:
    return math.exp(rng.uniform(math.log(low), math.log(high)))


# ----------------------------------------------------------------------------- one example


@dataclass
class Example:
    text: str
    answer: dict
    lang: str
    style: str
    split: str


class Writer:
    """Writes the quantities of one example in one language."""

    def __init__(self, rng: random.Random, lang: str):
        self.rng, self.lang = rng, lang

    def unit(self, kind: str) -> str:
        return self.rng.choice(UNITS[kind][self.lang])

    def energy(self, kwh: float, prefer_mwh: bool) -> str:
        if prefer_mwh:
            mwh = kwh / 1000
            return f"{fmt(mwh, self.lang, self.rng, decimals_of(mwh))} MWh"
        return f"{big(kwh, self.lang, self.rng) or fmt(kwh, self.lang, self.rng)} {self.unit('kwh')}"

    def plain(self, value: float, kind: str) -> str:
        return f"{fmt(value, self.lang, self.rng, decimals_of(value))} {self.unit(kind)}"


def sample_values(rng: random.Random, split: str = "train") -> tuple[dict, dict]:
    """True values (in schema units) plus how each one will be written.

    The training split shows waste more often, and more often in kilograms or as a hazardous/non-hazardous pair,
    because waste was the weakest field of the first fine-tune. It also shows on-site renewable power more often.
    District heat stays rare: showing it twice as often made the second fine-tune report gas and solar figures as
    heat. The test split keeps its original distribution, so results stay comparable."""
    train = split != "test"
    values: dict = {}
    how: dict = {}
    if rng.random() < 0.75:
        how["electricity_kwh"] = rng.random() < 0.35  # write in MWh?
        step = 100 if how["electricity_kwh"] else 10
        kwh = round(log_uniform(rng, 8_000, 2_500_000) / step) * step
        if not how["electricity_kwh"] and kwh >= 1_000_000 and rng.random() < 0.3:
            kwh = round(kwh, -5)
        values["electricity_kwh"] = kwh
        if rng.random() < (0.5 if train else 0.35):
            how["renewable_electricity_kwh"] = how["electricity_kwh"]
            values["renewable_electricity_kwh"] = round(kwh * rng.uniform(0.05, 0.8) / step) * step
    for key, low, high, p in [("natural_gas_m3", 800, 350_000, 0.5), ("diesel_litres", 400, 180_000, 0.35),
                              ("petrol_litres", 150, 40_000, 0.2), ("district_heat_gj", 100, 25_000, 0.15)]:
        if rng.random() < p:
            values[key] = round(log_uniform(rng, low, high) / 10) * 10
    if rng.random() < 0.55:
        values["employees_headcount"] = int(round(log_uniform(rng, 2, 480)))
        if rng.random() < 0.4:
            values["employees_fte"] = round(values["employees_headcount"] * rng.uniform(0.55, 1.0), 1)
    elif rng.random() < 0.1:
        values["employees_fte"] = round(log_uniform(rng, 2, 300), 1)
    if rng.random() < (0.55 if train else 0.35):
        how["waste_tonnes"] = rng.choices(["tonnes", "kg", "split"], weights=[1, 2, 2])[0] if train else rng.choice(["tonnes", "kg", "split"])
        if how["waste_tonnes"] == "tonnes":
            values["waste_tonnes"] = round(log_uniform(rng, 0.3, 600), 1)
        else:
            values["waste_tonnes"] = round(log_uniform(rng, 300, 600_000) / 10) * 10 / 1000
    if rng.random() < 0.3:
        how["water_m3"] = "litres" if rng.random() < 0.3 else "m3"
        values["water_m3"] = float(round(log_uniform(rng, 30, 60_000)))
    return values, how


def choose(templates: list[str], split: str) -> list[str]:
    return templates[-HELD_OUT:] if split == "test" else templates[:-HELD_OUT]


SPLIT_CELL = {"en": "{a} hazardous, {b} other", "nl": "{a} gevaarlijk, {b} overig"}


def write_fact(key: str, value, how: dict, writer: Writer, split: str, bare: bool = False) -> str:
    """One fact as a sentence, or with bare=True only the quantity (for tables and last year's figure)."""
    rng, lang = writer.rng, writer.lang
    if key == "waste_tonnes" and how.get(key) == "split":
        kg = round(value * 1000)
        hazardous = round(kg * rng.uniform(0.02, 0.3) / 10) * 10
        if rng.random() < 0.5:
            a, b = writer.plain(hazardous, "kg"), writer.plain(kg - hazardous, "kg")
        else:
            a, b = writer.plain(hazardous / 1000, "tonnes"), writer.plain((kg - hazardous) / 1000, "tonnes")
        template = SPLIT_CELL[lang] if bare else rng.choice(choose(SPLIT_WASTE[lang], split))
        return template.format(a=a, b=b)
    if key in ("electricity_kwh", "renewable_electricity_kwh"):
        q = writer.energy(value, how.get(key, False))
    elif key == "natural_gas_m3":
        q = writer.plain(value, "m3")
    elif key in ("diesel_litres", "petrol_litres"):
        q = writer.plain(value, "litres")
    elif key == "district_heat_gj":
        q = writer.plain(value, "gj")
    elif key == "employees_headcount":
        q = str(value)
    elif key == "employees_fte":
        q = fmt(value, lang, rng, 0 if float(value).is_integer() else 1)
    elif key == "waste_tonnes":
        q = writer.plain(round(value * 1000), "kg") if how.get(key) == "kg" else writer.plain(value, "tonnes")
    elif key == "water_m3":
        q = writer.plain(value * 1000, "litres") if how.get(key) == "litres" else writer.plain(value, "m3")
    else:
        raise KeyError(key)
    if bare:
        return q
    sentence = rng.choice(choose(FACTS[key][lang], split)).format(q=q)
    return sentence[0].upper() + sentence[1:]


def make_example(rng: random.Random, split: str = "train") -> Example:
    lang = rng.choice(["en", "nl"])
    style = rng.choices(["paragraph", "email", "notes", "table"], weights=[3, 3, 2, 2])[0]
    writer = Writer(rng, lang)
    values, how = ({}, {}) if rng.random() < 0.04 else sample_values(rng, split)
    year = rng.randint(2022, 2026) if rng.random() < 0.9 else None

    facts: list[tuple[str, str]] = []
    for key, value in values.items():
        if style == "table":
            text = write_fact(key, value, how, writer, split, bare=True)
        else:
            text = write_fact(key, value, how, writer, split)
            if year and key not in ("employees_fte", "employees_headcount") and rng.random() < 0.15:
                # last year's figure as a distractor, written in the same unit style
                previous = value * rng.uniform(0.7, 1.3)
                previous = round(previous, 1) if key == "waste_tonnes" else round(previous / 10) * 10
                if key in ("electricity_kwh", "renewable_electricity_kwh") and how.get(key):
                    previous = round(previous / 100) * 100
                text += rng.choice(PREVIOUS[lang]).format(
                    py=year - 1, q=write_fact(key, previous, {**how, "waste_tonnes": "tonnes"}, writer, split, bare=True)
                )
        facts.append((key, text))
    order = list(range(len(facts)))
    if "renewable_electricity_kwh" not in values:
        rng.shuffle(order)
    facts = [facts[i] for i in order]

    distractors = [
        rng.choice(DISTRACTORS[lang]).format(
            m=fmt(round(rng.uniform(800, 400_000), 2), lang, rng, 2), inv=f"{year or 2025}-{rng.randint(1, 9999):04d}",
            street=rng.choice(STREETS), nr=rng.randint(1, 250), pc=f"{rng.randint(1000, 9999)} {rng.choice('ABCDEFGHJKLMNPRSTVWXZ')}{rng.choice('ABCDEFGHJKLMNPRSTVWXZ')}",
            city=rng.choice(CITIES), phone=f"{rng.randint(10_000_000, 99_999_999)}", p=rng.choice([20, 25, 30, 40, 50, 55]),
        )
        for _ in range(rng.choices([0, 1, 2], weights=[4, 4, 2])[0])
    ]

    name = rng.choice(NAMES)
    intro = rng.choice(choose(YEAR_INTROS[lang], split)).format(y=year) if year else ""
    if style == "table":
        separator = rng.choice([" | ", ": ", " - "])
        rows = ([f"{TABLE_LABELS[lang]['reporting_year']}{separator}{year}"] if year else [])
        rows += [f"{TABLE_LABELS[lang][key]}{separator}{text}" for key, text in facts]
        body = "\n".join(rows + distractors)
    elif style == "notes":
        body = "\n".join(([intro] if intro else []) + [f"- {text}" for _, text in facts] + distractors)
    elif style == "email":
        sentences = ([intro] if intro else []) + [text for _, text in facts] + distractors
        body = "\n\n".join([rng.choice(GREETINGS[lang]).format(n="Tjebbe"), " ".join(sentences), rng.choice(SIGN_OFFS[lang]).format(n=name)])
    else:
        body = " ".join(([intro] if intro else []) + [text for _, text in facts] + distractors)

    answer = normalize({**values, "reporting_year": year})
    return Example(clean_text(body), answer, lang, style, split)


def generate(n: int, seed: int, split: str) -> list[Example]:
    rng = random.Random(seed)
    return [make_example(rng, split) for _ in range(n)]
