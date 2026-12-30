# Palette Explorer

Pick three colors, see them side by side, name them, and export them as an image.
**Try it: [erictagliaferre.com/palettes](https://erictagliaferre.com/palettes/)**

<img src="example.svg" width="450" alt="The Cyberpunk Glow example: Neon Pink, Electric Purple and Cyber Teal side by side">

## What it does

- **Pick a color** with the color picker, or type a hex code. `#FF007F`, `ff007f`
  and the short form `#F0F` all work.
- **Name each color**, up to 30 characters.
- **Export** a 1800 x 1200 PNG with the three colors, their names and hex codes.
- **Save palettes** and open them again later. Deleting one, loading another or
  starting over can be undone.
- **Start from an example** and change it.

## Your data

There is no login and no server. Your colors and saved palettes stay in your
browser, on that device. Clearing the browser's site data deletes them, so export
an image of anything you want to keep.

The page loads its font, Gabarito, from Google Fonts. Without it, the page uses
your system's font.

## Run it

Download [`index.html`](index.html) and open it in a browser. The whole tool is
that one file: HTML, CSS and JavaScript, with no libraries and no build step.

## How it works

- **Readable text:** names and codes are black or white, whichever has more
  contrast with the color behind them. It uses the
  [WCAG formula for relative luminance](https://www.w3.org/TR/WCAG21/#dfn-relative-luminance).
- **Export:** the image is drawn on a canvas in the browser. Long names shrink to
  fit their color.
- **Saving:** palettes are kept in `localStorage`. Anything read back is checked
  first, so damaged data is skipped.

To change the examples, edit the `examples` list near the top of the script.
