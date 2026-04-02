"""
Archetype-based default values for building types and vintages.
Sources: NECB 2015, CBECS, NRCan Commercial Building Energy Benchmarking.
"""

from typing import Dict, Any


# Vintage breakpoints
def _vintage_key(year_built: int) -> str:
    if year_built < 1980:
        return "pre_1980"
    elif year_built < 2000:
        return "1980_1999"
    elif year_built < 2015:
        return "2000_2014"
    else:
        return "post_2015"


# ── Lighting power density (W/m²) ─────────────────────────────────────────────
_LPD_BY_TYPE: Dict[str, float] = {
    "Office": 11.0,
    "Hospital": 14.0,
    "School": 12.0,
    "Retail": 16.0,
    "Warehouse": 7.0,
    "Hotel": 10.0,
    "Restaurant": 15.0,
    "Residential": 6.0,
    "Default": 11.0,
}

_LPD_VINTAGE_FACTOR: Dict[str, float] = {
    "pre_1980": 1.30,
    "1980_1999": 1.15,
    "2000_2014": 1.00,
    "post_2015": 0.80,
}

_LED_LPD_FACTOR = 0.60  # LED vs baseline fluorescent/HID

# ── Plug / equipment load density (W/m²) ──────────────────────────────────────
_PLUG_BY_TYPE: Dict[str, float] = {
    "Office": 14.0,
    "Hospital": 20.0,
    "School": 8.0,
    "Retail": 6.0,
    "Warehouse": 3.0,
    "Hotel": 10.0,
    "Restaurant": 35.0,
    "Residential": 5.0,
    "Default": 12.0,
}

# ── Operating hours (hrs/yr) ───────────────────────────────────────────────────
_HOURS_BY_TYPE: Dict[str, float] = {
    "Office": 2730,
    "Hospital": 8760,
    "School": 2000,
    "Retail": 3640,
    "Warehouse": 2500,
    "Hotel": 6000,
    "Restaurant": 4200,
    "Residential": 8760,
    "Default": 2730,
}

# ── HVAC efficiency defaults ───────────────────────────────────────────────────
# heating_efficiency: dimensionless (AFUE or COP equivalent)
_HEATING_EFF: Dict[str, float] = {
    "Natural Gas Boiler": 0.82,
    "Natural Gas Furnace": 0.80,
    "Electric Baseboard": 1.00,
    "Heat Pump": 3.00,
    "District Heating": 0.90,
    "Oil Boiler": 0.78,
    "Default": 0.80,
}

_COOLING_EFF: Dict[str, float] = {   # COP
    "Central AC": 3.0,
    "Split AC": 3.2,
    "Chiller": 4.5,
    "No Cooling": 0.0,
    "Default": 3.0,
}

# ── Normalised heating/cooling energy (kWh/m²·yr) ────────────────────────────
# These are adjusted later by climate HDD/CDD ratios vs a Montreal reference.
_HEATING_BASE_KWH_M2: Dict[str, float] = {
    "Office": 60.0,
    "Hospital": 80.0,
    "School": 55.0,
    "Retail": 50.0,
    "Warehouse": 40.0,
    "Hotel": 65.0,
    "Restaurant": 45.0,
    "Residential": 70.0,
    "Default": 60.0,
}

_COOLING_BASE_KWH_M2: Dict[str, float] = {
    "Office": 15.0,
    "Hospital": 25.0,
    "School": 8.0,
    "Retail": 20.0,
    "Warehouse": 5.0,
    "Hotel": 20.0,
    "Restaurant": 18.0,
    "Residential": 12.0,
    "Default": 15.0,
}

_VINTAGE_ENVELOPE_FACTOR: Dict[str, float] = {
    "pre_1980": 1.40,
    "1980_1999": 1.20,
    "2000_2014": 1.00,
    "post_2015": 0.80,
}

