"""
Core energy, carbon, and financial calculations.
"""

from typing import Dict, Any, List
from archetypes import get_archetype, get_hvac_efficiency, is_gas_heating
from climate import get_climate, get_montreal_rating

# ── Fuel/source conversion factors ────────────────────────────────────────────
_GAS_KWH_PER_M3 = 10.35          # kWh per m³ of natural gas (HHV)
_GAS_CO2_KG_PER_KWH = 0.1820    # kgCO2e/kWh (Scope 1, ECCC 2023)
_OIL_CO2_KG_PER_KWH = 0.2640
_SOURCE_FACTOR_GAS = 1.047       # site → source
_SOURCE_FACTOR_ELEC_HYDRO = 1.00
_SOURCE_FACTOR_ELEC_MIXED = 2.80  # national average non-hydro
_DISCOUNT_RATE = 0.05
_PROJECT_LIFE_YRS = 20


def _source_factor_elec(grid_intensity: float) -> float:
    """Blend source factor based on grid carbon intensity."""
    if grid_intensity < 0.05:
        return 1.00  # mostly hydro/nuclear
    elif grid_intensity < 0.20:
        return 1.80
    else:
        return 2.80


def _npv(annual_savings: float, capital_cost: float,
         rate: float = _DISCOUNT_RATE, life: int = _PROJECT_LIFE_YRS) -> float:
    if rate == 0:
        return annual_savings * life - capital_cost
    annuity = annual_savings * (1 - (1 + rate) ** -life) / rate
    return annuity - capital_cost


def _spp(annual_savings: float, capital_cost: float) -> float:
    if annual_savings <= 0:
        return float("inf")
    return capital_cost / annual_savings


def run_calculations(inp: Dict[str, Any]) -> Dict[str, Any]:
    postal_code = inp["postal_code"]
    building_type = inp["building_type"]
    area = inp["floor_area_m2"]
    year_built = inp["year_built"]
    heating_system = inp["heating_system"]
    cooling_system = inp["cooling_system"]
    lighting_type = inp.get("lighting_type", "")
    wwr = inp.get("window_to_wall_ratio", 0.30)
    renovation = (inp.get("renovation_status", "No") or "No").lower() == "yes"

    # ── Lookups ────────────────────────────────────────────────────────────────
    climate = get_climate(postal_code)
    arch = get_archetype(building_type, year_built, lighting_type)
    hvac = get_hvac_efficiency(heating_system, cooling_system)
    gas_heat = is_gas_heating(heating_system)

    # ── End-use energy intensities (kWh/m²·yr) ────────────────────────────────
    lighting_kWh_m2 = arch["lpd_w_m2"] * arch["operating_hours"] / 1000.0
    plug_kWh_m2 = arch["plug_density_w_m2"] * arch["operating_hours"] / 1000.0

    heat_demand_kWh_m2 = arch["heating_base_kWh_m2"] * climate["hdd_ratio"]
    cool_demand_kWh_m2 = arch["cooling_base_kWh_m2"] * climate["cdd_ratio"]

    # WWR adjustment: >0.4 adds ~5% heating per 0.1 increment above 0.4
    wwr_heat_penalty = max(0.0, (wwr - 0.30) * 0.10 * heat_demand_kWh_m2)
    heat_demand_kWh_m2 += wwr_heat_penalty

    # Renovation reduces envelope loads by 10%
    if renovation:
        heat_demand_kWh_m2 *= 0.90
        cool_demand_kWh_m2 *= 0.90

    # Convert demand to site energy (account for system efficiency)
    heat_site_kWh_m2 = heat_demand_kWh_m2 / hvac["heating_efficiency"]
    cool_site_kWh_m2 = (
        cool_demand_kWh_m2 / hvac["cooling_efficiency"]
        if hvac["cooling_efficiency"] > 0 else 0.0
    )

    dhw_kWh_m2 = arch["dhw_kWh_m2"]
    misc_kWh_m2 = arch["misc_kWh_m2"]

    # ── Site EUI ───────────────────────────────────────────────────────────────
    end_uses = {
        "Heating": round(heat_site_kWh_m2, 1),
        "Cooling": round(cool_site_kWh_m2, 1),
        "Lighting": round(lighting_kWh_m2, 1),
        "Plug Loads": round(plug_kWh_m2, 1),
        "Domestic Hot Water": round(dhw_kWh_m2, 1),
        "Miscellaneous": round(misc_kWh_m2, 1),
    }
    site_eui = sum(end_uses.values())

    # ── Source EUI ─────────────────────────────────────────────────────────────
    sf_elec = _source_factor_elec(climate["grid_kgco2_kwh"])

    if gas_heat:
        elec_kWh_m2 = lighting_kWh_m2 + plug_kWh_m2 + cool_site_kWh_m2 + misc_kWh_m2
        gas_kWh_m2 = heat_site_kWh_m2 + dhw_kWh_m2
    else:
        elec_kWh_m2 = (
            lighting_kWh_m2 + plug_kWh_m2 + cool_site_kWh_m2
            + misc_kWh_m2 + heat_site_kWh_m2
        )
        gas_kWh_m2 = dhw_kWh_m2 * 0.3  # residual gas DHW fallback if applicable

    source_eui = round(
        elec_kWh_m2 * sf_elec + gas_kWh_m2 * _SOURCE_FACTOR_GAS, 1
    )

    # ── Annual totals (kWh/yr) ─────────────────────────────────────────────────
    total_elec_kwh = elec_kWh_m2 * area
    total_gas_kwh = gas_kWh_m2 * area

    # ── GHG (tCO2e/yr) ────────────────────────────────────────────────────────
    scope1 = total_gas_kwh * _GAS_CO2_KG_PER_KWH / 1000.0   # gas combustion
    scope2 = total_elec_kwh * climate["grid_kgco2_kwh"] / 1000.0
    total_ghg = scope1 + scope2
    ghg_intensity = total_ghg / area * 1000  # kgCO2e/m²

    # ── Montréal benchmark rating ──────────────────────────────────────────────
    rating = get_montreal_rating(site_eui, building_type)

    # ── Energy Retrofit Measures ───────────────────────────────────────────────
    erms = _build_erms(
        arch, hvac, area, gas_heat, lighting_type, wwr,
        climate, total_gas_kwh, total_elec_kwh,
    )

    return {
        "climate": climate,
        "archetype": arch,
        "end_uses_kWh_m2": end_uses,
        "site_eui": round(site_eui, 1),
        "source_eui": source_eui,
        "annual_elec_kwh": round(total_elec_kwh),
        "annual_gas_kwh": round(total_gas_kwh),
        "scope1_tco2e": round(scope1, 1),
        "scope2_tco2e": round(scope2, 1),
        "total_ghg_tco2e": round(total_ghg, 1),
        "ghg_intensity_kgco2_m2": round(ghg_intensity, 1),
        "montreal_rating": rating,
        "erms": erms,
    }


