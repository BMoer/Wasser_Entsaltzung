#!/usr/bin/env python3
"""
MVR-MD Simulation - Main Script

Simulates a vacuum membrane distillation process with mechanical vapor recompression
for seawater desalination and compares it to established technologies.
"""

from src.process import MVR_MD_Process
from src.economics import compare_technologies, format_comparison_table, generate_report


def print_summary(results: dict) -> None:
    """Print formatted summary of simulation results."""
    print("\n" + "=" * 60)
    print("MVR-MD Simulation Results")
    print("=" * 60)

    print("\nMass Flows:")
    print(f"  Feed:        {results['mass_flows']['feed']:.3f} kg/s ({results['salinities']['feed']:.0f} g/L)")
    print(f"  Permeat:     {results['mass_flows']['permeate']:.3f} kg/s (0 g/L)")
    print(f"  Konzentrat:  {results['mass_flows']['concentrate']:.3f} kg/s ({results['salinities']['concentrate']:.0f} g/L)")

    print("\nVolume Flows:")
    print(f"  Permeat:     {results['volume_flows']['permeate_m3_h']:.2f} m³/h = {results['volume_flows']['permeate_m3_d']:.1f} m³/d")

    print("\nOperating Conditions:")
    print(f"  Verdampfer:  {results['temperatures']['evaporator']:.1f}°C @ {results['pressures']['evaporator_mbar']:.0f} mbar")
    print(f"  Kondensator: {results['temperatures']['condenser']:.1f}°C @ {results['pressures']['condenser_mbar']:.0f} mbar")
    print(f"  ΔT Membran:  {results['delta_T']['membrane']:.1f}°C")
    print(f"  Feed nach HX: {results['temperatures']['feed_preheated']:.1f}°C")

    print("\nEnergy:")
    print(f"  Kompressor:         {results['energy']['W_compressor_kW']:.2f} kW")
    print(f"  HX Wärmerückgew.:   {results['energy']['Q_HX_recovered_kW']:.1f} kW ({results['efficiencies']['HX_effectiveness']*100:.0f}%)")
    print(f"  Externe Heizung:    {results['energy']['Q_external_kW']:.2f} kW")

    print("\nSpecific Energy Consumption (SEC):")
    print(f"  Elektrisch:         {results['SEC']['electric_kWh_m3']:.2f} kWh/m³")
    print(f"  Thermisch:          {results['SEC']['thermal_kWh_m3']:.2f} kWh_th/m³")
    print(f"  Primärenergie (η=0.4): {results['SEC']['primary_kWh_m3']:.2f} kWh_PE/m³")

    print("\n" + "-" * 60)


