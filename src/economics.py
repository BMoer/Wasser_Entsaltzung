"""
Economic analysis for desalination technologies.
LCOW (Levelized Cost of Water) calculations and technology comparison.
"""

from typing import Dict, Any

# Reference technology data from literature/industry
REFERENCE_TECHNOLOGIES = {
    'RO_seawater': {
        'name': 'Reverse Osmosis (Seawater)',
        'SEC_electric': 3.5,    # kWh/m³
        'SEC_thermal': 0,       # kWh_th/m³
        'capex_per_m3d': 1000,  # $/m³/day capacity
        'opex_per_m3': 0.50,    # $/m³ (chemicals, maintenance, membrane replacement)
        'lifetime_years': 25,
    },
    'MED': {
        'name': 'Multi-Effect Distillation',
        'SEC_electric': 1.5,    # kWh/m³
        'SEC_thermal': 40,      # kWh_th/m³ (low-grade heat)
        'capex_per_m3d': 1500,  # $/m³/day
        'opex_per_m3': 0.80,    # $/m³
        'lifetime_years': 25,
    },
    'MSF': {
        'name': 'Multi-Stage Flash',
        'SEC_electric': 3.5,    # kWh/m³
        'SEC_thermal': 80,      # kWh_th/m³
        'capex_per_m3d': 1800,  # $/m³/day
        'opex_per_m3': 1.00,    # $/m³
        'lifetime_years': 30,
    },
    'MVR_conventional': {
        'name': 'Conventional MVR Evaporator',
        'SEC_electric': 10,     # kWh/m³
        'SEC_thermal': 0,       # kWh_th/m³
        'capex_per_m3d': 1200,  # $/m³/day
        'opex_per_m3': 0.70,    # $/m³
        'lifetime_years': 20,
    },
}


def calculate_lcow(SEC_electric: float,
                   SEC_thermal: float,
                   capex_per_m3d: float,
                   opex_per_m3: float,
                   electricity_price: float = 0.10,  # $/kWh
                   heat_price: float = 0.03,         # $/kWh_th
                   capacity_m3d: float = 1000,       # m³/day
                   lifetime_years: float = 25,
                   discount_rate: float = 0.08,
                   capacity_factor: float = 0.90) -> Dict[str, float]:
    """
    Calculate Levelized Cost of Water (LCOW).

    Args:
        SEC_electric: Specific electrical energy consumption [kWh/m³]
        SEC_thermal: Specific thermal energy consumption [kWh_th/m³]
        capex_per_m3d: Capital cost per unit daily capacity [$/m³/day]
        opex_per_m3: Operating cost excluding energy [$/m³]
        electricity_price: Electricity price [$/kWh]
        heat_price: Heat price [$/kWh_th]
        capacity_m3d: Plant capacity [m³/day]
        lifetime_years: Plant lifetime [years]
        discount_rate: Discount rate for NPV calculation
        capacity_factor: Annual capacity factor

    Returns:
        Dictionary with LCOW breakdown
    """
    # Total CAPEX
    total_capex = capex_per_m3d * capacity_m3d

    # Annual water production
    annual_production_m3 = capacity_m3d * 365 * capacity_factor

    # Capital recovery factor (CRF)
    r = discount_rate
    n = lifetime_years
    crf = (r * (1 + r)**n) / ((1 + r)**n - 1)

    # Annualized capital cost
    annual_capex = total_capex * crf
    capex_per_m3 = annual_capex / annual_production_m3

    # Energy costs
    energy_electric_per_m3 = SEC_electric * electricity_price
    energy_thermal_per_m3 = SEC_thermal * heat_price
    energy_total_per_m3 = energy_electric_per_m3 + energy_thermal_per_m3

    # Total LCOW
    lcow = capex_per_m3 + opex_per_m3 + energy_total_per_m3

    return {
        'LCOW_total': lcow,
        'LCOW_capex': capex_per_m3,
        'LCOW_opex': opex_per_m3,
        'LCOW_energy_electric': energy_electric_per_m3,
        'LCOW_energy_thermal': energy_thermal_per_m3,
        'LCOW_energy_total': energy_total_per_m3,
        'total_capex': total_capex,
        'annual_production_m3': annual_production_m3,
        'CRF': crf,
    }


