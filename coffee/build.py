"""Rebuild the coffee map's data. Needs Python 3.8 or later and nothing else.

    python build.py              rebuild from the small source files in data/
    python build.py --download   fetch the original sources first (about 300 MB)

Reads data/, writes routes.js, world.js and coffee-routes-2024.csv.
See README.md for what each source is and the choices made here.
"""
import argparse
import csv
import io
import json
import math
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
YEAR = 2024
RELEASE = "202601"
BACI = f"https://www.cepii.fr/DATA_DOWNLOAD/baci/data/BACI_HS22_V{RELEASE}.zip"
HARVEST = ("https://ourworldindata.org/grapher/coffee-bean-production.csv"
           "?v=1&csvType=full&useColumnShortNames=false")
SHAPES = "https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json"

TRADE_CSV = DATA / f"baci-coffee-{YEAR}.csv"
COUNTRIES_CSV = DATA / "baci-countries.csv"
HARVEST_CSV = DATA / f"fao-harvest-{YEAR}.csv"
SHAPES_JSON = DATA / "countries-50m.json"

UNROASTED = {"090111", "090112"}  # not decaf, decaf
ROASTED = {"090121", "090122"}    # not decaf, decaf
# 090190 (husks, skins and coffee substitutes) goes in the third column.

# A growing country's harvest could supply at least this share of its exports.
GROWER_SHARE = 0.5

# BACI uses its own codes for a few countries. The map shapes use ISO codes.
SHAPE_ID = {842: 840, 251: 250, 699: 356, 757: 756, 579: 578, 490: 158}
TAIWAN = 490  # BACI calls it "Other Asia, nes"

# Places with no shape of their own on the map: longitude, latitude.
PLACED_BY_HAND = {
    162: (105.65, -10.49),  # Christmas Island
    166: (96.83, -12.17),   # Cocos Islands
    292: (-5.35, 36.14),    # Gibraltar
    535: (-68.27, 12.18),   # Bonaire
    798: (179.2, -8.52),    # Tuvalu
}

NAMES = {
    "USA": "United States",
    "Viet Nam": "Vietnam",
    "Rep. of Korea": "South Korea",
    "Dem. People's Rep. of Korea": "North Korea",
    "Russian Federation": "Russia",
    "United Rep. of Tanzania": "Tanzania",
    "Other Asia, nes": "Taiwan",
    "China, Hong Kong SAR": "Hong Kong",
    "China, Macao SAR": "Macao",
    "Lao People's Dem. Rep.": "Laos",
    "Bolivia (Plurinational State of)": "Bolivia",
    "Rep. of Moldova": "Moldova",
    "Dem. Rep. of the Congo": "DR Congo",
    "Central African Rep.": "Central African Republic",
    "Dominican Rep.": "Dominican Republic",
    "Bosnia Herzegovina": "Bosnia and Herzegovina",
    "State of Palestine": "Palestine",
    "Brunei Darussalam": "Brunei",
    "FS Micronesia": "Micronesia",
    "Falkland Isds (Malvinas)": "Falkland Islands",
    "N. Mariana Isds": "Northern Mariana Islands",
    "Br. Virgin Isds": "British Virgin Islands",
    "Br. Indian Ocean Terr.": "British Indian Ocean Territory",
    "Fr. South Antarctic Terr.": "French Southern Territories",
}


# ---- Step 1, only with --download: fetch the sources and keep the coffee part

def fetch(url, target):
    print("downloading", url)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (coffee map build)"})
    with urllib.request.urlopen(request) as answer:
        shutil.copyfileobj(answer, target)


