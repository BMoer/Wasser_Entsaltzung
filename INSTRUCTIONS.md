# MVR-Membrandestillation Simulation – Instructions für Claude Code

## Projektziel

Stationäres thermodynamisches Modell einer **Vakuum-Membrandestillation mit mechanischer Brüdenverdichtung (MVR-MD)** zur Meerwasserentsalzung. 

**Kernfrage:** Kann dieses Verfahren Wasser günstiger herstellen als etablierte Methoden (RO, MED, MSF, konventionelle MVR)?

---

## Prozessbeschreibung

### Flowsheet

```
Salzwasser (35 g/L, 25°C, ṁ_feed)
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│              GEGENSTROM-WÄRMETAUSCHER (HX)                      │
│   Feed vorgewärmt durch:                                        │
│   - Konzentrat-Ablauf (70 g/L, ~80°C → ~27°C)                  │
│   - Permeat-Ablauf (~85°C → ~27°C)                             │
│   Wirkungsgrad: η_HX = 90%                                      │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼ T_feed_preheated ≈ 78°C
┌─────────────────────────────────────────────────────────────────┐
│                    VERDAMPFERKAMMER                             │
│   Betriebsdruck: p_evap ≈ 470 mbar                             │
│   Sättigungstemperatur: T_evap = 80°C                          │
│                                                                 │
│   - Salzwasser fließt als dünner Film über Membranoberfläche   │
│   - Teilverdampfung findet statt                               │
│   - Konzentrat (70 g/L) fließt ab                              │
│   - Dampf (ṁ_vapor) steigt auf                                 │
└─────────────────────────────────────────────────────────────────┘
        │ Dampf bei p_evap, T_evap
        ▼
┌─────────────────────────────────────────────────────────────────┐
│              KOMPRESSOR (Brüdenverdichter)                      │
│   Druckerhöhung: Δp ≈ 10 mbar                                  │
│   p_cond = p_evap + Δp ≈ 480 mbar                              │
│   → Sättigungstemperatur steigt auf T_cond ≈ 85°C              │
│   Isentroper Wirkungsgrad: η_is = 75%                          │
└─────────────────────────────────────────────────────────────────┘
        │ Dampf bei p_cond, leicht überhitzt
        ▼
┌─────────────────────────────────────────────────────────────────┐
│                  KONDENSATORKAMMER                              │
│   (gegenüberliegende Seite der Membran)                        │
│                                                                 │
│   - Dampf kondensiert bei T_cond ≈ 85°C                        │
│   - Kondensationswärme Q_cond fließt durch Membran             │
│   - Membran-Wärmewiderstand vernachlässigbar (dünn)            │
│   - Q_cond ≈ Q_evap (Wärmeintegration)                         │
│   - Permeat (Reinstwasser) fließt ab                           │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
    Permeat + Konzentrat → zurück durch HX → Auslass
```

### Massenbilanzen

- **Feed:** ṁ_feed [kg/s], Salzgehalt S_feed = 35 g/L
- **Permeat:** ṁ_permeat = 0.5 × ṁ_feed (50% Recovery)
- **Konzentrat:** ṁ_conc = 0.5 × ṁ_feed, Salzgehalt S_conc = 70 g/L

### Energiebilanzen

1. **Verdampfungswärme:**
   ```
   Q_evap = ṁ_permeat × h_fg(T_evap)
   ```
   wobei h_fg ≈ 2.308 MJ/kg bei 80°C

2. **Kondensationswärme:**
   ```
   Q_cond = ṁ_permeat × h_fg(T_cond) ≈ Q_evap
   ```
   Wärme fließt durch Membran zurück → Netto-Wärmebedarf ≈ 0

3. **Kompressorarbeit (Hauptenergieverbraucher):**
   ```
   W_comp = ṁ_vapor × (h_out_is - h_in) / η_is
   ```
   - h_in: Enthalpie Sattdampf bei p_evap
   - h_out_is: Enthalpie nach isentroper Verdichtung auf p_cond
   - η_is = 0.75

4. **Wärmetauscher-Verluste:**
   ```
   Q_loss_HX = (1 - η_HX) × Q_recoverable
   ```
   Diese Wärme muss extern zugeführt werden (elektrisch oder thermisch).

5. **Startup/Zusatzheizung:**
   ```
   Q_startup = ṁ_feed × cp × (T_feed_preheated - T_feed_after_HX)
   ```
   Nur relevant, wenn HX nicht 100% erreicht.

---

## Annahmen und Parameter

### Fixe Parameter

| Parameter | Symbol | Wert | Einheit |
|-----------|--------|------|---------|
| Feed-Temperatur | T_feed | 25 | °C |
| Feed-Salzgehalt | S_feed | 35 | g/L |
| Verdampfungstemperatur | T_evap | 80 | °C |
| Druckdifferenz Kompressor | Δp | 10 | mbar |
| Recovery-Rate | RR | 50 | % |
| HX-Wirkungsgrad | η_HX | 90 | % |
| Kompressor isentrop. WG | η_is | 75 | % |

