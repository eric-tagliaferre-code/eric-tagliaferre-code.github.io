# Where the world's coffee goes

A map of coffee traded between countries in 2024.
**See it: [erictagliaferre.com/coffee](https://erictagliaferre.com/coffee/)**

Just want the numbers? Open [`coffee-routes-2024.csv`](coffee-routes-2024.csv):
7,323 routes, with metric tons and US dollars for each.

## Where the data comes from

| What | Source | Details |
|---|---|---|
| Trade between countries | [BACI, by CEPII](https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37) | Release 202601, HS22 file, year 2024, product codes starting with 0901 |
| Coffee harvests | [FAO, via Our World in Data](https://ourworldindata.org/grapher/coffee-bean-production) | Green coffee production, 2024 |
| Country shapes | [Natural Earth](https://www.naturalearthdata.com/), via [world-atlas](https://github.com/topojson/world-atlas) 2.0.2 | 1:50m |

BACI starts from what countries report to UN Comtrade. The buyer and the seller
often report different numbers for the same trade, and BACI reconciles them into
one. That is why this uses BACI and not the raw reports.

## Rebuild it

You need Python 3 (tested on 3.12). There is nothing to install.

    git clone https://github.com/eric-tagliaferre-code/eric-tagliaferre-code.github.io.git
    cd eric-tagliaferre-code.github.io/coffee
    python build.py

That takes a few seconds and uses the small source files saved in `data/`. To
start from the original downloads instead (about 300 MB, a few minutes):

    python build.py --download

Either way it should end with:

    7,323 routes, 225 countries, 72 growers, 9,305,046 t, $50,641,342,567

The harvest file is always the latest version, so if FAO revises 2024, a fresh
download can change which countries count as growers. The trade and shape files
are fixed versions.

To see the map, open `index.html` in a browser.

## Files

    data/baci-coffee-2024.csv    the 16,613 coffee rows from BACI, unchanged
    data/baci-countries.csv      BACI's country codes
    data/fao-harvest-2024.csv    2024 harvests
    data/countries-50m.json      country shapes
    build.py                     turns data/ into the three files below
    routes.js, world.js          what the map reads
    coffee-routes-2024.csv       the same routes, for a spreadsheet
    index.html                   the map (D3, no build step)

Columns in `baci-coffee-2024.csv`: `t` year, `i` seller, `j` buyer, `k` product,
`v` value in thousands of US dollars, `q` metric tons.

## What build.py does

1. Adds up the product codes for each seller and buyer:
   unroasted (090111, 090112), roasted (090121, 090122), and husks and coffee
   substitutes (090190).
2. Shortens country names, and repairs accents that are garbled in BACI's file.
3. Marks a country as a grower if its 2024 harvest is at least half of what it
   exported. This is my rule, not an official one. It separates countries that
   sell their own coffee from ones that mostly resell it. The United States and
   Malaysia grow some coffee but count as resellers. Change `GROWER_SHARE` to
   try another cutoff.
4. Places each country at the middle of its largest piece of land. Five small
   places that have no shape on the map are placed by hand.

## Limits

- Coffee that is imported and sold on is counted on each leg, so the total is
  higher than the coffee actually grown and shipped.
- Instant coffee is not included. It has a different product code (2101).
- 78 small routes have a dollar value but no weight.
- Some small routes have unrealistic prices per ton. They are kept as reported.
- BACI's "Other Asia, nes" is shown as Taiwan, which is mostly what it covers.
- Arrows join the middles of countries. They are not shipping lanes.

## Credit

BACI is shared under the [Etalab Open Licence 2.0](https://www.etalab.gouv.fr/wp-content/uploads/2018/11/open-licence.pdf).
Its reference is: Gaulier, G. and Zignago, S. (2010), *BACI: International Trade
Database at the Product-Level. The 1994-2007 Version*, CEPII Working Paper 2010-23.

Harvest data: Food and Agriculture Organization of the United Nations, with major
processing by Our World in Data.
