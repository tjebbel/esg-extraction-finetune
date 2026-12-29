# Errors of run 'rules'

| Field | Missed | Invented | Wrong value | Unit (x1000) |
|---|---|---|---|---|
| employees_fte | 34 | 0 | 0 | 0 |
| renewable_electricity_kwh | 25 | 0 | 0 | 0 |
| employees_headcount | 23 | 0 | 0 | 0 |
| electricity_kwh | 12 | 0 | 2 | 0 |
| district_heat_gj | 11 | 0 | 1 | 0 |
| waste_tonnes | 6 | 0 | 6 | 0 |
| natural_gas_m3 | 10 | 0 | 0 | 0 |
| diesel_litres | 5 | 0 | 3 | 0 |
| petrol_litres | 8 | 0 | 0 | 0 |
| reporting_year | 0 | 5 | 1 | 0 |
| water_m3 | 3 | 0 | 0 | 0 |

## Examples

**electricity_kwh, missed**
- 'In 2024 we used 1.2 million kWh of electricity, down from 1.35 million kWh in 2023. Natural gas consumption fell to 96,000 m3 (2023: 104,500 m3).' -> None (expected 1200000)
- 'Jaaroverzicht 2025 - elektriciteit 412,5 MWh, stadswarmte 1.840 GJ, water 3.250 m³. Doelstelling: 30% minder energie in 2030.' -> None (expected 412500)

**natural_gas_m3, missed**
- 'In 2024 we used 1.2 million kWh of electricity, down from 1.35 million kWh in 2023. Natural gas consumption fell to 96,000 m3 (2023: 104,500 m3).' -> None (expected 96000)
- 'Elektriciteit 2025: 534.200 kWh (2024: 561.900 kWh). Gas 2025: 41.300 m³ (2024: 44.050 m³). 12 vrachtwagens reden samen 96.500 liter diesel.' -> None (expected 41300)

**district_heat_gj, wrong value**
- 'Jaaroverzicht 2025 - elektriciteit 412,5 MWh, stadswarmte 1.840 GJ, water 3.250 m³. Doelstelling: 30% minder energie in 2030.' -> 1485 (expected 1840)

**employees_headcount, missed**
- 'Site: Zwolle warehouse\nYear: 2025\nElectricity | 96 MWh\nDiesel (forklifts) | 2,400 l\nWater | 410 m3\nHeadcount | 9' -> None (expected 9)
- 'Beste Tjebbe,\n\nOverzicht 2022. Verbruik elektra: 307,5 MWh. Ons zonnedak leverde daarvan 149 MWh. (2021: 126,7 MWh) Voor verwarming ging er 18580 m3 gas doorhee' -> None (expected 325)

**diesel_litres, wrong value**
- "Notities boekhouding 2025: benzine 3.120 liter (lease-auto's), diesel 11.800 liter, totaal brandstofkosten € 24.996,00 incl. 21% btw. Personeel: 45 mensen." -> 3120 (expected 11800)
- 'Fleet summary 2025: petrol 4,750 litres, diesel 31,200 litres. Fuel card spend EUR 58,410. Staff: 58 (51.0 FTE).' -> 4750 (expected 31200)

**petrol_litres, missed**
- "Notities boekhouding 2025: benzine 3.120 liter (lease-auto's), diesel 11.800 liter, totaal brandstofkosten € 24.996,00 incl. 21% btw. Personeel: 45 mensen." -> None (expected 3120)
- 'Fleet summary 2025: petrol 4,750 litres, diesel 31,200 litres. Fuel card spend EUR 58,410. Staff: 58 (51.0 FTE).' -> None (expected 4750)

**renewable_electricity_kwh, missed**
- 'Ons verbruik in 2024 was 1,8 miljoen kWh stroom, waarvan 0,6 miljoen kWh groen. Aardgas: 210.000 m³.' -> None (expected 600000)
- 'Energy 2025: electricity 2,140.8 MWh, of which 856.3 MWh renewable under our PPA. Gas 0 m3 since we went all-electric in 2023.' -> None (expected 856300)

