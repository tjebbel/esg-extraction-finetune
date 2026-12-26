# Errors of run 'run3'

| Field | Missed | Invented | Wrong value | Unit (x1000) |
|---|---|---|---|---|
| waste_tonnes | 0 | 0 | 18 | 0 |
| employees_fte | 17 | 0 | 0 | 0 |
| petrol_litres | 9 | 0 | 0 | 0 |
| natural_gas_m3 | 0 | 4 | 4 | 0 |
| employees_headcount | 0 | 0 | 2 | 0 |
| district_heat_gj | 0 | 1 | 1 | 0 |
| diesel_litres | 0 | 0 | 1 | 0 |

## Examples

**employees_headcount, wrong value**
- 'Hi Tjebbe,\n\nAs requested the figures for 2025: our electricity bill shows 182,400 kWh, gas was 23,150 m3. The two delivery vans used 8,920 litres of diesel. We ' -> 14.2 (expected 17)
- 'Overview of 2026. 8 people work for us. In full-time equivalents: 7.3. Water withdrawn: 14829 m3. Heating gas came to 24,180 cubic metres. Prices include 21% VA' -> 7.3 (expected 8)

**waste_tonnes, wrong value**
- 'Over 2025: 6.400 GJ warmte via het warmtenet, 2.150 kg bedrijfsafval en 95 m³ water. Factuurnummer 2025-0187.' -> 94.4 (expected 2.15)
- '2025 environmental log: hazardous waste 340 kg, non-hazardous waste 7,660 kg; water 820,000 litres.' -> 7.9 (expected 8)

**diesel_litres, wrong value**
- 'Elektriciteit 2025: 534.200 kWh (2024: 561.900 kWh). Gas 2025: 41.300 m³ (2024: 44.050 m³). 12 vrachtwagens reden samen 96.500 liter diesel.' -> 12500 (expected 96500)

**employees_fte, missed**
- 'At year-end 2025 the company employed 134 people, equal to 118.6 full-time equivalents.' -> None (expected 118.6)
- 'Dear Tjebbe,\n\nOverview of 2023. Heating gas came to 3,420 m3. In full-time equivalents: 2. 2 people work for us. Energy costs were EUR 220,163.47.\n\nKind regards' -> None (expected 2)

**petrol_litres, missed**
- "Beste Tjebbe,\n\nOns team bestaat uit 6 collega's. Voor verwarming ging er 94.480 m³ gas doorheen. In totaal ging er 133,9 MWh aan elektriciteit doorheen. Euro 95" -> None (expected 1330)
- 'Dit betreft kalenderjaar 2022. Het verbruik van kraanwater kwam uit op 410 kubieke meter. De ketels verbruikten 93.290 kubieke meter gas. Euro 95: 730 liter. In' -> None (expected 730)

**district_heat_gj, wrong value**
- 'Beste Tjebbe,\n\nOverzicht 2022. Verbruik elektra: 307,5 MWh. Ons zonnedak leverde daarvan 149 MWh. (2021: 126,7 MWh) Voor verwarming ging er 18580 m3 gas doorhee' -> 18580 (expected 150)

**natural_gas_m3, wrong value**
- 'Hello,\n\nOverview of 2026. Our team counts 167 employees. Gasoline: 18 020 l. Heating gas came to 19,320 cubic metres. Electricity purchased and self-generated: ' -> 18020 (expected 19320)
- 'Dit betreft kalenderjaar 2023. De tankpas laat 600 liter diesel zien. In totaal ging er 2.257,9 MWh aan elektriciteit doorheen. In de containers ging dit jaar 6' -> 60590 (expected 74380)

**natural_gas_m3, invented**
- 'This covers calendar year 2026. Electricity purchased and self-generated: 71.5 MWh. Gasoline: 270 litres.' -> 270 (expected None)
- 'Tap water consumption came to 561 m³. Gasoline: 2970 l. 130.4 FTE in total. Electricity purchased and self-generated: 536,830 kWh.' -> 2970 (expected None)

**district_heat_gj, invented**
- 'Hallo,\n\nVerbruik elektra: 32 980 kilowattuur. Ons zonnedak leverde daarvan 1.750 kilowattuur. Voor verwarming ging er 340.360 kubieke meter gas doorheen. Er wer' -> 340360 (expected None)

