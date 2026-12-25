# Errors of run 'step1000'

| Field | Missed | Invented | Wrong value | Unit (x1000) |
|---|---|---|---|---|
| employees_fte | 17 | 0 | 1 | 0 |
| waste_tonnes | 0 | 0 | 17 | 0 |
| petrol_litres | 16 | 0 | 0 | 0 |
| natural_gas_m3 | 1 | 1 | 12 | 1 |
| renewable_electricity_kwh | 6 | 0 | 0 | 0 |
| diesel_litres | 0 | 0 | 3 | 0 |
| employees_headcount | 0 | 0 | 2 | 0 |
| water_m3 | 0 | 0 | 1 | 0 |
| invalid JSON | 1 | | | |

## Examples

**waste_tonnes, wrong value**
- 'Over 2025: 6.400 GJ warmte via het warmtenet, 2.150 kg bedrijfsafval en 95 m³ water. Factuurnummer 2025-0187.' -> 104.5 (expected 2.15)
- '2025 environmental log: hazardous waste 340 kg, non-hazardous waste 7,660 kg; water 820,000 litres.' -> 11.06 (expected 8)

**water_m3, wrong value**
- 'Over 2025: 6.400 GJ warmte via het warmtenet, 2.150 kg bedrijfsafval en 95 m³ water. Factuurnummer 2025-0187.' -> 2150 (expected 95)

**natural_gas_m3, missed**
- 'Energy 2025: electricity 2,140.8 MWh, of which 856.3 MWh renewable under our PPA. Gas 0 m3 since we went all-electric in 2023.' -> None (expected 0)

**employees_fte, missed**
- 'At year-end 2025 the company employed 134 people, equal to 118.6 full-time equivalents.' -> None (expected 118.6)
- "Dit betreft kalenderjaar 2025. Onttrokken water: 57.301 kubieke meter. Vergeleken met 56.100 m³ in 2024. In totaal 2,2 fte. Ons team bestaat uit 4 collega's. In" -> None (expected 2.2)

**renewable_electricity_kwh, missed**
- 'Hoi Tjebbe,\n\nOverzicht 2024. In totaal ging er 42.220 kWh aan elektriciteit doorheen. Ons zonnedak leverde daarvan 20120 kWh. De ketels verbruikten 88.800 m³ ga' -> None (expected 20120)
- 'Beste Tjebbe,\n\nOverzicht 2022. Verbruik elektra: 307,5 MWh. Ons zonnedak leverde daarvan 149 MWh. (2021: 126,7 MWh) Voor verwarming ging er 18580 m3 gas doorhee' -> None (expected 149000)

**petrol_litres, missed**
- "Beste Tjebbe,\n\nOns team bestaat uit 6 collega's. Voor verwarming ging er 94.480 m³ gas doorheen. In totaal ging er 133,9 MWh aan elektriciteit doorheen. Euro 95" -> None (expected 1330)
- 'Dit betreft kalenderjaar 2022. Het verbruik van kraanwater kwam uit op 410 kubieke meter. De ketels verbruikten 93.290 kubieke meter gas. Euro 95: 730 liter. In' -> None (expected 730)

**natural_gas_m3, wrong value**
- 'Dit betreft kalenderjaar 2022. Het verbruik van kraanwater kwam uit op 410 kubieke meter. De ketels verbruikten 93.290 kubieke meter gas. Euro 95: 730 liter. In' -> 95700 (expected 93290)
- 'Dit betreft kalenderjaar 2025. Verbruik elektra: 14.690 kWh. (2024: 15110 kilowattuur) Ons zonnedak leverde daarvan 5.440 kWh. De ketels verbruikten 5410 m3 gas' -> 210 (expected 5410)

**diesel_litres, wrong value**
- 'Overview of 2026. 137 people work for us. Our boilers used 316,510 m3 of gas. The fuel card shows 1590 liters of diesel. Waste disposed of and recycled: 7,410 k' -> 159610 (expected 1590)
- 'Hi Tjebbe,\n\nOverview of 2025. Water withdrawn: 19,535 m3. Our boilers used 2280 cubic metres of gas. The fuel card shows 129 890 l of diesel.\n\nThanks,\nLinda' -> 2280 (expected 129890)

**employees_headcount, wrong value**
- 'Overview of 2026. 8 people work for us. In full-time equivalents: 7.3. Water withdrawn: 14829 m3. Heating gas came to 24,180 cubic metres. Prices include 21% VA' -> 7.3 (expected 8)
- 'This covers calendar year 2023. We consumed 90,610 kilowatt-hours of grid and solar electricity combined. 34,000 kWh of the electricity was certified green powe' -> 34000 (expected 364)

**natural_gas_m3, invented**
- 'Tap water consumption came to 561 m³. Gasoline: 2970 l. 130.4 FTE in total. Electricity purchased and self-generated: 536,830 kWh.' -> 2970 (expected None)

**employees_fte, wrong value**
- 'Hello,\n\nOverview of 2022. Our team counts 365 employees. Water withdrawn: 831 m³. The skips held 115.7 t of waste this year. We consumed 43,130 kWh of grid and ' -> 115.7 (expected 357.2)

**natural_gas_m3, unit (x1000)**
- 'Hallo,\n\nVerbruik elektra: 32 980 kilowattuur. Ons zonnedak leverde daarvan 1.750 kilowattuur. Voor verwarming ging er 340.360 kubieke meter gas doorheen. Er wer' -> 1750 (expected 340360)