def compare_technologies(mvr_md_results: Dict[str, Any],
                         mvr_md_capex_per_m3d: float = 1100,
                         mvr_md_opex_per_m3: float = 0.60,
                         mvr_md_lifetime: float = 20,
                         electricity_price: float = 0.10,
                         heat_price: float = 0.03,
                         capacity_m3d: float = 1000) -> Dict[str, Dict]:
    """
    Compare MVR-MD with reference technologies.

    Args:
        mvr_md_results: Results from MVR_MD_Process.solve()
        mvr_md_capex_per_m3d: Estimated CAPEX for MVR-MD [$/m³/day]
        mvr_md_opex_per_m3: Estimated OPEX for MVR-MD [$/m³]
        mvr_md_lifetime: Expected lifetime [years]
        electricity_price: Electricity price [$/kWh]
        heat_price: Heat price [$/kWh_th]
        capacity_m3d: Comparison capacity [m³/day]

    Returns:
        Dictionary with comparison results for all technologies
    """
    comparison = {}

    # MVR-MD
    mvr_md_lcow = calculate_lcow(
        SEC_electric=mvr_md_results['SEC']['electric_kWh_m3'],
        SEC_thermal=mvr_md_results['SEC']['thermal_kWh_m3'],
        capex_per_m3d=mvr_md_capex_per_m3d,
        opex_per_m3=mvr_md_opex_per_m3,
        electricity_price=electricity_price,
        heat_price=heat_price,
        capacity_m3d=capacity_m3d,
        lifetime_years=mvr_md_lifetime,
    )

    comparison['MVR_MD'] = {
        'name': 'MVR Membrane Distillation',
        'SEC_electric': mvr_md_results['SEC']['electric_kWh_m3'],
        'SEC_thermal': mvr_md_results['SEC']['thermal_kWh_m3'],
        'capex_per_m3d': mvr_md_capex_per_m3d,
        'opex_per_m3': mvr_md_opex_per_m3,
        'lifetime_years': mvr_md_lifetime,
        **mvr_md_lcow,
    }

    # Reference technologies
    for tech_id, tech_data in REFERENCE_TECHNOLOGIES.items():
        tech_lcow = calculate_lcow(
            SEC_electric=tech_data['SEC_electric'],
            SEC_thermal=tech_data['SEC_thermal'],
            capex_per_m3d=tech_data['capex_per_m3d'],
            opex_per_m3=tech_data['opex_per_m3'],
            electricity_price=electricity_price,
            heat_price=heat_price,
            capacity_m3d=capacity_m3d,
            lifetime_years=tech_data['lifetime_years'],
        )

        comparison[tech_id] = {
            **tech_data,
            **tech_lcow,
        }

    return comparison