def main():
    print("Starting MVR-MD Simulation...")
    print("-" * 40)

    # 1. Initialize process (basis: 1 kg/s feed)
    process = MVR_MD_Process(
        feed_flow=1.0,           # kg/s
        feed_temp=25,            # °C
        feed_salinity=35,        # g/L (seawater)
        T_evap=80,               # °C
        delta_p_comp=1000,       # Pa (10 mbar)
        recovery=0.5,            # 50%
        eta_HX=0.90,             # 90% heat exchanger effectiveness
        eta_comp=0.75,           # 75% isentropic compressor efficiency
    )

    # 2. Solve steady-state
    print("Solving process model...")
    results = process.solve()

    # 3. Print summary
    print_summary(results)

    # 4. Compare with reference technologies
    print("\n" + "=" * 60)
    print("Technology Comparison")
    print("=" * 60)

    comparison = compare_technologies(
        mvr_md_results=results,
        mvr_md_capex_per_m3d=1100,  # Estimated CAPEX $/m³/day
        mvr_md_opex_per_m3=0.60,    # Estimated OPEX $/m³
        mvr_md_lifetime=20,         # years
        electricity_price=0.10,     # $/kWh
        heat_price=0.03,            # $/kWh_th (low-grade heat)
        capacity_m3d=1000,          # 1000 m³/day reference plant
    )

    print(format_comparison_table(comparison))

    # 5. Key comparison with RO
    mvr_md = comparison['MVR_MD']
    ro = comparison['RO_seawater']

    print("\n" + "=" * 60)
    print("VERDICT: Is MVR-MD cheaper than RO?")
    print("=" * 60)

    if mvr_md['LCOW_total'] < ro['LCOW_total']:
        delta = ro['LCOW_total'] - mvr_md['LCOW_total']
        print(f"\n  ✓ YES - MVR-MD is ${delta:.2f}/m³ cheaper ({delta/ro['LCOW_total']*100:.1f}% less)")
        print(f"\n    MVR-MD: ${mvr_md['LCOW_total']:.2f}/m³")
        print(f"    RO:     ${ro['LCOW_total']:.2f}/m³")
    else:
        delta = mvr_md['LCOW_total'] - ro['LCOW_total']
        print(f"\n  ✗ NO - MVR-MD is ${delta:.2f}/m³ more expensive ({delta/ro['LCOW_total']*100:.1f}% more)")
        print(f"\n    MVR-MD: ${mvr_md['LCOW_total']:.2f}/m³")
        print(f"    RO:     ${ro['LCOW_total']:.2f}/m³")

    # Break-even analysis
    print("\n" + "-" * 40)
    print("Break-even Analysis:")

    # At what electricity price would MVR-MD be competitive?
    fixed_costs_diff = (mvr_md['LCOW_capex'] + mvr_md['LCOW_opex']) - (ro['LCOW_capex'] + ro['LCOW_opex'])
    sec_diff = mvr_md['SEC_electric'] - ro['SEC_electric']

    if sec_diff != 0:
        # MVR_MD total = RO total when:
        # fixed_mvr + SEC_mvr * p_el = fixed_ro + SEC_ro * p_el
        # p_el * (SEC_mvr - SEC_ro) = fixed_ro - fixed_mvr
        # p_el = (fixed_ro - fixed_mvr) / (SEC_mvr - SEC_ro)
        breakeven_price = -fixed_costs_diff / sec_diff
        if breakeven_price > 0:
            print(f"  Break-even electricity price: ${breakeven_price:.3f}/kWh")
            if breakeven_price < 0.10:
                print(f"  → MVR-MD becomes competitive when electricity < ${breakeven_price:.3f}/kWh")
            else:
                print(f"  → MVR-MD needs very cheap electricity (< ${breakeven_price:.3f}/kWh)")

    print()

    # 6. Generate report
    report_path = "results/comparison.md"
    report = generate_report(results, comparison, report_path)
    print(f"Detailed report saved to: {report_path}")
    print()

    # 7. Sensitivity analysis
    print("=" * 60)
    print("Sensitivity Analysis: Compressor Pressure Difference")
    print("=" * 60)
    print(f"{'Δp [mbar]':>12} {'T_cond [°C]':>12} {'SEC_el [kWh/m³]':>16} {'LCOW [$/m³]':>12}")
    print("-" * 52)

    for delta_p_mbar in [5, 10, 15, 20, 30]:
        process_sens = MVR_MD_Process(
            feed_flow=1.0,
            T_evap=80,
            delta_p_comp=delta_p_mbar * 100,  # Convert mbar to Pa
            recovery=0.5,
            eta_HX=0.90,
            eta_comp=0.75,
        )
        results_sens = process_sens.solve()
        comparison_sens = compare_technologies(results_sens)
        mvr_sens = comparison_sens['MVR_MD']

        print(f"{delta_p_mbar:>12} {results_sens['temperatures']['condenser']:>12.1f} "
              f"{results_sens['SEC']['electric_kWh_m3']:>16.2f} {mvr_sens['LCOW_total']:>12.2f}")

    print()

    return results, comparison


if __name__ == "__main__":
    results, comparison = main()
