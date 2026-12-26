# Errors of run 'finetuned'

| Field | Missed | Invented | Wrong value | Unit (x1000) |
|---|---|---|---|---|
| district_heat_gj | 0 | 27 | 0 | 0 |
| renewable_electricity_kwh | 17 | 0 | 1 | 1 |
| employees_fte | 17 | 0 | 1 | 0 |
| waste_tonnes | 0 | 0 | 16 | 0 |
| petrol_litres | 10 | 0 | 1 | 0 |
| reporting_year | 0 | 4 | 0 | 0 |
| natural_gas_m3 | 1 | 0 | 1 | 1 |
| electricity_kwh | 0 | 0 | 2 | 0 |
| water_m3 | 1 | 0 | 0 | 0 |

## Examples

**waste_tonnes, wrong value**
- 'Over 2025: 6.400 GJ warmte via het warmtenet, 2.150 kg bedrijfsafval en 95 m³ water. Factuurnummer 2025-0187.' -> 9.5 (expected 2.15)
- '2025 environmental log: hazardous waste 340 kg, non-hazardous waste 7,660 kg; water 820,000 litres.' -> 7.96 (expected 8)

**employees_fte, missed**
- 'At year-end 2025 the company employed 134 people, equal to 118.6 full-time equivalents.' -> None (expected 118.6)
- 'Dear Tjebbe,\n\nOverview of 2023. Heating gas came to 3,420 m3. In full-time equivalents: 2. 2 people work for us. Energy costs were EUR 220,163.47.\n\nKind regards' -> None (expected 2)

**renewable_electricity_kwh, missed**
- "Hoi! Kort: 2025 → stroom 1.024 MWh, waarvan zon 310 MWh. Gas 77.400 m³. Benzine 2.050 l, diesel 14.320 l. 76 collega's, 69,8 fte. Afval 51.300 kg, water 6.870 m" -> None (expected 310000)
- 'Our rooftop solar produced 48,000 kWh in 2025, all of which we used ourselves; total electricity use was 130,500 kWh.' -> None (expected 48000)

**district_heat_gj, invented**
- "Hoi! Kort: 2025 → stroom 1.024 MWh, waarvan zon 310 MWh. Gas 77.400 m³. Benzine 2.050 l, diesel 14.320 l. 76 collega's, 69,8 fte. Afval 51.300 kg, water 6.870 m" -> 310 (expected None)
- 'Hoi Tjebbe,\n\nOverzicht 2024. In totaal ging er 42.220 kWh aan elektriciteit doorheen. Ons zonnedak leverde daarvan 20120 kWh. De ketels verbruikten 88.800 m³ ga' -> 20120 (expected None)

**electricity_kwh, wrong value**
- 'Our rooftop solar produced 48,000 kWh in 2025, all of which we used ourselves; total electricity use was 130,500 kWh.' -> 48000 (expected 130500)
- "Overzicht 2026.\n- Ons team bestaat uit 2 collega's.\n- De ketels verbruikten 92.480 m3 gas.\n- In totaal ging er 378,7 MWh aan elektriciteit doorheen.\n- Omgereken" -> 92480 (expected 378700)

**petrol_litres, missed**
- "Beste Tjebbe,\n\nOns team bestaat uit 6 collega's. Voor verwarming ging er 94.480 m³ gas doorheen. In totaal ging er 133,9 MWh aan elektriciteit doorheen. Euro 95" -> None (expected 1330)
- 'Dit betreft kalenderjaar 2022. Het verbruik van kraanwater kwam uit op 410 kubieke meter. De ketels verbruikten 93.290 kubieke meter gas. Euro 95: 730 liter. In' -> None (expected 730)

**reporting_year, invented**
- 'Afval: 44,2 ton\nMedewerkers: 17\nElektriciteit: 11.160 kWh\nFte: 10,1\nOns doel is 25% minder CO2 in 2030.\nAdres: Industrieweg 158, 8641 EN Groningen.' -> 2030 (expected None)
- 'Euro 95: 18760 l.' -> 18760 (expected None)

**employees_fte, wrong value**
- "Overzicht 2022. Ons team bestaat uit 7 collega's. In totaal 6,1 fte. Daarvan was 0,21 ton gevaarlijk afval en 0,65 t overig afval. Voor verwarming ging er 2.720" -> 0.21 (expected 6.1)

**water_m3, missed**
- "Overzicht 2025.\n- Ons team bestaat uit 75 collega's.\n- Het verbruik van kraanwater kwam uit op 32.528.000 l.\n- Het warmtenet leverde 320 GJ.\n- Verbruik elektra:" -> None (expected 32528)

**petrol_litres, wrong value**
- 'This covers calendar year 2022.\n- Our boilers used 36,240 m³ of gas.\n- Company cars ran on 3,220 litres of petrol. (2021: 3,140 liters)\n- 24.9 FTE in total.\n- 3' -> 3200 (expected 3220)

**natural_gas_m3, wrong value**
- 'Dit betreft kalenderjaar 2025.\n- Verbruik elektra: 43 MWh.\n- Ons zonnedak leverde daarvan 22,2 MWh.\n- Voor verwarming ging er 61.140 m3 gas doorheen.\n- Daarvan ' -> 60000 (expected 61140)

**natural_gas_m3, unit (x1000)**
- 'Hallo,\n\nVerbruik elektra: 32 980 kilowattuur. Ons zonnedak leverde daarvan 1.750 kilowattuur. Voor verwarming ging er 340.360 kubieke meter gas doorheen. Er wer' -> 1750 (expected 340360)

**renewable_electricity_kwh, unit (x1000)**
- 'This covers calendar year 2022.\n- We consumed 54,160 kWh of grid and solar electricity combined. In 2021 it was 44,750 kWh.\n- 36,520 kWh of the electricity was ' -> 350 (expected 36520)

**renewable_electricity_kwh, wrong value**
- 'Beste Tjebbe,\n\nOverzicht 2022. Verbruik elektra: 26,9 MWh. In 2021 was dat 25,4 MWh. 21,4 MWh van de stroom was gecertificeerd groen. De ketels verbruikten 147.' -> 147950 (expected 21400)

**natural_gas_m3, missed**
- 'Overview of 2024. We consumed 8.5 MWh of grid and solar electricity combined. Gasoline: 310 liters. Heating gas came to 35 020 m3. The fuel card shows 2890 lite' -> None (expected 35020)

