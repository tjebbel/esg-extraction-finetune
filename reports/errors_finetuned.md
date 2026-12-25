# Errors of run 'finetuned'

| Field | Missed | Invented | Wrong value | Unit (x1000) |
|---|---|---|---|---|
| waste_tonnes | 0 | 0 | 30 | 0 |
| district_heat_gj | 0 | 18 | 1 | 0 |
| petrol_litres | 10 | 1 | 2 | 0 |
| natural_gas_m3 | 0 | 1 | 11 | 1 |
| employees_fte | 3 | 0 | 1 | 0 |
| renewable_electricity_kwh | 4 | 0 | 0 | 0 |
| water_m3 | 0 | 0 | 0 | 3 |
| electricity_kwh | 0 | 1 | 0 | 1 |
| reporting_year | 0 | 1 | 0 | 0 |
| invalid JSON | 1 | | | |
| employees_headcount | 0 | 0 | 1 | 0 |
| diesel_litres | 0 | 0 | 1 | 0 |

## Examples

**water_m3, unit (x1000)**
- '- Jaar: 2025\n- Stroom: 88.300 kWh\n- Gas: 9.870 m3\n- Water: 1.120 m3\n- Afval: 6,4 ton\n- Medewerkers: 21' -> 1.12 (expected 1120)
- "Hoi! Kort: 2025 → stroom 1.024 MWh, waarvan zon 310 MWh. Gas 77.400 m³. Benzine 2.050 l, diesel 14.320 l. 76 collega's, 69,8 fte. Afval 51.300 kg, water 6.870 m" -> 6.87 (expected 6870)

**employees_fte, missed**
- 'At year-end 2025 the company employed 134 people, equal to 118.6 full-time equivalents.' -> None (expected 118.6)
- 'This covers calendar year 2025. The fuel card shows 22300 l of diesel. Electricity purchased and self-generated: 156.9 MWh. In full-time equivalents: 130.7. Hea' -> None (expected 130.7)

**reporting_year, invented**
- 'Bedankt voor de uitnodiging voor het gesprek op 14 januari 2026 om 10:00 uur.' -> 2026 (expected None)

**waste_tonnes, wrong value**
- '2025 environmental log: hazardous waste 340 kg, non-hazardous waste 7,660 kg; water 820,000 litres.' -> 7.66 (expected 8)
- 'Overzicht 2022. Voor verwarming ging er 820 m3 gas doorheen. Daarvan was 3,12 ton gevaarlijk afval en 34,74 ton overig afval.' -> 34.74 (expected 37.86)

**petrol_litres, missed**
- "Beste Tjebbe,\n\nOns team bestaat uit 6 collega's. Voor verwarming ging er 94.480 m³ gas doorheen. In totaal ging er 133,9 MWh aan elektriciteit doorheen. Euro 95" -> None (expected 1330)
- 'Dit betreft kalenderjaar 2022. Het verbruik van kraanwater kwam uit op 410 kubieke meter. De ketels verbruikten 93.290 kubieke meter gas. Euro 95: 730 liter. In' -> None (expected 730)

**district_heat_gj, invented**
- "Beste Tjebbe,\n\nOns team bestaat uit 6 collega's. Voor verwarming ging er 94.480 m³ gas doorheen. In totaal ging er 133,9 MWh aan elektriciteit doorheen. Euro 95" -> 94480 (expected None)
- 'Overzicht 2023.\n- Voor verwarming ging er 19350 m3 gas doorheen.\nBedragen zijn inclusief 21% btw.' -> 19350 (expected None)

**employees_fte, wrong value**
- "Dit betreft kalenderjaar 2025. Onttrokken water: 57.301 kubieke meter. Vergeleken met 56.100 m³ in 2024. In totaal 2,2 fte. Ons team bestaat uit 4 collega's. In" -> 15.77 (expected 2.2)