def _build_erms(
    arch, hvac, area, gas_heat, lighting_type, wwr,
    climate, total_gas_kwh, total_elec_kwh
) -> List[Dict[str, Any]]:
    erms = []
    elec_price = climate["elec_price_kwh"]
    gas_price_gj = climate["gas_price_gj"]
    gas_price_kwh = gas_price_gj / 3600 * 1000 / 1000  # $/kWh thermal

    # 1. LED Lighting Upgrade ──────────────────────────────────────────────────
    lt = (lighting_type or "").lower()
    if "led" not in lt:
        base_lpd = arch["base_lpd_w_m2"]
        led_lpd = base_lpd * 0.60
        lpd_saving = base_lpd - led_lpd
        elec_saving_kwh = lpd_saving * arch["operating_hours"] / 1000 * area
        # Cooling interaction: reduced lighting heat gain lowers cooling load ~10%
        cool_co_saving_kwh = elec_saving_kwh * 0.10
        total_elec_saving = elec_saving_kwh + cool_co_saving_kwh
        annual_savings = total_elec_saving * elec_price
        capex = area * 18.0  # ~$18/m² installed
        erms.append(_erm_entry(
            name="LED Lighting Retrofit",
            description=(
                f"Replace existing {lighting_type or 'fluorescent/HID'} fixtures with "
                f"LED achieving {led_lpd:.1f} W/m² (vs. {base_lpd:.1f} W/m² baseline). "
                "Includes smart controls and occupancy sensors."
            ),
            elec_saving_kwh=round(total_elec_saving),
            gas_saving_kwh=0,
            annual_savings=annual_savings,
            capex=capex,
            ghg_reduction=(total_elec_saving * climate["grid_kgco2_kwh"] / 1000),
            climate=climate,
        ))

    # 2. BAS / Scheduling Optimisation ────────────────────────────────────────
    bas_elec_saving = total_elec_kwh * 0.08
    bas_gas_saving = total_gas_kwh * 0.10
    bas_savings = bas_elec_saving * elec_price + bas_gas_saving * gas_price_kwh
    bas_capex = area * 12.0  # ~$12/m²
    erms.append(_erm_entry(
        name="Building Automation System (BAS) Optimisation",
        description=(
            "Deploy or upgrade a BAS to enable demand-controlled ventilation, "
            "optimal start/stop scheduling, and fault detection diagnostics. "
            "Estimated 8% electricity and 10% gas reduction."
        ),
        elec_saving_kwh=round(bas_elec_saving),
        gas_saving_kwh=round(bas_gas_saving),
        annual_savings=bas_savings,
        capex=bas_capex,
        ghg_reduction=(
            bas_elec_saving * climate["grid_kgco2_kwh"] / 1000
            + bas_gas_saving * _GAS_CO2_KG_PER_KWH / 1000
        ),
        climate=climate,
    ))

    # 3. Heat Pump Electrification (only if gas heating) ──────────────────────
    if gas_heat:
        hp_cop = 3.0
        heat_demand_kwh = total_gas_kwh * hvac["heating_efficiency"]  # back to demand
        hp_elec_needed = heat_demand_kwh / hp_cop
        gas_cost_saved = total_gas_kwh * gas_price_kwh
        elec_added_cost = hp_elec_needed * elec_price
        net_savings = gas_cost_saved - elec_added_cost
        hp_capex = area * 120.0  # ~$120/m² for full HVAC replacement
        ghg_red = (
            total_gas_kwh * _GAS_CO2_KG_PER_KWH / 1000
            - hp_elec_needed * climate["grid_kgco2_kwh"] / 1000
        )
        erms.append(_erm_entry(
            name="Heat Pump Electrification",
            description=(
                f"Replace {arch.get('building_type_key','') or 'gas'} heating with air-source "
                f"heat pump (COP {hp_cop}). Eliminates Scope 1 combustion emissions. "
                "Requires electrical service upgrade assessment."
            ),
            elec_saving_kwh=round(-hp_elec_needed),   # negative = added consumption
            gas_saving_kwh=round(total_gas_kwh),
            annual_savings=net_savings,
            capex=hp_capex,
            ghg_reduction=max(ghg_red, 0),
            climate=climate,
            note="Net electricity consumption increases; carbon benefit is Scope 1 elimination.",
        ))

    # 4. Building Envelope / Window Upgrade ───────────────────────────────────
    if wwr >= 0.35:
        envelope_heat_saving = total_gas_kwh * 0.12  # 12% heating reduction
        envelope_cool_saving = total_elec_kwh * 0.05
        env_savings = envelope_heat_saving * gas_price_kwh + envelope_cool_saving * elec_price
        env_capex = area * wwr * 350.0  # window area × ~$350/m²
        erms.append(_erm_entry(
            name="High-Performance Glazing Upgrade",
            description=(
                f"Replace existing windows (WWR {wwr:.0%}) with triple-pane low-e glazing "
                "(U-value ≤ 1.0 W/m²·K, SHGC 0.25). Reduces heating loss and solar gain."
            ),
            elec_saving_kwh=round(envelope_cool_saving),
            gas_saving_kwh=round(envelope_heat_saving),
            annual_savings=env_savings,
            capex=env_capex,
            ghg_reduction=(
                envelope_heat_saving * _GAS_CO2_KG_PER_KWH / 1000
                + envelope_cool_saving * climate["grid_kgco2_kwh"] / 1000
            ),
            climate=climate,
        ))

    # 5. Variable Frequency Drives (VFDs) on fans & pumps ────────────────────
    vfd_saving_kwh = total_elec_kwh * 0.06
    vfd_savings = vfd_saving_kwh * elec_price
    vfd_capex = area * 8.0
    erms.append(_erm_entry(
        name="VFDs on HVAC Fans & Pumps",
        description=(
            "Install variable frequency drives on all AHU supply/return fans and "
            "chilled/hot water pumps. Reduces motor energy by 20–40% during part-load. "
            "Net building impact ~6% electricity reduction."
        ),
        elec_saving_kwh=round(vfd_saving_kwh),
        gas_saving_kwh=0,
        annual_savings=vfd_savings,
        capex=vfd_capex,
        ghg_reduction=vfd_saving_kwh * climate["grid_kgco2_kwh"] / 1000,
        climate=climate,
    ))

    return erms


def _erm_entry(
    name, description, elec_saving_kwh, gas_saving_kwh,
    annual_savings, capex, ghg_reduction, climate, note=""
) -> Dict[str, Any]:
    spp = _spp(annual_savings, capex)
    npv = _npv(annual_savings, capex)
    return {
        "name": name,
        "description": description,
        "elec_saving_kwh_yr": elec_saving_kwh,
        "gas_saving_kwh_yr": gas_saving_kwh,
        "annual_savings_cad": round(annual_savings, 0),
        "capital_cost_cad": round(capex, 0),
        "simple_payback_yrs": round(spp, 1) if spp != float("inf") else "N/A",
        "npv_cad": round(npv, 0),
        "ghg_reduction_tco2e_yr": round(ghg_reduction, 2),
        "note": note,
    }
