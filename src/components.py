"""
Process components for MVR-MD simulation.
"""

from dataclasses import dataclass
from typing import Tuple, List
from . import properties as props


@dataclass
class StreamState:
    """Represents the thermodynamic state of a process stream."""
    mass_flow: float      # kg/s
    temperature: float    # °C
    pressure: float       # Pa
    salinity: float       # g/L (0 for vapor/permeate)
    phase: str            # 'liquid', 'vapor', 'two-phase'
    enthalpy: float       # J/kg

    def copy(self) -> 'StreamState':
        """Create a copy of this stream state."""
        return StreamState(
            mass_flow=self.mass_flow,
            temperature=self.temperature,
            pressure=self.pressure,
            salinity=self.salinity,
            phase=self.phase,
            enthalpy=self.enthalpy
        )


class Evaporator:
    """
    Vacuum evaporator chamber.
    Feed water partially evaporates, producing vapor and concentrated brine.
    """

    def __init__(self, recovery_rate: float = 0.5):
        """
        Args:
            recovery_rate: Fraction of feed that becomes permeate (0-1)
        """
        self.recovery_rate = recovery_rate

    def calculate(self, feed: StreamState, p_operating: float) -> Tuple[StreamState, StreamState]:
        """
        Calculate evaporator outputs.

        Args:
            feed: Feed stream entering evaporator
            p_operating: Operating pressure [Pa]

        Returns:
            Tuple of (vapor_out, concentrate_out)
        """
        # Operating temperature is saturation temperature at operating pressure
        T_evap = props.T_sat(p_operating)

        # Mass balance
        m_vapor = feed.mass_flow * self.recovery_rate
        m_concentrate = feed.mass_flow * (1 - self.recovery_rate)

        # Salt balance (salt stays in concentrate)
        S_concentrate = feed.salinity / (1 - self.recovery_rate)

        # Vapor stream
        h_vapor = props.h_vapor_sat(T_evap)
        vapor_out = StreamState(
            mass_flow=m_vapor,
            temperature=T_evap,
            pressure=p_operating,
            salinity=0,
            phase='vapor',
            enthalpy=h_vapor
        )

        # Concentrate stream
        h_concentrate = props.cp_liquid(T_evap, S_concentrate) * T_evap
        concentrate_out = StreamState(
            mass_flow=m_concentrate,
            temperature=T_evap,
            pressure=p_operating,
            salinity=S_concentrate,
            phase='liquid',
            enthalpy=h_concentrate
        )

        return vapor_out, concentrate_out

    def heat_required(self, feed: StreamState, vapor: StreamState) -> float:
        """
        Calculate heat required for evaporation [W].
        """
        return vapor.mass_flow * props.h_fg(vapor.temperature)


class Compressor:
    """
    Vapor compressor (mechanical vapor recompression).
    Compresses saturated vapor to higher pressure.
    """

    def __init__(self, eta_isentropic: float = 0.75):
        """
        Args:
            eta_isentropic: Isentropic efficiency (0-1)
        """
        self.eta_isentropic = eta_isentropic

    def calculate(self, vapor_in: StreamState, p_out: float) -> Tuple[StreamState, float]:
        """
        Calculate compressor output and power consumption.

        Args:
            vapor_in: Inlet vapor stream
            p_out: Outlet pressure [Pa]

        Returns:
            Tuple of (vapor_out, W_shaft [W])
        """
        # Inlet conditions
        h_in = vapor_in.enthalpy
        s_in = props.s_vapor_sat(vapor_in.temperature)

        # Isentropic outlet enthalpy
        h_out_isentropic = props.h_vapor_ps(p_out, s_in)

        # Actual outlet enthalpy (accounting for efficiency)
        h_out_actual = h_in + (h_out_isentropic - h_in) / self.eta_isentropic

        # Outlet temperature (superheated)
        T_sat_out = props.T_sat(p_out)
        # Estimate superheat from enthalpy difference
        cp_vapor = 2000  # J/(kg·K) approximate
        h_sat_out = props.h_vapor_sat(T_sat_out)
        T_out = T_sat_out + (h_out_actual - h_sat_out) / cp_vapor

        # Shaft power
        W_shaft = vapor_in.mass_flow * (h_out_actual - h_in)

        vapor_out = StreamState(
            mass_flow=vapor_in.mass_flow,
            temperature=T_out,
            pressure=p_out,
            salinity=0,
            phase='vapor',
            enthalpy=h_out_actual
        )

        return vapor_out, W_shaft