**natural_gas_m3, wrong value**
- 'Overzicht 2024.\n- Het warmtenet leverde 310 GJ.\n- De ketels verbruikten 850 kubieke meter gas.\n- In totaal ging er 744.840 kWh aan elektriciteit doorheen.\nOns d' -> 310 (expected 850)
- 'Beste Tjebbe,\n\nOverzicht 2022. Verbruik elektra: 307,5 MWh. Ons zonnedak leverde daarvan 149 MWh. (2021: 126,7 MWh) Voor verwarming ging er 18580 m3 gas doorhee' -> 15000 (expected 18580)

**district_heat_gj, wrong value**
- 'Beste Tjebbe,\n\nOverzicht 2022. Verbruik elektra: 307,5 MWh. Ons zonnedak leverde daarvan 149 MWh. (2021: 126,7 MWh) Voor verwarming ging er 18580 m3 gas doorhee' -> 18580 (expected 150)

**renewable_electricity_kwh, missed**
- "- Verbruik elektra: 82,3 MWh.\n- Ons zonnedak leverde daarvan 41,6 MWh.\n- De bedrijfsauto's reden op 28.900 liter benzine.\n- Ons team bestaat uit 35 collega's.\n-" -> None (expected 41600)
- 'Overzicht 2024.\n- Verbruik elektra: 27 840 kilowattuur.\n- Ons zonnedak leverde daarvan 21.120 kilowattuur.\n- De ketels verbruikten 5180 kubieke meter gas.\n- Er ' -> None (expected 21120)

**natural_gas_m3, unit (x1000)**
- 'Dit betreft kalenderjaar 2022. Het verbruik van kraanwater kwam uit op 410 kubieke meter. De ketels verbruikten 93.290 kubieke meter gas. Euro 95: 730 liter. In' -> 95 (expected 93290)

**electricity_kwh, invented**
- '- Er werken 421 mensen bij ons.\n- Omgerekend naar voltijd: 307,3 fte.\nBedragen zijn inclusief 21% btw.\nBedragen zijn inclusief 21% btw.' -> 307300 (expected None)

**employees_headcount, wrong value**
- 'Overview of 2026. 8 people work for us. In full-time equivalents: 7.3. Water withdrawn: 14829 m3. Heating gas came to 24,180 cubic metres. Prices include 21% VA' -> 7.3 (expected 8)

**natural_gas_m3, invented**
- 'Tap water consumption came to 561 m³. Gasoline: 2970 l. 130.4 FTE in total. Electricity purchased and self-generated: 536,830 kWh.' -> 2970 (expected None)

**electricity_kwh, unit (x1000)**
- "Hoi Tjebbe,\n\nOverzicht 2025. Diesel voor machines en voertuigen: 26.820 l. Ons team bestaat uit 23 collega's. Omgerekend naar voltijd: 12,9 fte. In totaal ging " -> 12900 (expected 1182210)

**diesel_litres, wrong value**
- 'Hi Tjebbe,\n\nOverview of 2025. Water withdrawn: 19,535 m3. Our boilers used 2280 cubic metres of gas. The fuel card shows 129 890 l of diesel.\n\nThanks,\nLinda' -> 2280 (expected 129890)

**petrol_litres, invented**
- 'Hi Tjebbe,\n\nOverview of 2025. Water withdrawn: 19,535 m3. Our boilers used 2280 cubic metres of gas. The fuel card shows 129 890 l of diesel.\n\nThanks,\nLinda' -> 129890 (expected None)

**petrol_litres, wrong value**
- 'This covers calendar year 2022.\n- Our boilers used 36,240 m³ of gas.\n- Company cars ran on 3,220 litres of petrol. (2021: 3,140 liters)\n- 24.9 FTE in total.\n- 3' -> 32220 (expected 3220)
- 'Overview of 2023.\n- Company cars ran on 2,760 liters of petrol.\n- We consumed 62,070 kWh of grid and solar electricity combined.\nEnergy costs were EUR 217,073.0' -> 27660 (expected 2760)

