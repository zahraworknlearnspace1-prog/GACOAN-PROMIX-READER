import io
import re
from collections import OrderedDict
import pdfplumber

def _clean_lines(text):
    return [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]

def _to_int(value):
    if value is None:
        return None
    digits = re.sub(r"[^\d-]", "", str(value))
    try:
        return int(digits) if digits else None
    except ValueError:
        return None

def _find_value(text, label):
    # Find a label followed by an Indonesian-formatted number.
    pattern = rf"(?im)^\s*{re.escape(label)}\s+([0-9][0-9.]*)\s*$"
    match = re.search(pattern, text)
    return _to_int(match.group(1)) if match else None

def format_idr(value):
    if value is None:
        return "-"
    return f"{int(value):,}".replace(",", ".")

def _extract_closing(text):
    outlet = None
    outlet_match = re.search(r"(?m)^\s*(\d{3,5}\.[A-Z0-9]+)\s*$", text)
    if outlet_match:
        outlet = outlet_match.group(1)

    date_label = None
    date_match = re.search(
        r"(?im)^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,\s*\d{1,2}\s+[A-Za-z]{3}\s+\d{4}",
        text
    )
    if date_match:
        raw = date_match.group(0).strip()
        # Keep the source date but make the weekday/month readable in Indonesian-neutral format.
        date_label = raw

    sales_gross = _find_value(text, "Gross Sales")
    sales_net = _find_value(text, "Net Sales")
    tc = _find_value(text, "Number of Bills")
    ac = _find_value(text, "Average Net Sales per Bill")

    porsi_mie = None
    # Use the Total - MIE quantity in the Sales By Menu detail, not the modifier/level rows.
    mie_match = re.search(r"(?im)^\s*Total\s*-\s*MIE\s+([0-9][0-9.]*)\s+", text)
    if mie_match:
        porsi_mie = _to_int(mie_match.group(1))

    return {
        "outlet": outlet,
        "date_label": date_label,
        "sales_gross": sales_gross,
        "sales_net": sales_net,
        "porsi_mie": porsi_mie,
        "tc": tc,
        "ac": ac,
    }

# The Sales By Menu area contains category and subcategory headings followed by item rows.
# This parser is deliberately conservative: it reads item rows under explicit DINE IN / TAKE AWAY
# headings and ignores "Total -" summary rows to avoid double-counting.
CATEGORY_ALIASES = OrderedDict([
    ("Mie", {"MIE", "MIE ISIAN", "MIE."}),
    ("Paket", {"PAKET"}),
    ("Dimsum", {"DIMSUM"}),
    ("Beverages", {"BEVERAGES", "ES BUAH"}),
    ("Beverages Forest - AW", {"BEVERAGES FOREST - AW"}),
    ("Packaging", {"PACKAGING"}),
])

def _category_for_heading(heading):
    normalized = heading.upper().strip()
    for display, aliases in CATEGORY_ALIASES.items():
        if normalized in aliases:
            return display
    return None

def _parse_sales_by_menu(text):
    marker = re.search(r"(?im)^\s*Sales By Menu\s*$", text)
    if not marker:
        return OrderedDict(), ["Bagian 'Sales By Menu' tidak ditemukan dalam PDF."]

    section = text[marker.end():]
    end = re.search(r"(?im)^\s*Non Sales By Menu\s*$", section)
    if end:
        section = section[:end.start()]

    data = OrderedDict()
    current_category = None
    current_mode = None
    pending_category = None

    # Common report item row: item label, quantity, value. Some labels may contain spaces.
    item_re = re.compile(r"^(.*?)\s+([0-9][0-9.]*)\s+([0-9][0-9.]*)$")
    total_re = re.compile(r"^Total\s*-", re.I)

    for line in _clean_lines(section):
        upper = line.upper()

        if total_re.match(line):
            continue

        # Some beverage sections contain only size/temperature modifiers (HOT/ICED),
        # not the product-level rows used in the category recap.
        if upper in {"BEVERAGES ICE.", "BEVERAGES ISIAN"}:
            current_category = None
            current_mode = None
            continue

        # Recognize a category title (a heading without numeric columns).
        category = _category_for_heading(line)
        if category:
            current_category = category
            current_mode = None
            pending_category = category
            continue

        # Recognize a subheading ending in DINE IN / TAKE AWAY / TA.
        if re.search(r"\bDINE IN$", upper):
            current_mode = "Dine In"
            # Some subheadings include a category prefix; resolve it if present.
            prefix = re.sub(r"\s+DINE IN$", "", line, flags=re.I).strip()
            mapped = _category_for_heading(prefix)
            if mapped:
                current_category = mapped
            continue
        if re.search(r"\bTAKE AWAY$", upper) or re.search(r"\bTA$", upper):
            current_mode = "Take Away"
            prefix = re.sub(r"\s+(?:TAKE AWAY|TA)$", "", line, flags=re.I).strip()
            mapped = _category_for_heading(prefix)
            if mapped:
                current_category = mapped
            continue

        if not current_category or not current_mode:
            continue

        match = item_re.match(line)
        if not match:
            continue

        name = match.group(1).strip()
        qty = _to_int(match.group(2))
        # Skip labels that are themselves report headings or totals.
        if not name or qty is None or name.lower().startswith("total"):
            continue

        # Remove common trailing report artifacts without changing item names.
        name = re.sub(r"\s+", " ", name).strip()
        bucket = data.setdefault(current_category, OrderedDict())
        row = bucket.setdefault(name, {"Dine In": 0, "Take Away": 0})
        row[current_mode] += qty

    # Convert to the display structure, keeping the requested category order.
    output = OrderedDict()
    for display in CATEGORY_ALIASES:
        if display in data:
            output[display] = [
                (name, values["Dine In"], values["Take Away"])
                for name, values in data[display].items()
            ]

    warnings = []
    if not output:
        warnings.append("Tidak ada baris item kategori yang berhasil dikenali.")
    return output, warnings

def parse_promix_pdf(pdf_bytes):
    pages_text = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            pages_text.append(page.extract_text(layout=False) or "")
    full_text = "\n".join(pages_text)

    closing = _extract_closing(full_text)
    categories, warnings = _parse_sales_by_menu(full_text)

    missing = []
    for key, label in [
        ("sales_gross", "Gross Sales"),
        ("sales_net", "Net Sales"),
        ("porsi_mie", "Total - MIE"),
        ("tc", "Number of Bills"),
        ("ac", "Average Net Sales per Bill"),
    ]:
        if closing.get(key) is None:
            missing.append(label)
    if missing:
        warnings.append("Data berikut belum terbaca otomatis: " + ", ".join(missing) + ".")

    return {"closing": closing, "categories": categories, "warnings": warnings}
