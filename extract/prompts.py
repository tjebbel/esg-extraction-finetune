"""The prompt, shared by training, evaluation and inference so the comparison is fair."""
from __future__ import annotations

from .schema import KEYS

SYSTEM = (
    "Extract sustainability datapoints for an EU Voluntary Standard (VSME) report from the text. "
    "Reply with one JSON object and nothing else, with exactly these keys: " + ", ".join(KEYS) + ". "
    "Use the figures for the reporting year, not previous years or targets. "
    "Convert to the units in the key names: MWh to kWh, kg to tonnes, litres of water to m3. "
    "waste_tonnes is total waste, hazardous plus non-hazardous. "
    "Use null when a value is not stated. Ignore money amounts, invoice numbers, VAT, addresses and phone numbers."
)


def chat(text: str, answer: str | None = None) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    if answer is not None:
        messages.append({"role": "assistant", "content": answer})
    return messages
