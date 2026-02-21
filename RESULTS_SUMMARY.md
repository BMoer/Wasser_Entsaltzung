# MVR-MD Simulation: Ergebniszusammenfassung

## Kernfrage

**Kann Vakuum-Membrandestillation mit mechanischer Brüdenverdichtung (MVR-MD) Wasser günstiger herstellen als etablierte Entsalzungsverfahren?**

**Antwort: Nein** — unter Standardbedingungen ist MVR-MD ~25% teurer als Umkehrosmose (RO). Unter bestimmten Bedingungen (günstiger Strom, Abwärmenutzung) kann das Verfahren jedoch konkurrenzfähig werden.

---

## Prozessübersicht

```
Salzwasser (35 g/L, 25°C)
        │
        ▼
┌───────────────────────┐
│   WÄRMETAUSCHER (90%) │  ← Wärmerückgewinnung aus Permeat + Konzentrat
└───────────────────────┘
        │ ~75°C
        ▼
┌───────────────────────┐
│   VERDAMPFER          │  80°C @ 474 mbar
│   50% Recovery        │
└───────────────────────┘
        │ Dampf
        ▼
┌───────────────────────┐
│   KOMPRESSOR          │  Δp = 10 mbar, η = 75%
└───────────────────────┘
        │ Dampf überhitzt
        ▼
┌───────────────────────┐
│   KONDENSATOR         │  80.5°C @ 484 mbar
└───────────────────────┘
        │
        ▼
    Permeat (Reinstwasser) + Konzentrat (70 g/L)
```

---

## Simulationsergebnisse (Basiskonfiguration)

### Betriebsbedingungen

| Parameter | Wert | Einheit |
|-----------|------|---------|
| Feed-Durchfluss | 1.0 | kg/s |
| Feed-Salzgehalt | 35 | g/L |
| Verdampfungstemperatur | 80.0 | °C |
| Verdampfungsdruck | 474 | mbar |
| Kondensationstemperatur | 80.5 | °C |
| Kondensationsdruck | 484 | mbar |
| ΔT über Membran | 0.5 | °C |
| Recovery-Rate | 50 | % |

### Massenströme

| Strom | Massenstrom | Salzgehalt |
|-------|-------------|------------|
| Feed | 1.000 kg/s | 35 g/L |
| Permeat | 0.500 kg/s | 0 g/L |
| Konzentrat | 0.500 kg/s | 70 g/L |

**Permeat-Produktion:** 1.83 m³/h = 44 m³/Tag (pro kg/s Feed)

### Energiebilanz

| Komponente | Leistung |
|------------|----------|
| Kompressor | 2.25 kW |
| Wärmetauscher-Rückgewinnung | 204.5 kW |
| Externe Heizung benötigt | 21.7 kW |
| Verdampfungswärme | 1154 kW |
| Kondensationswärme | 1155 kW |

### Spezifischer Energieverbrauch (SEC)

| Typ | Wert | Einheit |
|-----|------|---------|
| **Elektrisch** | **1.23** | kWh/m³ |
| **Thermisch** | **11.82** | kWh_th/m³ |
| Primärenergie-Äquivalent | 14.89 | kWh_PE/m³ |

---

## Technologievergleich

### Energieverbrauch

| Technologie | SEC elektrisch | SEC thermisch | Gesamt (PE) |
|-------------|----------------|---------------|-------------|
| **MVR-MD** | **1.23 kWh/m³** | **11.82 kWh/m³** | 14.9 kWh/m³ |
| RO (Meerwasser) | 3.50 kWh/m³ | 0 kWh/m³ | 8.75 kWh/m³ |
| MED | 1.50 kWh/m³ | 40 kWh/m³ | 43.75 kWh/m³ |
| MSF | 3.50 kWh/m³ | 80 kWh/m³ | 88.75 kWh/m³ |
| MVR konventionell | 10.0 kWh/m³ | 0 kWh/m³ | 25.0 kWh/m³ |

### Wirtschaftlichkeit (LCOW)

Annahmen: Strompreis $0.10/kWh, Wärmepreis $0.03/kWh_th, 1000 m³/Tag Anlage

| Technologie | CAPEX | OPEX | LCOW |
|-------------|-------|------|------|
| **RO** | $1000/m³d | $0.50/m³ | **$1.14/m³** |
| **MVR-MD** | $1100/m³d | $0.60/m³ | **$1.42/m³** |
| MVR konventionell | $1200/m³d | $0.70/m³ | $2.07/m³ |
| MED | $1500/m³d | $0.80/m³ | $2.58/m³ |
| MSF | $1800/m³d | $1.00/m³ | $4.24/m³ |

### LCOW-Aufschlüsselung MVR-MD