# ── Domestic hot water (kWh/m²·yr) ────────────────────────────────────────────
_DHW_BY_TYPE: Dict[str, float] = {
    "Office": 5.0,
    "Hospital": 30.0,
    "School": 6.0,
    "Retail": 3.0,
    "Warehouse": 2.0,
    "Hotel": 40.0,
    "Restaurant": 35.0,
    "Residential": 25.0,
    "Default": 5.0,
}

# ── Miscellaneous (elevators, IT, etc.) (kWh/m²·yr) ──────────────────────────
_MISC_BY_TYPE: Dict[str, float] = {
    "Office": 8.0,
    "Hospital": 15.0,
    "School": 5.0,
    "Retail": 5.0,
    "Warehouse": 3.0,
    "Hotel": 8.0,
    "Restaurant": 6.0,
    "Residential": 4.0,
    "Default": 8.0,
}


def get_archetype(building_type: str, year_built: int, lighting_type: str) -> Dict[str, Any]:
    bt = building_type.strip().title()
    vk = _vintage_key(year_built)

    # Determine effective LPD based on lighting type provided
    base_lpd = _LPD_BY_TYPE.get(bt, _LPD_BY_TYPE["Default"])
    vintage_factor = _LPD_VINTAGE_FACTOR[vk]
    base_lpd *= vintage_factor

    lt = (lighting_type or "").lower()
    if "led" in lt:
        effective_lpd = base_lpd * _LED_LPD_FACTOR
    elif "fluorescent" in lt or "t8" in lt or "t12" in lt:
        effective_lpd = base_lpd  # baseline
    elif "hid" in lt or "metal halide" in lt or "hps" in lt:
        effective_lpd = base_lpd * 1.10
    else:
        effective_lpd = base_lpd  # unknown → assume fluorescent vintage

    hours = _HOURS_BY_TYPE.get(bt, _HOURS_BY_TYPE["Default"])
    plug_density = _PLUG_BY_TYPE.get(bt, _PLUG_BY_TYPE["Default"])
    envelope_factor = _VINTAGE_ENVELOPE_FACTOR[vk]

    return {
        "building_type_key": bt,
        "vintage_key": vk,
        "lpd_w_m2": effective_lpd,
        "base_lpd_w_m2": base_lpd,
        "plug_density_w_m2": plug_density,
        "operating_hours": hours,
        "envelope_factor": envelope_factor,
        "heating_base_kWh_m2": _HEATING_BASE_KWH_M2.get(bt, _HEATING_BASE_KWH_M2["Default"]) * envelope_factor,
        "cooling_base_kWh_m2": _COOLING_BASE_KWH_M2.get(bt, _COOLING_BASE_KWH_M2["Default"]) * envelope_factor,
        "dhw_kWh_m2": _DHW_BY_TYPE.get(bt, _DHW_BY_TYPE["Default"]),
        "misc_kWh_m2": _MISC_BY_TYPE.get(bt, _MISC_BY_TYPE["Default"]),
    }


def get_hvac_efficiency(heating_system: str, cooling_system: str) -> Dict[str, float]:
    hs = heating_system.strip().title()
    cs = cooling_system.strip().title()

    heat_eff = next(
        (v for k, v in _HEATING_EFF.items() if k.lower() in hs.lower()),
        _HEATING_EFF["Default"],
    )
    cool_eff = next(
        (v for k, v in _COOLING_EFF.items() if k.lower() in cs.lower()),
        _COOLING_EFF["Default"],
    )
    return {"heating_efficiency": heat_eff, "cooling_efficiency": cool_eff}


def is_gas_heating(heating_system: str) -> bool:
    gas_keywords = ["gas", "boiler", "furnace", "oil"]
    return any(k in heating_system.lower() for k in gas_keywords)


def is_electric_heating(heating_system: str) -> bool:
    return any(k in heating_system.lower() for k in ["electric", "baseboard", "heat pump", "resistance"])