def format_comparison_table(comparison: Dict[str, Dict]) -> str:
    """
    Format comparison results as a text table.
    """
    lines = []
    lines.append("=" * 100)
    lines.append("Technology Comparison")
    lines.append("=" * 100)
    lines.append("")

    # Header
    header = f"{'Technology':<30} {'SEC_el':>10} {'SEC_th':>10} {'CAPEX':>10} {'OPEX':>10} {'LCOW':>12}"
    units = f"{'':30} {'kWh/m³':>10} {'kWh/m³':>10} {'$/m³d':>10} {'$/m³':>10} {'$/m³':>12}"
    lines.append(header)
    lines.append(units)
    lines.append("-" * 100)

    # Sort by LCOW
    sorted_techs = sorted(comparison.items(), key=lambda x: x[1]['LCOW_total'])

    for tech_id, data in sorted_techs:
        name = data['name'][:28]
        row = f"{name:<30} {data['SEC_electric']:>10.2f} {data['SEC_thermal']:>10.1f} "
        row += f"{data['capex_per_m3d']:>10.0f} {data['opex_per_m3']:>10.2f} "
        row += f"${data['LCOW_total']:>10.2f}"
        lines.append(row)

    lines.append("-" * 100)
    lines.append("")

    # LCOW breakdown for MVR-MD
    mvr_md = comparison['MVR_MD']
    lines.append("MVR-MD LCOW Breakdown:")
    lines.append(f"  Capital:     ${mvr_md['LCOW_capex']:.3f}/m³")
    lines.append(f"  Operations:  ${mvr_md['LCOW_opex']:.3f}/m³")
    lines.append(f"  Electricity: ${mvr_md['LCOW_energy_electric']:.3f}/m³")
    lines.append(f"  Heat:        ${mvr_md['LCOW_energy_thermal']:.3f}/m³")
    lines.append(f"  ─────────────────────")
    lines.append(f"  Total LCOW:  ${mvr_md['LCOW_total']:.3f}/m³")
    lines.append("")

    return "\n".join(lines)


