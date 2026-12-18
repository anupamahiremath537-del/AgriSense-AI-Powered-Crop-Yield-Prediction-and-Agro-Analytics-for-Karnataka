"""Generate SYNTHETIC Karnataka demo data (2000-2025) into data/synthetic/.
All numbers are artificial placeholders for development, NOT real statistics.
Run: python -m src.generate_data"""
import numpy as np, pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
OUT = Path(__file__).resolve().parent.parent / "data" / "synthetic"
OUT.mkdir(parents=True, exist_ok=True)
YEARS = range(2000, 2026)
LAB = lambda y: f"{y}-{str(y + 1)[-2:]}"

# district: (zone, approx lat, approx lon)
D = {"Bagalkot": ("north", 16.18, 75.70), "Ballari": ("north", 15.14, 76.92), "Belagavi": ("north", 15.85, 74.50),
     "Bengaluru Rural": ("south", 13.23, 77.40), "Bengaluru Urban": ("south", 12.97, 77.59), "Bidar": ("north", 17.91, 77.52),
     "Chamarajanagar": ("south", 11.93, 76.94), "Chikkaballapur": ("south", 13.43, 77.73), "Chikkamagaluru": ("malnad", 13.32, 75.77),
     "Chitradurga": ("south", 14.23, 76.40), "Dakshina Kannada": ("coastal", 12.87, 74.88), "Davanagere": ("south", 14.46, 75.92),
     "Dharwad": ("north", 15.46, 75.01), "Gadag": ("north", 15.43, 75.63), "Hassan": ("malnad", 13.00, 76.10),
     "Haveri": ("north", 14.79, 75.40), "Kalaburagi": ("north", 17.33, 76.83), "Kodagu": ("malnad", 12.42, 75.74),
     "Kolar": ("south", 13.14, 78.13), "Koppal": ("north", 15.35, 76.15), "Mandya": ("south", 12.52, 76.90),
     "Mysuru": ("south", 12.30, 76.64), "Raichur": ("north", 16.21, 77.36), "Ramanagara": ("south", 12.72, 77.28),
     "Shivamogga": ("malnad", 13.93, 75.57), "Tumakuru": ("south", 13.34, 77.10), "Udupi": ("coastal", 13.34, 74.74),
     "Uttara Kannada": ("coastal", 14.80, 74.13), "Vijayanagara": ("north", 15.27, 76.39), "Vijayapura": ("north", 16.83, 75.71),
     "Yadgir": ("north", 16.77, 77.14)}
ZONE = {"coastal": (3300, 26.5), "malnad": (1700, 23.5), "south": (850, 25.0), "north": (650, 27.5)}  # rain mm, temp C
# crop: season, base yield t/ha, rain sensitivity, price Rs/qtl (2010), MSP Rs/qtl (2010, 0=none), base area ha
C = {"Paddy": ("Kharif", 3.4, .10, 1100, 1000, 40000), "Ragi": ("Kharif", 2.0, .25, 1300, 965, 30000),
     "Jowar": ("Rabi", 1.2, .20, 1200, 980, 35000), "Maize": ("Kharif", 4.0, .15, 900, 880, 30000),
     "Redgram": ("Kharif", .8, .20, 3200, 3000, 30000), "Bengalgram": ("Rabi", .9, .15, 2600, 1760, 25000),
     "Groundnut": ("Kharif", 1.1, .25, 2800, 2300, 20000), "Sunflower": ("Rabi", .9, .20, 2600, 2350, 15000),
     "Cotton": ("Kharif", 1.6, .15, 3000, 2500, 18000), "Sugarcane": ("Whole Year", 82, .12, 170, 139, 12000),
     "Arecanut": ("Whole Year", 1.6, .10, 25000, 0, 8000), "Coffee": ("Whole Year", 1.0, .12, 9000, 0, 10000),
     "Cashew": ("Whole Year", .8, .08, 6000, 0, 6000), "Tomato": ("Kharif", 22, .15, 800, 0, 3000)}
ZC = {"coastal": ["Paddy", "Arecanut", "Cashew"], "malnad": ["Paddy", "Maize", "Arecanut", "Coffee"],
      "south": ["Ragi", "Paddy", "Maize", "Sugarcane", "Groundnut", "Redgram", "Tomato"],
      "north": ["Jowar", "Cotton", "Redgram", "Bengalgram", "Groundnut", "Sunflower", "Maize", "Paddy", "Sugarcane"]}
OK = {"Coffee": {"Chikkamagaluru", "Kodagu", "Hassan"},
      "Sugarcane": {"Belagavi", "Bagalkot", "Vijayapura", "Mandya", "Mysuru", "Chamarajanagar"},
      "Paddy": {d for d, v in D.items() if v[0] != "north"} | {"Raichur", "Koppal", "Ballari", "Vijayanagara"}}