### Zu berechnende Größen

- Verdampfungsdruck p_evap = p_sat(T_evap)
- Kondensationsdruck p_cond = p_evap + Δp
- Kondensationstemperatur T_cond = T_sat(p_cond)
- Spezifische Kompressorarbeit w_comp [kJ/kg_permeat]
- Spezifischer Energieverbrauch SEC [kWh/m³_permeat]

---

## Modellstruktur (Python)

### Dateistruktur

```
mvr_md_simulation/
├── INSTRUCTIONS.md          # Diese Datei
├── src/
│   ├── __init__.py
│   ├── properties.py        # Stoffdaten Wasser/Dampf (idealerweise CoolProp)
│   ├── components.py        # Klassen: HeatExchanger, Evaporator, Compressor, Condenser
│   ├── process.py           # Gesamtprozess-Klasse mit solve()
│   └── economics.py         # LCOW-Berechnung, Vergleich mit Referenzverfahren
├── main.py                  # Hauptskript: Berechnung + Output
├── results/
│   └── comparison.md        # Ergebniszusammenfassung
└── requirements.txt         # CoolProp, numpy, (optional: matplotlib)
```

### Kernfunktionalität

#### 1. `properties.py`
```python
# Nutze CoolProp für Wasserdampftafeln
# Fallback: Näherungsformeln falls CoolProp nicht verfügbar

def p_sat(T_celsius) -> float:
    """Sättigungsdruck [Pa] bei gegebener Temperatur [°C]"""
    
def T_sat(p_pascal) -> float:
    """Sättigungstemperatur [°C] bei gegebenem Druck [Pa]"""
    
def h_fg(T_celsius) -> float:
    """Verdampfungsenthalpie [J/kg] bei gegebener Temperatur"""
    
def h_vapor_sat(T_celsius) -> float:
    """Enthalpie Sattdampf [J/kg]"""
    
def s_vapor_sat(T_celsius) -> float:
    """Entropie Sattdampf [J/(kg·K)]"""
    
def h_vapor_ps(p_pascal, s_j_kgK) -> float:
    """Enthalpie bei gegebenem Druck und Entropie (für isentrope Verdichtung)"""
```

#### 2. `components.py`
```python
@dataclass
class StreamState:
    mass_flow: float      # kg/s
    temperature: float    # °C
    pressure: float       # Pa
    salinity: float       # g/L (0 für Dampf/Permeat)
    phase: str            # 'liquid', 'vapor', 'two-phase'
    enthalpy: float       # J/kg

class Evaporator:
    def calculate(self, feed: StreamState, p_operating: float) -> tuple[StreamState, StreamState]:
        """Returns (vapor_out, concentrate_out)"""
        
class Compressor:
    def __init__(self, eta_isentropic: float = 0.75):
        ...
    def calculate(self, vapor_in: StreamState, p_out: float) -> tuple[StreamState, float]:
        """Returns (vapor_out, W_shaft [W])"""

class Condenser:
    def calculate(self, vapor_in: StreamState) -> tuple[StreamState, float]:
        """Returns (liquid_out, Q_released [W])"""

class HeatExchanger:
    def __init__(self, effectiveness: float = 0.90):
        ...
    def calculate(self, cold_in: StreamState, hot_streams: list[StreamState]) -> ...:
        """Gegenstrom-WT Berechnung"""
```

#### 3. `process.py`
```python
class MVR_MD_Process:
    def __init__(self, 
                 feed_flow: float,           # kg/s
                 feed_temp: float = 25,      # °C
                 feed_salinity: float = 35,  # g/L
                 T_evap: float = 80,         # °C
                 delta_p_comp: float = 1000, # Pa (10 mbar)
                 recovery: float = 0.5,
                 eta_HX: float = 0.90,
                 eta_comp: float = 0.75):
        ...
    
    def solve(self) -> dict:
        """
        Berechnet stationären Betriebspunkt.
        
        Returns:
            {
                'mass_flows': {...},           # kg/s
                'temperatures': {...},         # °C
                'pressures': {...},            # Pa
                'W_compressor': float,         # W
                'Q_HX_recovered': float,       # W
                'Q_external': float,           # W (Zusatzheizung)
                'SEC_electric': float,         # kWh/m³
                'SEC_thermal': float,          # kWh_th/m³
            }
        """
```