def generate_report(results: Dict[str, Any],
                    comparison: Dict[str, Dict],
                    output_path: str = None) -> str:
    """
    Generate a comprehensive markdown report.
    """
    lines = []

    lines.append("# MVR-MD Simulation Results")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")

    # Key findings
    mvr_md = comparison['MVR_MD']
    ro = comparison['RO_seawater']

    if mvr_md['LCOW_total'] < ro['LCOW_total']:
        verdict = "**YES** - MVR-MD appears to be cost-competitive with RO."
        delta = ro['LCOW_total'] - mvr_md['LCOW_total']
        lines.append(f"**Can MVR-MD produce water cheaper than RO?** {verdict}")
        lines.append(f"MVR-MD LCOW: ${mvr_md['LCOW_total']:.2f}/m³ vs RO: ${ro['LCOW_total']:.2f}/m³")
        lines.append(f"Savings: ${delta:.2f}/m³ ({delta/ro['LCOW_total']*100:.1f}%)")
    else:
        verdict = "**NO** - MVR-MD is currently more expensive than RO."
        delta = mvr_md['LCOW_total'] - ro['LCOW_total']
        lines.append(f"**Can MVR-MD produce water cheaper than RO?** {verdict}")
        lines.append(f"MVR-MD LCOW: ${mvr_md['LCOW_total']:.2f}/m³ vs RO: ${ro['LCOW_total']:.2f}/m³")
        lines.append(f"Cost premium: ${delta:.2f}/m³ ({delta/ro['LCOW_total']*100:.1f}%)")

    lines.append("")

    # Process conditions
    lines.append("## Process Conditions")
    lines.append("")
    lines.append("| Parameter | Value | Unit |")
    lines.append("|-----------|-------|------|")
    lines.append(f"| Feed flow | {results['mass_flows']['feed']:.3f} | kg/s |")
    lines.append(f"| Feed salinity | {results['salinities']['feed']:.0f} | g/L |")
    lines.append(f"| Permeate flow | {results['mass_flows']['permeate']:.3f} | kg/s |")
    lines.append(f"| Concentrate salinity | {results['salinities']['concentrate']:.0f} | g/L |")
    lines.append(f"| Recovery rate | {results['efficiencies']['recovery_rate']*100:.0f} | % |")
    lines.append(f"| Evaporator temperature | {results['temperatures']['evaporator']:.1f} | °C |")
    lines.append(f"| Evaporator pressure | {results['pressures']['evaporator_mbar']:.0f} | mbar |")
    lines.append(f"| Condenser temperature | {results['temperatures']['condenser']:.1f} | °C |")
    lines.append(f"| Condenser pressure | {results['pressures']['condenser_mbar']:.0f} | mbar |")
    lines.append(f"| ΔT across membrane | {results['delta_T']['membrane']:.1f} | °C |")
    lines.append("")

    # Energy
    lines.append("## Energy Analysis")
    lines.append("")
    lines.append("| Parameter | Value | Unit |")
    lines.append("|-----------|-------|------|")
    lines.append(f"| Compressor power | {results['energy']['W_compressor_kW']:.2f} | kW |")
    lines.append(f"| Heat exchanger recovery | {results['energy']['Q_HX_recovered_kW']:.1f} | kW |")
    lines.append(f"| External heat required | {results['energy']['Q_external_kW']:.2f} | kW |")
    lines.append(f"| Evaporation heat | {results['energy']['Q_evaporation_kW']:.1f} | kW |")
    lines.append(f"| Condensation heat | {results['energy']['Q_condensation_kW']:.1f} | kW |")
    lines.append("")

    lines.append("### Specific Energy Consumption")
    lines.append("")
    lines.append("| Type | Value | Unit |")
    lines.append("|------|-------|------|")
    lines.append(f"| Electrical | {results['SEC']['electric_kWh_m3']:.2f} | kWh/m³ |")
    lines.append(f"| Thermal | {results['SEC']['thermal_kWh_m3']:.2f} | kWh_th/m³ |")
    lines.append(f"| Primary energy equivalent | {results['SEC']['primary_kWh_m3']:.2f} | kWh_PE/m³ |")
    lines.append("")

    # Comparison table
    lines.append("## Technology Comparison")
    lines.append("")
    lines.append("| Technology | SEC (el.) | SEC (th.) | LCOW |")
    lines.append("|------------|-----------|-----------|------|")

    sorted_techs = sorted(comparison.items(), key=lambda x: x[1]['LCOW_total'])
    for tech_id, data in sorted_techs:
        name = data['name'][:35]
        lines.append(f"| {name} | {data['SEC_electric']:.2f} kWh/m³ | {data['SEC_thermal']:.1f} kWh/m³ | ${data['LCOW_total']:.2f}/m³ |")

    lines.append("")

    # Conclusions
    lines.append("## Conclusions and Uncertainties")
    lines.append("")
    lines.append("### Key Findings")
    lines.append("")
    lines.append(f"1. **Electrical SEC**: {results['SEC']['electric_kWh_m3']:.2f} kWh/m³ - "
                 f"{'competitive with' if results['SEC']['electric_kWh_m3'] < 5 else 'higher than'} RO")
    lines.append(f"2. **Thermal SEC**: {results['SEC']['thermal_kWh_m3']:.2f} kWh_th/m³ - "
                 f"{'minimal' if results['SEC']['thermal_kWh_m3'] < 5 else 'significant'} external heat requirement")
    lines.append(f"3. **Heat integration**: {results['efficiencies']['HX_effectiveness']*100:.0f}% effective heat recovery")
    lines.append("")

    lines.append("### Model Limitations")
    lines.append("")
    lines.append("- Membrane thermal resistance assumed negligible")
    lines.append("- Fouling and scaling effects not modeled")
    lines.append("- Auxiliary equipment (pumps, controls) not included in energy balance")
    lines.append("- CAPEX estimates are preliminary and plant-scale dependent")
    lines.append("- Membrane costs and replacement intervals uncertain")
    lines.append("")

    lines.append("### Recommendations")
    lines.append("")
    lines.append("1. Validate compressor efficiency assumptions with manufacturer data")
    lines.append("2. Include pump work and auxiliary loads for more accurate SEC")
    lines.append("3. Sensitivity analysis on electricity price and CAPEX")
    lines.append("4. Experimental validation of heat transfer across membrane")
    lines.append("")

    report = "\n".join(lines)

    if output_path:
        with open(output_path, 'w') as f:
            f.write(report)

    return report