def download():
    DATA.mkdir(exist_ok=True)
    with tempfile.TemporaryFile() as file:
        fetch(BACI, file)
        with zipfile.ZipFile(file) as archive:
            COUNTRIES_CSV.write_bytes(archive.read(f"country_codes_V{RELEASE}.csv"))
            with archive.open(f"BACI_HS22_Y{YEAR}_V{RELEASE}.csv") as trade, \
                    open(TRADE_CSV, "w", encoding="utf-8", newline="") as out:
                writer = csv.writer(out, lineterminator="\n")
                writer.writerow(next(trade).decode().strip().split(","))
                for line in trade:
                    cells = [cell.strip().strip('"') for cell in line.decode().split(",")]
                    if cells[3].zfill(6).startswith("0901"):
                        writer.writerow(cells)

    text = io.BytesIO()
    fetch(HARVEST, text)
    rows = list(csv.reader(io.StringIO(text.getvalue().decode("utf-8-sig"))))
    with open(HARVEST_CSV, "w", encoding="utf-8", newline="") as out:
        csv.writer(out, lineterminator="\n").writerows(
            [rows[0][:4]] + [row[:4] for row in rows[1:] if row[2] == str(YEAR)])

    with open(SHAPES_JSON, "wb") as out:
        fetch(SHAPES, out)


# ---- Step 2: read the sources