#### 4. `economics.py`
```python
# Vergleichswerte (Literatur/Industrie)
REFERENCE_TECHNOLOGIES = {
    'RO_seawater': {
        'SEC_electric': 3.5,    # kWh/m³
        'SEC_thermal': 0,
        'capex_per_m3d': 1000,  # $/m³/day Kapazität
        'opex_per_m3': 0.5,     # $/m³
        'lifetime_years': 25,
    },
    'MED': {
        'SEC_electric': 1.5,
        'SEC_thermal': 40,      # kWh_th/m³ (aus Abwärme)
        'capex_per_m3d': 1500,
        'opex_per_m3': 0.8,
        'lifetime_years': 25,
    },
    'MSF': {
        'SEC_electric': 3.5,
        'SEC_thermal': 80,
        'capex_per_m3d': 1800,
        'opex_per_m3': 1.0,
        'lifetime_years': 30,
    },
    'MVR_conventional': {
        'SEC_electric': 10,
        'SEC_thermal': 0,
        'capex_per_m3d': 1200,
        'opex_per_m3': 0.7,
        'lifetime_years': 20,
    },
}

def calculate_lcow(SEC_electric: float, 
                   SEC_thermal: float,
                   capex_per_m3d: float,
                   opex_per_m3: float,
                   electricity_price: float = 0.10,  # $/kWh
                   heat_price: float = 0.03,         # $/kWh_th
                   capacity_m3d: float = 1000,
                   lifetime_years: float = 25,
                   discount_rate: float = 0.08) -> float:
    """
    Levelized Cost of Water [$/m³]
    """

def compare_technologies(mvr_md_results: dict) -> pd.DataFrame:
    """Vergleichstabelle aller Technologien"""
```

#### 5. `main.py`
```python
def main():
    # 1. Prozess initialisieren (Basis: 1 kg/s Feed)
    process = MVR_MD_Process(feed_flow=1.0)
    
    # 2. Lösen
    results = process.solve()
    
    # 3. Ergebnisse ausgeben
    print_summary(results)
    
    # 4. Vergleich mit Referenztechnologien
    comparison = compare_technologies(results)
    print(comparison)
    
    # 5. Sensitivitätsanalyse (optional)
    # - Variation von Δp_comp
    # - Variation von η_HX
    # - Variation von Recovery-Rate
    
    # 6. Markdown-Report generieren
    generate_report(results, comparison)
```

---

## Erwartete Outputs

### 1. Konsolenausgabe
```
=== MVR-MD Simulation Results ===

Mass Flows:
  Feed:        1.000 kg/s (35 g/L)
  Permeat:     0.500 kg/s (0 g/L)  
  Concentrate: 0.500 kg/s (70 g/L)

Operating Conditions:
  Evaporator:  80.0°C @ 473 mbar
  Condenser:   85.2°C @ 483 mbar
  ΔT_membrane: 5.2°C

Energy:
  Compressor power:     XX.X kW
  HX heat recovery:     XX.X kW (90%)
  External heating:     XX.X kW
  
Specific Energy Consumption:
  Electrical: X.XX kWh/m³
  Thermal:    X.XX kWh/m³
  Total (PE): X.XX kWh/m³  (Primary Energy, η_el=0.4)

=== Technology Comparison ===
| Technology | SEC_el | SEC_th | LCOW   |
|------------|--------|--------|--------|
| MVR-MD     | X.XX   | X.XX   | $X.XX  |
| RO         | 3.50   | 0.00   | $X.XX  |
| MED        | 1.50   | 40.0   | $X.XX  |
| MSF        | 3.50   | 80.0   | $X.XX  |
| MVR conv.  | 10.0   | 0.00   | $X.XX  |
```

### 2. `results/comparison.md`
Vollständiger Bericht mit:
- Prozessbeschreibung
- Alle berechneten Werte
- Vergleichstabelle
- Fazit: Ist das Verfahren konkurrenzfähig?
- Identifizierte Unsicherheiten und nächste Schritte

---

## Erfolgskriterien

Das Modell ist erfolgreich, wenn:

1. **Physikalisch konsistent:** Energie- und Massenbilanzen schließen (< 1% Fehler)
2. **Plausible Ergebnisse:** SEC liegt im erwarteten Bereich (5-15 kWh/m³)
3. **Klare Aussage:** Eindeutige Antwort auf "Ist das Verfahren günstiger als RO?"
4. **Dokumentiert:** Alle Annahmen und Quellen nachvollziehbar

---

## Hinweise für Claude Code

1. **CoolProp installieren:** `pip install CoolProp` – falls das fehlschlägt, Fallback auf Näherungsformeln (Antoine-Gleichung etc.)

2. **Iterative Lösung:** Der Gegenstrom-WT könnte eine iterative Berechnung erfordern (Feed-Temperatur nach HX hängt von Prozess ab, der wiederum von Feed-Temperatur abhängt).

3. **Einheiten konsistent halten:** SI-Einheiten intern (Pa, K, J), Ausgabe in praktischen Einheiten (mbar, °C, kWh/m³).

4. **Sanity Checks einbauen:**
   - T_cond > T_evap (sonst funktioniert Wärmeübertragung nicht)
   - Kompressorarbeit > 0
   - Recovery-Rate physikalisch sinnvoll (< 70% bei Meerwasser wegen Scaling)

5. **Keine Overengineering:** Einfaches Modell zuerst, Komplexität nur wenn nötig.
