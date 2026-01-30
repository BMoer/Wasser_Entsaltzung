"""
MVR-MD Process simulation.
"""

from typing import Dict, Any
from . import properties as props
from .components import StreamState, Evaporator, Compressor, Condenser, HeatExchanger


class MVR_MD_Process:
    """
    Complete MVR Membrane Distillation process simulation.
    """

    def __init__(self,
                 feed_flow: float,           # kg/s
                 feed_temp: float = 25,      # °C
                 feed_salinity: float = 35,  # g/L
                 T_evap: float = 80,         # °C
                 delta_p_comp: float = 1000, # Pa (10 mbar)
                 recovery: float = 0.5,
                 eta_HX: float = 0.90,
                 eta_comp: float = 0.75):
        """
        Initialize MVR-MD process.

        Args:
            feed_flow: Feed mass flow rate [kg/s]
            feed_temp: Feed temperature [°C]
            feed_salinity: Feed salinity [g/L]
            T_evap: Evaporation temperature [°C]
            delta_p_comp: Compressor pressure increase [Pa]
            recovery: Recovery rate (fraction of feed becoming permeate)
            eta_HX: Heat exchanger effectiveness
            eta_comp: Compressor isentropic efficiency
        """
        self.feed_flow = feed_flow
        self.feed_temp = feed_temp
        self.feed_salinity = feed_salinity
        self.T_evap = T_evap
        self.delta_p_comp = delta_p_comp
        self.recovery = recovery
        self.eta_HX = eta_HX
        self.eta_comp = eta_comp

        # Initialize components
        self.evaporator = Evaporator(recovery_rate=recovery)
        self.compressor = Compressor(eta_isentropic=eta_comp)
        self.condenser = Condenser()
        self.heat_exchanger = HeatExchanger(effectiveness=eta_HX)

    def solve(self) -> Dict[str, Any]:
        """
        Calculate steady-state operating point.

        Returns:
            Dictionary with all process results
        """
        # Operating pressures
        p_evap = props.p_sat(self.T_evap)
        p_cond = p_evap + self.delta_p_comp
        T_cond = props.T_sat(p_cond)

        # Sanity check
        if T_cond <= self.T_evap:
            raise ValueError(f"T_cond ({T_cond:.1f}°C) must be > T_evap ({self.T_evap:.1f}°C)")

        # Step 1: Create feed stream (before HX - will be updated iteratively)
        feed_raw = StreamState(
            mass_flow=self.feed_flow,
            temperature=self.feed_temp,
            pressure=101325,  # Atmospheric
            salinity=self.feed_salinity,
            phase='liquid',
            enthalpy=props.cp_liquid(self.feed_temp, self.feed_salinity) * self.feed_temp
        )

        # Iterative solution for heat exchanger
        # Initial guess: feed preheated to T_evap - 5°C
        T_feed_preheated_guess = self.T_evap - 5

        for iteration in range(20):
            # Step 2: Evaporator
            feed_to_evap = StreamState(
                mass_flow=self.feed_flow,
                temperature=T_feed_preheated_guess,
                pressure=p_evap,
                salinity=self.feed_salinity,
                phase='liquid',
                enthalpy=props.cp_liquid(T_feed_preheated_guess, self.feed_salinity) * T_feed_preheated_guess
            )

            vapor, concentrate = self.evaporator.calculate(feed_to_evap, p_evap)
            Q_evap = self.evaporator.heat_required(feed_to_evap, vapor)

            # Step 3: Compressor
            vapor_compressed, W_comp = self.compressor.calculate(vapor, p_cond)

            # Step 4: Condenser
            permeate, Q_cond = self.condenser.calculate(vapor_compressed)

            # Step 5: Heat exchanger
            hot_streams = [permeate, concentrate]
            feed_preheated, hot_out, Q_HX = self.heat_exchanger.calculate(
                feed_raw, hot_streams, self.T_evap
            )

            # Check convergence
            T_diff = abs(feed_preheated.temperature - T_feed_preheated_guess)
            T_feed_preheated_guess = feed_preheated.temperature

            if T_diff < 0.01:
                break

        # Calculate external heat required
        # Heat needed to bring feed from preheated temperature to evaporation temperature
        cp_feed = props.cp_liquid(feed_preheated.temperature, self.feed_salinity)
        Q_to_evap_temp = self.feed_flow * cp_feed * (self.T_evap - feed_preheated.temperature)

        # Total external heat = heat to reach evap temp + evaporation heat - condensation heat recovered
        # In ideal case with membrane heat transfer: Q_cond ≈ Q_evap
        # External heat needed is primarily from HX losses
        Q_external = Q_to_evap_temp

        # Specific energy consumption
        m_permeate = permeate.mass_flow
        rho_permeate = props.rho_liquid(permeate.temperature, 0)
        V_permeate_m3_s = m_permeate / rho_permeate

        # Convert to kWh/m³
        SEC_electric = (W_comp / 1000) / (V_permeate_m3_s * 3600)  # kWh/m³
        SEC_thermal = (Q_external / 1000) / (V_permeate_m3_s * 3600)  # kWh_th/m³

        # Primary energy equivalent (assuming 40% electricity generation efficiency)
        eta_electricity = 0.4
        SEC_primary = SEC_electric / eta_electricity + SEC_thermal

        results = {
            # Mass flows
            'mass_flows': {
                'feed': self.feed_flow,
                'permeate': m_permeate,
                'concentrate': concentrate.mass_flow,
            },
            # Volumetric flows
            'volume_flows': {
                'permeate_m3_h': V_permeate_m3_s * 3600,
                'permeate_m3_d': V_permeate_m3_s * 3600 * 24,
            },
            # Salinities
            'salinities': {
                'feed': self.feed_salinity,
                'permeate': 0,
                'concentrate': concentrate.salinity,
            },
            # Temperatures
            'temperatures': {
                'feed_raw': self.feed_temp,
                'feed_preheated': feed_preheated.temperature,
                'evaporator': self.T_evap,
                'condenser': T_cond,
                'permeate_out': hot_out[0].temperature,
                'concentrate_out': hot_out[1].temperature,
            },
            # Pressures
            'pressures': {
                'evaporator_Pa': p_evap,
                'evaporator_mbar': p_evap / 100,
                'condenser_Pa': p_cond,
                'condenser_mbar': p_cond / 100,
                'delta_p_mbar': self.delta_p_comp / 100,
            },
            # Energy
            'energy': {
                'W_compressor_W': W_comp,
                'W_compressor_kW': W_comp / 1000,
                'Q_evaporation_kW': Q_evap / 1000,
                'Q_condensation_kW': Q_cond / 1000,
                'Q_HX_recovered_kW': Q_HX / 1000,
                'Q_external_kW': Q_external / 1000,
            },
            # Specific energy consumption
            'SEC': {
                'electric_kWh_m3': SEC_electric,
                'thermal_kWh_m3': SEC_thermal,
                'primary_kWh_m3': SEC_primary,
            },
            # Efficiencies
            'efficiencies': {
                'recovery_rate': self.recovery,
                'HX_effectiveness': self.eta_HX,
                'compressor_isentropic': self.eta_comp,
            },
            # Temperature differences
            'delta_T': {
                'membrane': T_cond - self.T_evap,
                'approach_HX': self.T_evap - feed_preheated.temperature,
            },
            # Convergence
            'convergence': {
                'iterations': iteration + 1,
                'T_diff_final': T_diff,
            }
        }

        # Sanity checks
        self._sanity_checks(results)

        return results

    def _sanity_checks(self, results: Dict) -> None:
        """
        Perform sanity checks on results.
        """
        # Mass balance
        m_in = results['mass_flows']['feed']
        m_out = results['mass_flows']['permeate'] + results['mass_flows']['concentrate']
        mass_error = abs(m_in - m_out) / m_in
        if mass_error > 0.01:
            print(f"Warning: Mass balance error = {mass_error*100:.2f}%")

        # Salt balance
        S_in = results['mass_flows']['feed'] * results['salinities']['feed']
        S_out = results['mass_flows']['concentrate'] * results['salinities']['concentrate']
        salt_error = abs(S_in - S_out) / S_in
        if salt_error > 0.01:
            print(f"Warning: Salt balance error = {salt_error*100:.2f}%")

        # Temperature checks
        T_cond = results['temperatures']['condenser']
        T_evap = results['temperatures']['evaporator']
        if T_cond <= T_evap:
            print(f"Warning: T_cond ({T_cond:.1f}°C) should be > T_evap ({T_evap:.1f}°C)")

        # Energy checks
        if results['energy']['W_compressor_kW'] < 0:
            print("Warning: Negative compressor power")

        # SEC plausibility
        SEC = results['SEC']['electric_kWh_m3']
        if SEC < 1 or SEC > 50:
            print(f"Warning: SEC ({SEC:.1f} kWh/m³) outside expected range (1-50)")