YF = {2002: .7, 2003: .75, 2012: .78, 2016: .8, 2023: .76, 2005: 1.2, 2018: 1.25, 2019: 1.2, 2022: 1.18}  # illustrative
W = {"coastal": [.2, .2, .5, 1.5, 6, 25, 28, 20, 10, 6, 2, .5], "malnad": [.3, .3, .7, 2, 7, 20, 22, 17, 9, 7, 3, .7],
     "south": [.5, .5, 1.5, 5, 9, 7, 7, 9, 15, 14, 6, 1.5], "north": [.3, .3, 1, 3, 6, 12, 14, 14, 18, 10, 3, .5]}

size = {d: rng.lognormal(0, .35) for d in D}
fac = {(d, c): rng.uniform(.8, 1.2) for d in D for c in C}
share = {(d, c): rng.uniform(.5, 1.5) for d in D for c in C}

pd.DataFrame([(d, v[0], v[1], v[2]) for d, v in D.items()], columns=["district", "zone", "lat", "lon"]).to_csv(OUT / "districts.csv", index=False)

rain, temp, rows, land = [], [], [], []
for d, (z, la, lo) in D.items():
    zr, zt = ZONE[z]
    w = np.array(W[z], float)
    for y in YEARS:
        annual = zr * YF.get(y, 1) * rng.lognormal(0, .12)
        m = w * rng.lognormal(0, .3, 12); m = m / m.sum() * annual
        for i in range(12):
            rain.append((d, y, i + 1, round(m[i], 1)))
            t = zt + 3.5 * np.sin(2 * np.pi * (i - 2) / 12) + .025 * (y - 2000) + rng.normal(0, .4)
            temp.append((d, y, i + 1, round(t, 2)))
        anom = annual / zr - 1
        for c in ZC[z]:
            if c in OK and d not in OK[c]: continue
            s, by, sens, _, _, ba = C[c]
            yld = by * fac[d, c] * (1 + .012 * (y - 2000)) * (1 + sens * anom * 2) * rng.lognormal(0, .06)
            area = ba * size[d] * share[d, c] * (1 + .004 * (y - 2000)) * rng.lognormal(0, .08)
            rows.append((LAB(y), y, d, c, s, round(area, 1), round(area * yld, 1), round(yld, 3), "SYNTHETIC"))
        geo = 300000 * size[d]
        ns = geo * .55 * (1 + rng.normal(0, .01))
        ip = {"coastal": .25, "malnad": .2, "south": .3, "north": .22}[z] + .003 * (y - 2000) + rng.normal(0, .01)
        land.append((LAB(y), y, d, round(geo), round(ns), round(ns * ip), round(ip * 100, 1)))

pd.DataFrame(rows, columns=["year_label", "start_year", "district", "crop", "season", "area_ha", "production_t", "yield_t_per_ha", "source"]).to_csv(OUT / "crop_production.csv", index=False)
pd.DataFrame(rain, columns=["district", "start_year", "month", "rainfall_mm"]).to_csv(OUT / "rainfall_monthly.csv", index=False)
pd.DataFrame(temp, columns=["district", "start_year", "month", "avg_temp_c"]).to_csv(OUT / "temperature_monthly.csv", index=False)
pd.DataFrame(land, columns=["year_label", "start_year", "district", "geographical_area_ha", "net_sown_ha", "irrigated_ha", "irrigation_pct"]).to_csv(OUT / "land_use.csv", index=False)

ST = {"coastal": ("Lateritic / Coastal alluvial", 5.5, 1.1), "malnad": ("Red lateritic", 5.8, 1.3),
      "south": ("Red loamy", 6.3, .6), "north": ("Black cotton", 7.6, .55)}
soil = [(d, ST[v[0]][0], round(ST[v[0]][1] + rng.normal(0, .25), 2), round(max(.2, ST[v[0]][2] + rng.normal(0, .1)), 2),
         round(rng.normal(240, 40)), round(rng.normal(22, 6)), round(rng.normal(220, 50))) for d, v in D.items()]
pd.DataFrame(soil, columns=["district", "soil_type", "ph", "organic_carbon_pct", "nitrogen_kg_ha", "phosphorus_kg_ha", "potassium_kg_ha"]).to_csv(OUT / "soil_profile.csv", index=False)

price = [(y, m, c, round(v[3] * 1.065 ** (y - 2010) * (1 + .08 * np.sin(2 * np.pi * (m - 3) / 12)) * rng.lognormal(0, .05)))
         for c, v in C.items() for y in range(2010, 2026) for m in range(1, 13)]
pd.DataFrame(price, columns=["start_year", "month", "crop", "modal_price_rs_qtl"]).to_csv(OUT / "mandi_prices.csv", index=False)
pd.DataFrame([(y, c, round(v[4] * 1.07 ** (y - 2010), -1)) for c, v in C.items() if v[4] for y in range(2010, 2026)],
             columns=["start_year", "crop", "msp_rs_qtl"]).to_csv(OUT / "msp.csv", index=False)
print("Synthetic data written to", OUT, "| crop rows:", len(rows))