class Condenser:
    """
    Condenser chamber.
    Vapor condenses, releasing latent heat.
    """

    def calculate(self, vapor_in: StreamState) -> Tuple[StreamState, float]:
        """
        Calculate condenser output and heat released.

        Args:
            vapor_in: Inlet vapor stream

        Returns:
            Tuple of (liquid_out, Q_released [W])
        """
        # Condensation at saturation temperature
        T_cond = props.T_sat(vapor_in.pressure)

        # Heat released (vapor to saturated liquid)
        h_liquid = props.h_liquid_sat(T_cond)
        Q_released = vapor_in.mass_flow * (vapor_in.enthalpy - h_liquid)

        liquid_out = StreamState(
            mass_flow=vapor_in.mass_flow,
            temperature=T_cond,
            pressure=vapor_in.pressure,
            salinity=0,
            phase='liquid',
            enthalpy=h_liquid
        )

        return liquid_out, Q_released


class HeatExchanger:
    """
    Counter-flow heat exchanger.
    Preheats cold feed using hot outlet streams (permeate + concentrate).
    """

    def __init__(self, effectiveness: float = 0.90):
        """
        Args:
            effectiveness: Heat exchanger effectiveness (0-1)
        """
        self.effectiveness = effectiveness

    def calculate(self, cold_in: StreamState,
                  hot_streams: List[StreamState],
                  T_target: float) -> Tuple[StreamState, List[StreamState], float]:
        """
        Calculate heat exchanger outputs.

        Args:
            cold_in: Cold feed stream
            hot_streams: List of hot streams (permeate, concentrate)
            T_target: Target temperature for cold stream [°C]

        Returns:
            Tuple of (cold_out, hot_streams_out, Q_recovered [W])
        """
        # Total hot stream heat capacity rate
        m_hot_total = sum(s.mass_flow for s in hot_streams)
        T_hot_in_avg = sum(s.mass_flow * s.temperature for s in hot_streams) / m_hot_total

        # Heat capacity rates
        cp_cold = props.cp_liquid(cold_in.temperature, cold_in.salinity)
        C_cold = cold_in.mass_flow * cp_cold

        # Weighted average cp for hot streams
        cp_hot_avg = sum(
            s.mass_flow * props.cp_liquid(s.temperature, s.salinity)
            for s in hot_streams
        ) / m_hot_total
        C_hot = m_hot_total * cp_hot_avg

        C_min = min(C_cold, C_hot)
        C_max = max(C_cold, C_hot)

        # Maximum possible heat transfer
        Q_max = C_min * (T_hot_in_avg - cold_in.temperature)

        # Actual heat transfer (limited by effectiveness)
        Q_recovered = self.effectiveness * Q_max

        # Cold stream outlet temperature
        T_cold_out = cold_in.temperature + Q_recovered / C_cold

        # Hot stream outlet temperature (average)
        T_hot_out = T_hot_in_avg - Q_recovered / C_hot

        # Create output streams
        cold_out = StreamState(
            mass_flow=cold_in.mass_flow,
            temperature=T_cold_out,
            pressure=cold_in.pressure,
            salinity=cold_in.salinity,
            phase='liquid',
            enthalpy=props.cp_liquid(T_cold_out, cold_in.salinity) * T_cold_out
        )

        hot_streams_out = []
        for s in hot_streams:
            hot_out = StreamState(
                mass_flow=s.mass_flow,
                temperature=T_hot_out,
                pressure=s.pressure,
                salinity=s.salinity,
                phase='liquid',
                enthalpy=props.cp_liquid(T_hot_out, s.salinity) * T_hot_out
            )
            hot_streams_out.append(hot_out)

        return cold_out, hot_streams_out, Q_recovered
