"""
Climate zone and grid carbon intensity data keyed by Canadian postal FSA prefix.
HDD/CDD base 18°C. Grid intensity in kgCO2e/kWh (2023 NIR data).
Energy prices: electricity ¢/kWh, natural gas $/GJ.
"""

from typing import Dict, Any

# Reference climate (Montreal, FSA H): HDD=4200, CDD=300
_REFERENCE_HDD = 4200
_REFERENCE_CDD = 300

# ── Data by first letter of postal code (province proxy) ──────────────────────
_CLIMATE_TABLE: Dict[str, Dict[str, Any]] = {
    # Quebec
    "H": {"city": "Montréal", "province": "QC", "hdd": 4200, "cdd": 300,
          "grid_kgco2_kwh": 0.0015, "elec_price_kwh": 0.074, "gas_price_gj": 8.5,
          "climate_zone": "Zone 6"},
    "G": {"city": "Québec City", "province": "QC", "hdd": 4900, "cdd": 150,
          "grid_kgco2_kwh": 0.0015, "elec_price_kwh": 0.074, "gas_price_gj": 8.5,
          "climate_zone": "Zone 7A"},
    "J": {"city": "Sherbrooke", "province": "QC", "hdd": 4400, "cdd": 220,
          "grid_kgco2_kwh": 0.0015, "elec_price_kwh": 0.074, "gas_price_gj": 8.5,
          "climate_zone": "Zone 6"},
    # Ontario
    "M": {"city": "Toronto", "province": "ON", "hdd": 3520, "cdd": 380,
          "grid_kgco2_kwh": 0.030, "elec_price_kwh": 0.115, "gas_price_gj": 9.2,
          "climate_zone": "Zone 5"},
    "L": {"city": "Hamilton/Brampton", "province": "ON", "hdd": 3600, "cdd": 350,
          "grid_kgco2_kwh": 0.030, "elec_price_kwh": 0.115, "gas_price_gj": 9.2,
          "climate_zone": "Zone 5"},
    "K": {"city": "Ottawa", "province": "ON", "hdd": 4400, "cdd": 280,
          "grid_kgco2_kwh": 0.030, "elec_price_kwh": 0.115, "gas_price_gj": 9.0,
          "climate_zone": "Zone 6"},
    "N": {"city": "London", "province": "ON", "hdd": 3700, "cdd": 330,
          "grid_kgco2_kwh": 0.030, "elec_price_kwh": 0.115, "gas_price_gj": 9.0,
          "climate_zone": "Zone 5"},
    "P": {"city": "Sudbury/Thunder Bay", "province": "ON", "hdd": 5200, "cdd": 180,
          "grid_kgco2_kwh": 0.030, "elec_price_kwh": 0.115, "gas_price_gj": 9.5,
          "climate_zone": "Zone 7A"},
    # British Columbia
    "V": {"city": "Vancouver", "province": "BC", "hdd": 2800, "cdd": 100,
          "grid_kgco2_kwh": 0.011, "elec_price_kwh": 0.091, "gas_price_gj": 7.5,
          "climate_zone": "Zone 4"},
    # Alberta
    "T": {"city": "Calgary/Edmonton", "province": "AB", "hdd": 5000, "cdd": 130,
          "grid_kgco2_kwh": 0.540, "elec_price_kwh": 0.130, "gas_price_gj": 4.5,
          "climate_zone": "Zone 7A"},
    # Saskatchewan
    "S": {"city": "Saskatoon/Regina", "province": "SK", "hdd": 5400, "cdd": 170,
          "grid_kgco2_kwh": 0.670, "elec_price_kwh": 0.148, "gas_price_gj": 5.0,
          "climate_zone": "Zone 7A"},
    # Manitoba
    "R": {"city": "Winnipeg", "province": "MB", "hdd": 5700, "cdd": 220,
          "grid_kgco2_kwh": 0.002, "elec_price_kwh": 0.094, "gas_price_gj": 6.5,
          "climate_zone": "Zone 7B"},
    # Nova Scotia
    "B": {"city": "Halifax", "province": "NS", "hdd": 4000, "cdd": 160,
          "grid_kgco2_kwh": 0.670, "elec_price_kwh": 0.171, "gas_price_gj": 14.0,
          "climate_zone": "Zone 6"},
    # New Brunswick
    "E": {"city": "Fredericton/Moncton", "province": "NB", "hdd": 4300, "cdd": 200,
          "grid_kgco2_kwh": 0.290, "elec_price_kwh": 0.108, "gas_price_gj": 11.0,
          "climate_zone": "Zone 6"},
    # Newfoundland
    "A": {"city": "St. John's", "province": "NL", "hdd": 4600, "cdd": 60,
          "grid_kgco2_kwh": 0.026, "elec_price_kwh": 0.132, "gas_price_gj": 15.0,
          "climate_zone": "Zone 6"},
    # Prince Edward Island
    "C": {"city": "Charlottetown", "province": "PE", "hdd": 4200, "cdd": 180,
          "grid_kgco2_kwh": 0.320, "elec_price_kwh": 0.175, "gas_price_gj": 13.0,
          "climate_zone": "Zone 6"},
}

_DEFAULT_CLIMATE: Dict[str, Any] = {
    "city": "Unknown", "province": "??", "hdd": 4200, "cdd": 300,
    "grid_kgco2_kwh": 0.200, "elec_price_kwh": 0.110, "gas_price_gj": 9.0,
    "climate_zone": "Zone 6",
}


def get_climate(postal_code: str) -> Dict[str, Any]:
    prefix = postal_code[0].upper()
    data = _CLIMATE_TABLE.get(prefix, _DEFAULT_CLIMATE).copy()
    data["hdd_ratio"] = data["hdd"] / _REFERENCE_HDD
    data["cdd_ratio"] = data["cdd"] / _REFERENCE_CDD if _REFERENCE_CDD > 0 else 1.0
    return data


# ── Montreal AAA–F benchmarking scale (EUI Site kWh/m²·yr) ───────────────────
_MTL_BENCHMARK_OFFICE = {
    "AAA": (0, 100),
    "AA":  (100, 140),
    "A":   (140, 180),
    "B":   (180, 230),
    "C":   (230, 290),
    "D":   (290, 360),
    "E":   (360, 450),
    "F":   (450, 99999),
}


def get_montreal_rating(eui_site: float, building_type: str) -> str:
    """Return AAA–F rating based on Montréal benchmarking thresholds (office proxy)."""
    for grade, (low, high) in _MTL_BENCHMARK_OFFICE.items():
        if low <= eui_site < high:
            return grade
    return "F"