**diesel_litres, missed**
- 'Elektriciteit 2025: 534.200 kWh (2024: 561.900 kWh). Gas 2025: 41.300 m³ (2024: 44.050 m³). 12 vrachtwagens reden samen 96.500 liter diesel.' -> None (expected 96500)
- 'Hoi Tjebbe,\n\nOverzicht 2026. In totaal ging er 168.800 kWh aan elektriciteit doorheen. Diesel voor machines en voertuigen: 450 l. (2025: 530 l) Het factuurbedra' -> None (expected 450)

**reporting_year, wrong value**
- 'Energy 2025: electricity 2,140.8 MWh, of which 856.3 MWh renewable under our PPA. Gas 0 m3 since we went all-electric in 2023.' -> 2023 (expected 2025)

**district_heat_gj, missed**
- 'Het warmteverbruik over 2024 bedroeg 2.910 GJ. In 2026 willen we onder de 2.500 GJ uitkomen.' -> None (expected 2910)
- 'Beste Tjebbe,\n\nOverzicht 2022. Verbruik elektra: 307,5 MWh. Ons zonnedak leverde daarvan 149 MWh. (2021: 126,7 MWh) Voor verwarming ging er 18580 m3 gas doorhee' -> None (expected 150)

**electricity_kwh, wrong value**
- 'Our rooftop solar produced 48,000 kWh in 2025, all of which we used ourselves; total electricity use was 130,500 kWh.' -> 48000 (expected 130500)
- 'Dit betreft kalenderjaar 2022.\n- In totaal ging er 210,2 MWh aan elektriciteit doorheen. (2021: 177,2 MWh)\n- 94,3 MWh van de stroom was gecertificeerd groen. Ve' -> 94300 (expected 210200)

**reporting_year, invented**
- 'Bedankt voor de uitnodiging voor het gesprek op 14 januari 2026 om 10:00 uur.' -> 2026 (expected None)
- "Beste Tjebbe,\n\nOns team bestaat uit 6 collega's. Voor verwarming ging er 94.480 m³ gas doorheen. In totaal ging er 133,9 MWh aan elektriciteit doorheen. Euro 95" -> 2025 (expected None)

**employees_fte, missed**
- 'Dear Tjebbe,\n\nOverview of 2023. Heating gas came to 3,420 m3. In full-time equivalents: 2. 2 people work for us. Energy costs were EUR 220,163.47.\n\nKind regards' -> None (expected 2)
- 'Overview of 2022.\n- We consumed 2,389,640 kWh of grid and solar electricity combined.\n- Our solar roof supplied 1,353,230 kilowatt-hours of it.\n- Our boilers us' -> None (expected 160.2)

**waste_tonnes, missed**
- 'Overview of 2026. 137 people work for us. Our boilers used 316,510 m3 of gas. The fuel card shows 1590 liters of diesel. Waste disposed of and recycled: 7,410 k' -> None (expected 7.41)
- 'Hello,\n\nOverview of 2023. We consumed 244.3 MWh of grid and solar electricity combined. Of the waste, 6.6 t was hazardous and 50.68 tonnes non-hazardous. (2022:' -> None (expected 57.28)

**waste_tonnes, wrong value**
- 'Overview of 2024.\n- Electricity purchased and self-generated: 361,080 kWh.\n- Our solar roof supplied 149,440 kWh of it.\n- Heating gas came to 148,300 m3.\n- Our ' -> 53.39 (expected 76.27)
- 'Overview of 2023. Electricity purchased and self-generated: 97,430 kWh. Our solar roof supplied 11 140 kilowatt-hours of it. Our boilers used 30,380 m³ of gas. ' -> 4.44 (expected 5.84)

**water_m3, missed**
- 'Overview of 2022.\n- Our boilers used 4790 m3 of gas.\n- Water withdrawn: 635 m3. (2021: 670 cubic metres)\n- The skips held 550 kg of waste this year.\n- We consum' -> None (expected 635)
- "Overzicht 2023.\n- Omgerekend naar voltijd: 32,4 fte.\n- De ketels verbruikten 133 720 m3 gas.\n- Verbruik elektra: 249 MWh.\n- Ons team bestaat uit 43 collega's.\n-" -> None (expected 2254)