def read_countries():
    """BACI code -> (readable name, three-letter code)"""
    countries = {}
    with open(COUNTRIES_CSV, encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            name = row["country_name"]
            if any(letter in name for letter in "ÃÅÄ"):  # accents are garbled in the source
                name = name.encode("latin-1").decode("utf-8")
            name = NAMES.get(name, name)
            name = name.replace("Christmas Isds", "Christmas Island").replace("Isds", "Islands")
            countries[int(row["country_code"])] = (name, row["country_iso3"])
    return countries


def read_routes():
    """[from, to, unroasted t, roasted t, other t, US$], biggest first"""
    routes = {}
    with open(TRADE_CSV, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            pair = int(row["i"]), int(row["j"])
            route = routes.setdefault(pair, [*pair, 0, 0, 0, 0])
            route[5] += float(row["v"]) * 1000  # BACI values are in thousands of dollars
            if row["q"] not in ("", "NA"):
                column = 2 if row["k"] in UNROASTED else 3 if row["k"] in ROASTED else 4
                route[column] += float(row["q"])
    rows = [[a, b, *(round(t, 3) for t in tons), math.floor(usd + 0.5)]
            for a, b, *tons, usd in routes.values()]
    return sorted(rows, key=lambda r: (round(weight(r), 3), r[5]), reverse=True)  # ties: by value


def weight(route):
    return route[2] + route[3] + route[4]


def find_growers(routes, countries):
    exports = {}
    for route in routes:
        exports[route[0]] = exports.get(route[0], 0) + weight(route)
    traders = {code for route in routes for code in route[:2]}
    code_of = {iso: code for code, (_, iso) in countries.items() if code in traders}
    code_of["TWN"] = TAIWAN
    growers = []
    with open(HARVEST_CSV, encoding="utf-8", newline="") as file:
        for _, iso, _, harvest in list(csv.reader(file))[1:]:
            code, harvest = code_of.get(iso), float(harvest)
            if code and harvest > 0 and harvest >= GROWER_SHARE * exports.get(code, 0):
                growers.append(code)
    return sorted(growers)


# ---- Step 3: find the middle of each country's largest piece of land

def to_vector(point):
    lon, lat = map(math.radians, point)
    return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)


def ring_area(ring):
    """Area on a unit sphere, in steradians"""
    total = 0
    for (lon0, lat0), (lon1, lat1) in zip(ring, ring[1:]):
        turn = math.radians(lon1 - lon0)
        half0, half1 = math.radians(lat0) / 2 + math.pi / 4, math.radians(lat1) / 2 + math.pi / 4
        k = math.sin(half0) * math.sin(half1)
        total += math.atan2(k * math.sin(turn), math.cos(half0) * math.cos(half1) + k * math.cos(turn))
    area = 2 * total  # positive for a clockwise ring, which is how outer edges run
    return area + 4 * math.pi if area < 0 else area


def polygon_area(polygon):
    return ring_area(polygon[0]) - sum(4 * math.pi - ring_area(hole) for hole in polygon[1:])


def polygon_middle(polygon):
    middle = [0, 0, 0]
    for ring in polygon:
        for p, q in zip(map(to_vector, ring), map(to_vector, ring[1:])):
            cross = (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
            size = math.hypot(*cross)
            if size:
                for axis in range(3):
                    middle[axis] -= math.asin(min(1, size)) / size * cross[axis]
    x, y, z = middle
    return math.degrees(math.atan2(y, x)), math.degrees(math.atan2(z, math.hypot(x, y)))


def read_middles(world):
    (sx, sy), (tx, ty) = world["transform"]["scale"], world["transform"]["translate"]
    arcs = []
    for arc in world["arcs"]:
        x = y = 0
        points = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            points.append((x * sx + tx, y * sy + ty))
        arcs.append(points)

    def ring(indexes):
        points = []
        for i in indexes:
            arc = arcs[i] if i >= 0 else arcs[~i][::-1]
            points += arc[1:] if points else arc
        return points

    biggest = {}
    for shape in world["objects"]["countries"]["geometries"]:
        if "id" not in shape:
            continue
        code = int(shape["id"])
        polygons = [shape["arcs"]] if shape["type"] == "Polygon" else shape["arcs"]
        for polygon in ([ring(r) for r in p] for p in polygons):
            area = polygon_area(polygon)
            if area > biggest.get(code, (0,))[0]:
                biggest[code] = area, polygon
    return {code: polygon_middle(polygon) for code, (_, polygon) in biggest.items()}


# ---- Step 4: write the files the map reads

def to_json(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(map(to_json, value)) + "]"
    return json.dumps(value, ensure_ascii=False)


def write(name, text):
    with open(HERE / name, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--download", action="store_true", help="fetch the original sources first")
    if options.parse_args().download:
        download()

    names, routes = read_countries(), read_routes()
    growers = find_growers(routes, names)
    world = json.loads(SHAPES_JSON.read_text(encoding="utf-8"))
    middles = read_middles(world)

    countries = {}
    for code in sorted({code for route in routes for code in route[:2]}):
        shape = SHAPE_ID.get(code, code)
        lon, lat = PLACED_BY_HAND.get(code) or middles[shape]
        countries[code] = [names[code][0], round(lon, 2), round(lat, 2), shape]

    write("routes.js",
          f"// Source: CEPII BACI release {RELEASE}, year {YEAR}, HS 0901\n"
          "// countries: code -> [name, longitude, latitude, map shape id]\n"
          "window.COUNTRIES={" + ",\n".join(f'"{code}":{to_json(row)}' for code, row in countries.items()) + "};\n"
          "// routes: [from, to, unroasted t, roasted t, husks and substitutes t, US$]\n"
          "window.ROUTES=[\n" + ",\n".join(map(to_json, routes)) + "\n];\n"
          f"// growers: {YEAR} green coffee harvest in t (FAO via Our World in Data) is at least half of {YEAR} exports\n"
          f"window.GROWERS={to_json(growers)};\n")

    shapes = world["objects"]["countries"]
    shapes["geometries"] = [g for g in shapes["geometries"] if g.get("id") != "010"]  # no Antarctica
    del world["objects"]["land"]
    write("world.js", "// Natural Earth 1:50m via world-atlas 2.0.2\nwindow.WORLD="
          + json.dumps(world, ensure_ascii=False, separators=(",", ":")) + ";\n")

    with open(HERE / f"coffee-routes-{YEAR}.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["from", "to", "from_is_grower", "unroasted_t", "roasted_t", "other_t", "total_t", "value_usd"])
        for a, b, *tons, usd in routes:
            writer.writerow([countries[a][0], countries[b][0], "yes" if a in growers else "no",
                             *map(to_json, tons), to_json(round(sum(tons), 3)), usd])

    print(f"{len(routes):,} routes, {len(countries)} countries, {len(growers)} growers, "
          f"{sum(map(weight, routes)):,.0f} t, ${sum(r[5] for r in routes):,}")


if __name__ == "__main__":
    main()