| Kostenkomponente | Anteil |
|------------------|--------|
| Kapital | $0.34/m³ (24%) |
| Betrieb | $0.60/m³ (42%) |
| Strom | $0.12/m³ (9%) |
| Wärme | $0.35/m³ (25%) |
| **Gesamt** | **$1.42/m³** |

---

## Sensitivitätsanalyse

### Einfluss der Kompressor-Druckdifferenz

| Δp | T_cond | SEC elektrisch | LCOW |
|----|--------|----------------|------|
| 5 mbar | 80.3°C | 0.62 kWh/m³ | $1.37/m³ |
| **10 mbar** | **80.5°C** | **1.23 kWh/m³** | **$1.42/m³** |
| 15 mbar | 80.8°C | 1.84 kWh/m³ | $1.47/m³ |
| 20 mbar | 81.0°C | 2.44 kWh/m³ | $1.52/m³ |
| 30 mbar | 81.5°C | 3.63 kWh/m³ | $1.63/m³ |

**Erkenntnis:** Kleinere Druckdifferenz = weniger Kompressorarbeit = günstiger. Aber: kleinere ΔT über Membran erfordert größere Membranfläche.

### Break-Even Analyse

MVR-MD wird günstiger als RO wenn:
- **Strompreis < $0.069/kWh** (bei Standard-Wärmepreis)
- **Kostenlose Abwärme verfügbar** (eliminiert $0.35/m³ Wärmekosten)
- **CAPEX-Reduktion um ~20%** durch Skaleneffekte

---

## Stärken und Schwächen

### Vorteile MVR-MD

1. **Niedrigster elektrischer SEC** (1.23 kWh/m³ vs. 3.5 kWh/m³ bei RO)
2. **Besser als konventionelle MVR** (10 kWh/m³ → 1.23 kWh/m³)
3. **Hohe Reinheit** des Permeats (keine Membranpermeation von Salz)
4. **Abwärmenutzung möglich** für thermischen Bedarf
5. **Weniger Membranfouling** als RO bei hoher Salinität

### Nachteile MVR-MD

1. **Thermischer Energiebedarf** (11.8 kWh_th/m³) durch HX-Verluste
2. **Komplexeres System** als RO (Vakuum, Kompressor, Wärmeintegration)
3. **Höhere CAPEX** geschätzt ($1100 vs. $1000/m³d)
4. **Membrankosten und -lebensdauer** noch unsicher

---

## Modelleinschränkungen

| Annahme | Realität | Auswirkung |
|---------|----------|------------|
| Membran-Wärmewiderstand = 0 | Endlicher Widerstand | SEC_th unterschätzt |
| Kein Fouling/Scaling | Betriebsproblem | Wartungskosten unterschätzt |
| Keine Pumpenarbeit | ~0.5 kWh/m³ zusätzlich | SEC_el unterschätzt |
| Ideale Wärmeintegration | Verluste unvermeidlich | Optimistisch |
| Geschätzte CAPEX | Hohe Unsicherheit | ±30% möglich |

---

## Fazit

### Hauptergebnisse

1. **MVR-MD ist unter Standardbedingungen 25% teurer als RO** ($1.42 vs. $1.14/m³)

2. **Der elektrische Energieverbrauch ist exzellent** — nur 1.23 kWh/m³, weniger als ein Drittel von RO

3. **Der thermische Bedarf ist der Kostentreiber** — 11.8 kWh_th/m³ durch Wärmetauscher-Ineffizienz

4. **Bei günstiger Energie wird MVR-MD konkurrenzfähig:**
   - Strompreis < $0.07/kWh, oder
   - Kostenlose Abwärme verfügbar

5. **Deutlich besser als andere thermische Verfahren** (MED, MSF, konv. MVR)

### Empfehlung

MVR-MD ist interessant für Standorte mit:
- Verfügbarer Niedertemperatur-Abwärme (Industrie, Kraftwerke, Geothermie)
- Sehr günstigem Strom (Solar/Wind mit <$0.05/kWh)
- Hoher Feed-Salinität (wo RO-Membranen Probleme haben)
- Strengen Permeat-Reinheitsanforderungen

Für Standard-Meerwasserentsalzung bleibt **RO die wirtschaftlichste Option**.

---

## Nächste Schritte

1. **Validierung** der Kompressor-Wirkungsgrade mit Herstellerdaten
2. **Einbeziehung** von Pumpenarbeit und Hilfsaggregaten
3. **Membrankosten-Analyse** (Lebensdauer, Ersatz)
4. **Pilotanlagen-Daten** zum Vergleich mit Modell
5. **Standort-spezifische Analyse** mit realen Energiepreisen

---

*Erstellt mit MVR-MD Simulation v1.0*
*https://github.com/BMoer/Wasser_Entsaltzung*
