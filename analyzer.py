"""
PDF font extractor.

Scans every page of a PDF and returns a deduplicated list of fonts with:
  - pdf:    clean font name as embedded in the PDF
  - type:   font type (TrueType, Type1, CIDFont, etc.)
  - ppt:    best PowerPoint / Office equivalent
  - status: "available" | "mapped" | "custom"
             available → font is a standard Office/Windows font
             mapped    → well-known substitution (e.g. Helvetica → Arial)
             custom    → no recognised match; Office will use a fallback
"""

import fitz  # PyMuPDF

# ---------------------------------------------------------------------------
# Office-native fonts (safe on any Windows/Office install)
# ---------------------------------------------------------------------------
_OFFICE_NATIVE: set[str] = {
    "Arial", "Arial Black", "Arial Narrow",
    "Calibri", "Calibri Light",
    "Cambria", "Cambria Math",
    "Century Gothic",
    "Comic Sans MS",
    "Consolas",
    "Constantia", "Corbel",
    "Courier New",
    "Franklin Gothic Medium",
    "Garamond",
    "Georgia",
    "Gill Sans MT",
    "Impact",
    "Lucida Console", "Lucida Sans Unicode",
    "Palatino Linotype",
    "Symbol",
    "Tahoma",
    "Times New Roman",
    "Trebuchet MS",
    "Verdana",
    "Webdings", "Wingdings",
}

# ---------------------------------------------------------------------------
# PDF → PPT substitution map (key: lower-cased, stripped of spaces/hyphens)
# ---------------------------------------------------------------------------
_FONT_MAP: dict[str, str] = {
    # Sans-serif
    "helvetica": "Arial",
    "helveticaneue": "Arial",
    "arial": "Arial",
    "arialmt": "Arial",
    "futura": "Century Gothic",
    "gillsans": "Gill Sans MT",
    "optima": "Century Gothic",
    "frutiger": "Arial",
    "univers": "Arial",
    "myriadpro": "Calibri",
    "myriad": "Calibri",
    "calibri": "Calibri",
    "franklingothic": "Franklin Gothic Medium",
    "trebuchet": "Trebuchet MS",
    "trebuchetms": "Trebuchet MS",
    "tahoma": "Tahoma",
    "verdana": "Verdana",
    "impact": "Impact",
    "comicsans": "Comic Sans MS",
    "comicsansms": "Comic Sans MS",
    "centurygothic": "Century Gothic",
    "corbel": "Corbel",
    "segoeui": "Segoe UI",

    # Serif
    "times": "Times New Roman",
    "timesnewroman": "Times New Roman",
    "timesroman": "Times New Roman",
    "timesnewromanps": "Times New Roman",
    "garamond": "Garamond",
    "garamondpremrpro": "Garamond",
    "georgia": "Georgia",
    "palatino": "Palatino Linotype",
    "palatinolinotype": "Palatino Linotype",
    "bookantiqua": "Book Antiqua",
    "cambria": "Cambria",
    "constantia": "Constantia",
    "minionpro": "Cambria",
    "minion": "Cambria",
    "caslon": "Book Antiqua",
    "baskerville": "Times New Roman",
    "baskervillemt": "Times New Roman",
    "bodoni": "Times New Roman",
    "bookman": "Book Antiqua",

    # Monospace
    "courier": "Courier New",
    "couriernew": "Courier New",
    "lucidaconsole": "Lucida Console",
    "consolas": "Consolas",
    "inconsolata": "Courier New",
    "sourcecodepro": "Consolas",

    # Special / symbolic
    "symbol": "Symbol",
    "zapfdingbats": "Wingdings",
    "zapf": "Wingdings",
    "wingdings": "Wingdings",
    "webdings": "Webdings",
}

# Suffixes to strip before key lookup
_STRIP = (
    ",Bold", ",Italic", ",BoldItalic", ",BoldOblique",
    "-Bold", "-Italic", "-BoldItalic", "-BoldOblique", "-Oblique",
    "-Regular", "-Roman", "-Medium", "-Light", "-SemiBold", "-ExtraLight",
    "MT", "PS",
)


def _strip_subset(name: str) -> str:
    """Remove the 'ABCDEF+' subset prefix inserted by PDF writers."""
    if "+" in name:
        name = name.split("+", 1)[1]
    return name


def _clean_name(raw: str) -> str:
    """Return the display name with subset prefix and common style suffixes removed."""
    name = _strip_subset(raw)
    for suffix in _STRIP:
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    return name.strip()


def _map_to_ppt(display_name: str) -> tuple[str, str]:
    """Return (ppt_name, status)."""
    key = display_name.lower().replace(" ", "").replace("-", "").replace("_", "")
    ppt = _FONT_MAP.get(key)

    if ppt is None:
        # No mapping found → use the name as-is; if it happens to be an
        # Office native it is still available.
        if display_name in _OFFICE_NATIVE:
            return display_name, "available"
        return display_name, "custom"

    if ppt == display_name:
        return ppt, "available"

    # Mapped to something different — check whether the source name was
    # already an Office-native font (e.g. "Arial" maps to "Arial").
    if display_name in _OFFICE_NATIVE:
        return ppt, "available"

    return ppt, "mapped"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_fonts(pdf_bytes: bytes) -> list[dict]:
    """Return a sorted, deduplicated list of font dicts from the PDF.

    Each dict has keys: pdf, type, ppt, status.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    if len(doc) == 0:
        raise ValueError("The PDF has no pages.")

    seen: dict[str, dict] = {}  # display_name → entry

    for page in doc:
        # get_fonts(full=True) returns:
        # (xref, ext, type, basefont, name, encoding, referencer)
        for xref, ext, ftype, basefont, name, encoding, ref in page.get_fonts(full=True):
            raw = basefont or name
            if not raw:
                continue

            display = _clean_name(raw)
            if not display or display in seen:
                continue

            ppt, status = _map_to_ppt(display)
            seen[display] = {
                "pdf": display,
                "type": ftype or "Unknown",
                "ppt": ppt,
                "status": status,
            }

    doc.close()
    return sorted(seen.values(), key=lambda x: x["pdf"].lower())
