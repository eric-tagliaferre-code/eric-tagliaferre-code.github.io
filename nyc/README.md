# NYC Brief

Enter a New York City ZIP code to see what's going on there today.
**Try it: [erictagliaferre.com/nyc](https://erictagliaferre.com/nyc/)**

<img src="example.png" width="700" alt="The brief for ZIP code 10003: weather and trains at the top, then a list of things worth knowing and a bar chart of 311 complaints per day">

## What it shows

- **Things worth knowing:** weather warnings, train problems, full street
  closures today or tomorrow, and 311 complaints that are unusually high.
- **Weather** for the middle of the ZIP.
- **Your trains:** alerts now, and changes in the next 7 days, for the subway
  lines you pick.
- **What people are reporting:** the latest week's top 311 complaints, next to a
  typical week.
- **Street closures and events** in the next 7 days.

## Where the data comes from

| Data | Source |
|---|---|
| 311 complaints | [NYC Open Data, `erm2-nwe9`](https://data.cityofnewyork.us/d/erm2-nwe9) |
| Street closures and events | [NYC Open Data, `tvpp-9vvx`](https://data.cityofnewyork.us/d/tvpp-9vvx) |
| Weather | [National Weather Service](https://www.weather.gov/documentation/services-web-api) |
| Train alerts | [MTA](https://www.mta.info/developers), through the small server in [`server/`](server) |

311 runs about a day behind, and train alerts may not be real time. This is an
independent project, not made or endorsed by the City, the National Weather
Service, or the MTA. Don't rely on it in an emergency.

## Your data

There is no login. Your ZIP and train lines are remembered only in your browser.
Your ZIP is sent to NYC Open Data, and a point near the middle of it is sent to
the National Weather Service. Your train lines are not sent anywhere.

The page loads its font, Inter Tight, from Google Fonts.

## How it works

The page is one file, [`index.html`](index.html), with no libraries and no build
step. Your browser gets the data and works everything out each time you open it.

- **Unusually high:** a complaint type is flagged when it has at least 8 reports,
  at least 1.5 times its weekly average over the four weeks before, and is above
  that average by more than twice the average's square root. That keeps small
  numbers from setting it off by chance.
- **Nearby:** closures and events are listed by community board, not ZIP. The page
  uses the boards that at least 10% of the ZIP's 311 complaints come from, so some
  may be just outside it.
- **Train server:** the MTA's
  [terms](https://www.mta.info/developers/terms-and-conditions) say public apps
  must serve its data from their own server. This one is a Cloudflare Worker that
  keeps a copy of the alerts and refreshes it when someone asks and the copy is
  more than 45 seconds old. If the MTA is down, it uses the last copy for up to 15
  minutes.
- **Plain line badges:** the MTA's colored line symbols need a license, so the
  page doesn't use them.

## Run it

Download [`index.html`](index.html) and open it in a browser. It uses my train
server. To put up your own version, please run your own:

1. Make a free [Cloudflare](https://www.cloudflare.com) account.
2. In the `server` folder, run `npx wrangler deploy`.
3. In `index.html`, set `SERVER` to the address it gives you.
