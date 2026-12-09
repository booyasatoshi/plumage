# Colour illustrations

Device SVG artwork is original to this Aurora/Porcelain customization and is
provided under the repository's GPL-3.0 licence. The SVG sources are retained
beside the raster assets so the Home Assistant preview can use identical art.

`weather-*.svg` is derived from Bas Milius's Meteocons **fill** static icons,
@meteocons/svg-static 0.1.0, https://github.com/basmilius/meteocons (MIT).
The viewBoxes are cropped to consistent visual bounds. Its copyright and
licence are retained in METEOCONS-LICENSE.txt.

`generate.py` normalizes transparent artwork and renders the embedded PNGs.
Device PNGs are 128 pixels; weather PNGs are 160 pixels. Native drawing
preserves the art's RGB and alpha on all themes.
