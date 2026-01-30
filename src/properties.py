"""
Thermodynamic properties for water/steam.
Uses CoolProp if available, otherwise falls back to approximation formulas.
"""

import math

try:
    import CoolProp.CoolProp as CP
    COOLPROP_AVAILABLE = True
except ImportError:
    COOLPROP_AVAILABLE = False
    print("Warning: CoolProp not available, using approximation formulas")


def p_sat(T_celsius: float) -> float:
    """
    Saturation pressure [Pa] at given temperature [°C].
    """
    if COOLPROP_AVAILABLE:
        T_kelvin = T_celsius + 273.15
        return CP.PropsSI('P', 'T', T_kelvin, 'Q', 0, 'Water')
    else:
        # Antoine equation approximation for water (valid ~1-100°C)
        # log10(p_mmHg) = A - B/(C + T)
        A, B, C = 8.07131, 1730.63, 233.426
        p_mmHg = 10 ** (A - B / (C + T_celsius))
        return p_mmHg * 133.322  # Convert mmHg to Pa


def T_sat(p_pascal: float) -> float:
    """
    Saturation temperature [°C] at given pressure [Pa].
    """
    if COOLPROP_AVAILABLE:
        T_kelvin = CP.PropsSI('T', 'P', p_pascal, 'Q', 0, 'Water')
        return T_kelvin - 273.15
    else:
        # Inverse Antoine equation
        A, B, C = 8.07131, 1730.63, 233.426
        p_mmHg = p_pascal / 133.322
        T = B / (A - math.log10(p_mmHg)) - C
        return T


def h_fg(T_celsius: float) -> float:
    """
    Latent heat of vaporization [J/kg] at given temperature [°C].
    """
    if COOLPROP_AVAILABLE:
        T_kelvin = T_celsius + 273.15
        h_vapor = CP.PropsSI('H', 'T', T_kelvin, 'Q', 1, 'Water')
        h_liquid = CP.PropsSI('H', 'T', T_kelvin, 'Q', 0, 'Water')
        return h_vapor - h_liquid
    else:
        # Watson correlation approximation
        T_c = 647.1  # Critical temperature [K]
        T_kelvin = T_celsius + 273.15
        h_fg_ref = 2256e3  # J/kg at 100°C
        T_ref = 373.15
        n = 0.38
        return h_fg_ref * ((T_c - T_kelvin) / (T_c - T_ref)) ** n


def h_liquid_sat(T_celsius: float) -> float:
    """
    Enthalpy of saturated liquid [J/kg] at given temperature [°C].
    """
    if COOLPROP_AVAILABLE:
        T_kelvin = T_celsius + 273.15
        return CP.PropsSI('H', 'T', T_kelvin, 'Q', 0, 'Water')
    else:
        # Approximation: h_l ≈ cp * (T - T_ref)
        cp = 4186  # J/(kg·K)
        T_ref = 0  # Reference at 0°C
        return cp * (T_celsius - T_ref)


def h_vapor_sat(T_celsius: float) -> float:
    """
    Enthalpy of saturated vapor [J/kg] at given temperature [°C].
    """
    if COOLPROP_AVAILABLE:
        T_kelvin = T_celsius + 273.15
        return CP.PropsSI('H', 'T', T_kelvin, 'Q', 1, 'Water')
    else:
        return h_liquid_sat(T_celsius) + h_fg(T_celsius)


def s_vapor_sat(T_celsius: float) -> float:
    """
    Entropy of saturated vapor [J/(kg·K)] at given temperature [°C].
    """
    if COOLPROP_AVAILABLE:
        T_kelvin = T_celsius + 273.15
        return CP.PropsSI('S', 'T', T_kelvin, 'Q', 1, 'Water')
    else:
        # Approximation using Clausius-Clapeyron relation
        T_kelvin = T_celsius + 273.15
        # s_g ≈ s_fg + s_f, where s_fg = h_fg/T
        s_fg = h_fg(T_celsius) / T_kelvin
        # s_f approximation
        cp = 4186
        T_ref = 273.15
        s_f = cp * math.log(T_kelvin / T_ref)
        return s_f + s_fg


def h_vapor_ps(p_pascal: float, s_j_kgK: float) -> float:
    """
    Enthalpy of vapor [J/kg] at given pressure and entropy.
    Used for isentropic compression calculation.
    """
    if COOLPROP_AVAILABLE:
        return CP.PropsSI('H', 'P', p_pascal, 'S', s_j_kgK, 'Water')
    else:
        # Approximation for superheated steam
        # Assume ideal gas behavior: h = h_sat + cp_vapor * (T - T_sat)
        T_sat_celsius = T_sat(p_pascal)
        T_sat_kelvin = T_sat_celsius + 273.15
        h_sat = h_vapor_sat(T_sat_celsius)
        s_sat = s_vapor_sat(T_sat_celsius)

        # For isentropic process in ideal gas: T2/T1 = (p2/p1)^((gamma-1)/gamma)
        # cp_vapor ≈ 2000 J/(kg·K) for steam
        cp_vapor = 2000

        # Delta s = cp * ln(T2/T1) for ideal gas at constant pressure
        # s = s_sat means T = T_sat if at saturation
        # For superheated: s - s_sat = cp * ln(T/T_sat)
        delta_s = s_j_kgK - s_sat
        if delta_s > 0:
            T_ratio = math.exp(delta_s / cp_vapor)
            T_kelvin = T_sat_kelvin * T_ratio
            delta_h = cp_vapor * (T_kelvin - T_sat_kelvin)
            return h_sat + delta_h
        else:
            return h_sat


def cp_liquid(T_celsius: float, salinity_g_L: float = 0) -> float:
    """
    Specific heat capacity of liquid water/brine [J/(kg·K)].
    """
    # Base value for pure water
    cp_water = 4186  # J/(kg·K)

    # Correction for salinity (approximate)
    # cp decreases ~0.5% per 10 g/L salinity
    salinity_factor = 1 - 0.0005 * salinity_g_L

    return cp_water * salinity_factor


def rho_liquid(T_celsius: float, salinity_g_L: float = 0) -> float:
    """
    Density of liquid water/brine [kg/m³].
    """
    # Base density of pure water (approximate, valid ~20-80°C)
    rho_water = 1000 - 0.3 * (T_celsius - 20)  # kg/m³

    # Correction for salinity
    # Density increases ~0.7 kg/m³ per g/L salinity
    rho = rho_water + 0.7 * salinity_g_L

    return rho
