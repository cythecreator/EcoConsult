"""
PDF report generation — clean modern layout.
"""

import io
import datetime
from typing import Dict, Any, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, HRFlowable, KeepTogether,
)

# ── Palette ────────────────────────────────────────────────────────────────────
INK        = colors.HexColor("#1A2332")   # near-black for headings
BODY_TEXT  = colors.HexColor("#3D4F5C")   # dark slate for body
MUTED      = colors.HexColor("#7A8E9C")   # captions, hints
ACCENT     = colors.HexColor("#2E7D32")   # green accent
ACCENT_MID = colors.HexColor("#43A047")
RULE       = colors.HexColor("#D6E4EC")   # light divider lines
ROW_ALT    = colors.HexColor("#F7FAFB")   # table alternating row
WHITE      = colors.white

RATING_COLOUR = {
    "AAA": colors.HexColor("#1B5E20"), "AA": colors.HexColor("#2E7D32"),
    "A":   colors.HexColor("#43A047"), "B":  colors.HexColor("#8BC34A"),
    "C":   colors.HexColor("#FDD835"), "D":  colors.HexColor("#FB8C00"),
    "E":   colors.HexColor("#E53935"), "F":  colors.HexColor("#880E4F"),
}

PAGE_W, PAGE_H = letter
L_MARGIN = R_MARGIN = 0.75 * inch
CONTENT_W = PAGE_W - L_MARGIN - R_MARGIN


# ── Typography ─────────────────────────────────────────────────────────────────
def _styles() -> dict:
    s = {}

    s["cover_eyebrow"] = ParagraphStyle(
        "cover_eyebrow", fontName="Helvetica",
        fontSize=9, textColor=colors.HexColor("#A8C5B0"),
        spaceAfter=10, alignment=TA_CENTER, leading=14,
        letterSpacing=2,
    )
    s["cover_title"] = ParagraphStyle(
        "cover_title", fontName="Helvetica-Bold",
        fontSize=32, textColor=WHITE,
        spaceAfter=8, alignment=TA_CENTER, leading=38,
    )
    s["cover_sub"] = ParagraphStyle(
        "cover_sub", fontName="Helvetica",
        fontSize=13, textColor=colors.HexColor("#C8DCE4"),
        spaceAfter=5, alignment=TA_CENTER, leading=18,
    )
    s["cover_meta"] = ParagraphStyle(
        "cover_meta", fontName="Helvetica",
        fontSize=10, textColor=colors.HexColor("#8BAAB8"),
        spaceAfter=4, alignment=TA_CENTER, leading=15,
    )
    s["section"] = ParagraphStyle(
        "section", fontName="Helvetica-Bold",
        fontSize=15, textColor=INK,
        spaceBefore=18, spaceAfter=4, leading=20,
    )
    s["subsection"] = ParagraphStyle(
        "subsection", fontName="Helvetica-Bold",
        fontSize=10.5, textColor=ACCENT,
        spaceBefore=10, spaceAfter=3, leading=14,
        leftIndent=0,
    )
    s["body"] = ParagraphStyle(
        "body", fontName="Helvetica",
        fontSize=9.5, textColor=BODY_TEXT,
        leading=15, spaceAfter=5, alignment=TA_JUSTIFY,
    )
    s["note"] = ParagraphStyle(
        "note", fontName="Helvetica-Oblique",
        fontSize=8.5, textColor=MUTED,
        leading=13, spaceAfter=4, leftIndent=12,
    )
    s["th"] = ParagraphStyle(
        "th", fontName="Helvetica-Bold",
        fontSize=8.5, textColor=WHITE,
        alignment=TA_LEFT, leading=12,
    )
    s["td"] = ParagraphStyle(
        "td", fontName="Helvetica",
        fontSize=9, textColor=BODY_TEXT, leading=13,
    )
    s["td_right"] = ParagraphStyle(
        "td_right", fontName="Helvetica",
        fontSize=9, textColor=BODY_TEXT, leading=13, alignment=TA_RIGHT,
    )
    s["kpi_val"] = ParagraphStyle(
        "kpi_val", fontName="Helvetica-Bold",
        fontSize=24, textColor=INK,
        alignment=TA_CENTER, leading=28, spaceAfter=2,
    )
    s["kpi_lbl"] = ParagraphStyle(
        "kpi_lbl", fontName="Helvetica",
        fontSize=8, textColor=MUTED,
        alignment=TA_CENTER, leading=11,
    )
    return s


# ── Helpers ────────────────────────────────────────────────────────────────────
def _rule(color=RULE, thickness=0.75):
    return HRFlowable(width="100%", thickness=thickness,
                      color=color, spaceAfter=8, spaceBefore=2)


def _img(buf, width=6.5 * inch):
    buf.seek(0)
    return Image(buf, width=width, height=width * 0.48)


def _table(headers, rows, col_widths=None, right_cols=None) -> Table:
    s = _styles()
    right_cols = right_cols or []
    header_row = [Paragraph(h, s["th"]) for h in headers]
    body_rows = []
    for row in rows:
        cells = []
        for j, cell in enumerate(row):
            style = s["td_right"] if j in right_cols else s["td"]
            if isinstance(cell, Paragraph):
                cells.append(cell)
            else:
                cells.append(Paragraph(str(cell), style))
        body_rows.append(cells)

    t = Table([header_row] + body_rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        # Header
        ("BACKGROUND",   (0, 0), (-1, 0),  INK),
        ("TOPPADDING",   (0, 0), (-1, 0),  7),
        ("BOTTOMPADDING",(0, 0), (-1, 0),  7),
        ("LEFTPADDING",  (0, 0), (-1, 0),  10),
        ("RIGHTPADDING", (0, 0), (-1, 0),  10),
        # Body
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, ROW_ALT]),
        ("TOPPADDING",   (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 1), (-1, -1), 6),
        ("LEFTPADDING",  (0, 1), (-1, -1), 10),
        ("RIGHTPADDING", (0, 1), (-1, -1), 10),
        # Border
        ("BOX",          (0, 0), (-1, -1), 0.5, RULE),
        ("LINEBELOW",    (0, 0), (-1, 0),  0.5, RULE),
        ("INNERGRID",    (0, 1), (-1, -1), 0.3, RULE),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def _kpi_row(items: list) -> Table:
    """items = [(value_str, label_str, accent_color), ...]"""
    s = _styles()
    n = len(items)
    col_w = CONTENT_W / n

    top_cells, bot_cells = [], []
    for val, lbl, col in items:
        top_cells.append(Paragraph(val, ParagraphStyle(
            "kv", parent=s["kpi_val"], textColor=col or INK)))
        bot_cells.append(Paragraph(lbl, s["kpi_lbl"]))

    t = Table([top_cells, bot_cells], colWidths=[col_w] * n)
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), WHITE),
        ("BOX",           (0, 0), (-1, -1), 0.5, RULE),
        ("INNERGRID",     (0, 0), (-1, -1), 0.5, RULE),
        ("LINEABOVE",     (0, 0), (-1, 0),  2.5, ACCENT),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, 0),  10),
        ("BOTTOMPADDING", (0, 0), (-1, 0),  4),
        ("TOPPADDING",    (0, 1), (-1, 1),  2),
        ("BOTTOMPADDING", (0, 1), (-1, 1),  10),
    ]))
    return t


# ── Page headers / footers ─────────────────────────────────────────────────────
class _PageDressing:
    def __init__(self, inp, results):
        self.inp = inp
        self.results = results
        self.date = datetime.date.today().strftime("%B %d, %Y")

    def cover(self, canvas, doc):
        canvas.saveState()
        # Dark background
        canvas.setFillColor(colors.HexColor("#0F1E2C"))
        canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        # Green left accent bar
        canvas.setFillColor(ACCENT)
        canvas.rect(0, 0, 5, PAGE_H, fill=1, stroke=0)
        # Subtle horizontal mid-line
        canvas.setFillColor(colors.HexColor("#1E3448"))
        canvas.rect(0, PAGE_H * 0.38, PAGE_W, 1, fill=1, stroke=0)
        canvas.restoreState()

    def page(self, canvas, doc):
        canvas.saveState()
        # Top rule
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.5)
        canvas.line(L_MARGIN, PAGE_H - 0.45 * inch,
                    PAGE_W - R_MARGIN, PAGE_H - 0.45 * inch)
        # Header text
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(L_MARGIN, PAGE_H - 0.32 * inch,
                          "PRELIMINARY SUSTAINABILITY AUDIT REPORT")
        canvas.drawRightString(
            PAGE_W - R_MARGIN, PAGE_H - 0.32 * inch,
            f"{self.inp.get('building_type','')}  ·  {self.inp.get('postal_code','')}  ·  {self.date}",
        )
        # Bottom rule
        canvas.line(L_MARGIN, 0.5 * inch, PAGE_W - R_MARGIN, 0.5 * inch)
        canvas.drawString(L_MARGIN, 0.3 * inch, "Confidential — For discussion purposes only")
        canvas.drawRightString(PAGE_W - R_MARGIN, 0.3 * inch, f"Page {doc.page}")
        canvas.restoreState()


# ── Main entry point ───────────────────────────────────────────────────────────
def generate_pdf(
    inp: Dict[str, Any],
    results: Dict[str, Any],
    charts: Dict[str, io.BytesIO],
    uploaded_pdf_bytes: List[bytes],
) -> bytes:

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=letter,
        leftMargin=L_MARGIN, rightMargin=R_MARGIN,
        topMargin=0.8 * inch, bottomMargin=0.7 * inch,
        title="Preliminary Sustainability Audit Report",
    )

    s = _styles()
    dressing = _PageDressing(inp, results)
    story = []

    # ══════════════════════════════════════════════════════════════════════════
    # COVER
    # ══════════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 2.2 * inch))
    story.append(Paragraph("PRELIMINARY SUSTAINABILITY AUDIT", s["cover_eyebrow"]))
    story.append(Paragraph("Building Energy &amp; Carbon<br/>Assessment Report", s["cover_title"]))
    story.append(Spacer(1, 0.25 * inch))
    story.append(Paragraph(
        f"{inp.get('building_type','')}  ·  {inp.get('floor_area_m2',0):,.0f} m²  ·  Built {inp.get('year_built','')}",
        s["cover_sub"],
    ))
    story.append(Paragraph(
        f"{results['climate']['city']}, {results['climate']['province']}  ·  {inp.get('postal_code','')}",
        s["cover_sub"],
    ))
    story.append(Spacer(1, 0.35 * inch))
    story.append(Paragraph(f"Report Date: {datetime.date.today().strftime('%B %d, %Y')}", s["cover_meta"]))
    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    # 1. EXECUTIVE SUMMARY
    # ══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("1. Executive Summary", s["section"]))
    story.append(_rule(ACCENT, 1.5))

    rating = results["montreal_rating"]
    rc = RATING_COLOUR.get(rating, INK)
    total_red = sum(e["ghg_reduction_tco2e_yr"] for e in results["erms"])
    pct_red = min(100, round(total_red / max(results["total_ghg_tco2e"], 0.01) * 100))
    total_savings = sum(e["annual_savings_cad"] for e in results["erms"])

    story.append(Paragraph(
        f"This preliminary audit evaluates the energy performance and greenhouse gas (GHG) "
        f"emissions of the <b>{inp.get('building_type','building')}</b> at "
        f"<b>{inp.get('postal_code','')}</b> ({results['climate']['city']}, "
        f"{results['climate']['province']}). The building is "
        f"<b>{inp.get('floor_area_m2',0):,.0f} m²</b>, constructed in "
        f"<b>{inp.get('year_built','')}</b>, heated by a <b>{inp.get('heating_system','')}</b> "
        f"and cooled by a <b>{inp.get('cooling_system','')}</b>.",
        s["body"],
    ))
    story.append(Paragraph(
        f"The estimated Site EUI is <b>{results['site_eui']} kWh/m²·yr</b>, corresponding to a "
        f"Montréal performance rating of <b>{rating}</b>. Total GHG emissions are "
        f"<b>{results['total_ghg_tco2e']} tCO₂e/yr</b> "
        f"({results['ghg_intensity_kgco2_m2']} kgCO₂e/m²·yr). "
        f"The <b>{len(results['erms'])} recommended retrofit measures</b> could reduce emissions "
        f"by up to <b>{total_red:.1f} tCO₂e/yr ({pct_red}%)</b> with combined annual savings of "
        f"<b>${total_savings:,.0f} CAD/yr</b>.",
        s["body"],
    ))
    story.append(Spacer(1, 0.18 * inch))

    story.append(_kpi_row([
        (str(results["site_eui"]),               "Site EUI  (kWh/m²·yr)",   INK),
        (str(results["total_ghg_tco2e"]),         "Total GHG  (tCO₂e/yr)",   INK),
        (str(results["ghg_intensity_kgco2_m2"]),  "GHG Intensity  (kgCO₂e/m²)", INK),
        (rating,                                   "Montréal Rating",          rc),
    ]))
    story.append(Spacer(1, 0.1 * inch))

    # ══════════════════════════════════════════════════════════════════════════
    # 2. BUILDING PROFILE
    # ══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("2. Building Profile", s["section"]))
    story.append(_rule(ACCENT, 1.5))

    profile_rows = [
        ["Building Type",        inp.get("building_type", "—")],
        ["Gross Floor Area",     f"{inp.get('floor_area_m2', 0):,.0f} m²"],
        ["Year Built / Vintage", f"{inp.get('year_built','—')}  ({results['archetype']['vintage_key'].replace('_',' ')})"],
        ["Heating System",       inp.get("heating_system", "—")],
        ["Cooling System",       inp.get("cooling_system", "—")],
        ["Lighting Type",        inp.get("lighting_type", "—")],
        ["Renovation Status",    inp.get("renovation_status", "—")],
        ["Window-to-Wall Ratio", f"{inp.get('window_to_wall_ratio', 0):.0%}"],
        ["Structural Material",  inp.get("structural_material", "—")],
        ["Climate Zone",         results["climate"]["climate_zone"]],
        ["HDD / CDD (base 18°C)", f"{results['climate']['hdd']:,}  /  {results['climate']['cdd']:,}"],
        ["Grid Carbon Intensity",f"{results['climate']['grid_kgco2_kwh']:.4f} kgCO₂e/kWh"],
        ["Electricity Price",    f"${results['climate']['elec_price_kwh']:.3f} /kWh"],
        ["Natural Gas Price",    f"${results['climate']['gas_price_gj']:.2f} /GJ"],
    ]
    story.append(_table(["Parameter", "Value"], profile_rows,
                        col_widths=[2.9 * inch, 4.1 * inch]))
    story.append(Spacer(1, 0.06 * inch))
    story.append(Paragraph(
        f"Archetype defaults — LPD: {results['archetype']['lpd_w_m2']:.1f} W/m²  ·  "
        f"Plug loads: {results['archetype']['plug_density_w_m2']:.1f} W/m²  ·  "
        f"Operating hours: {results['archetype']['operating_hours']:,} hrs/yr  ·  "
        f"Envelope vintage factor: ×{results['archetype']['envelope_factor']:.2f}",
        s["note"],
    ))

    # ══════════════════════════════════════════════════════════════════════════
    # 3. BASELINE ENERGY ANALYSIS
    # ══════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("3. Baseline Energy Analysis", s["section"]))
    story.append(_rule(ACCENT, 1.5))

    story.append(Paragraph("Energy Use Intensity", s["subsection"]))
    eui_rows = [
        ["Site EUI",         f"{results['site_eui']} kWh/m²·yr",
         "Total energy consumed on-site per unit area"],
        ["Source EUI",       f"{results['source_eui']} kWh/m²·yr",
         "Primary energy including upstream conversion losses"],
        ["Annual Electricity",f"{results['annual_elec_kwh']:,} kWh/yr",
         f"{results['annual_elec_kwh'] / max(inp.get('floor_area_m2',1),1):.1f} kWh/m²·yr"],
        ["Annual Natural Gas", f"{results['annual_gas_kwh']:,} kWh equiv./yr",
         f"{results['annual_gas_kwh'] / max(inp.get('floor_area_m2',1),1):.1f} kWh/m²·yr"],
    ]
    story.append(_table(["Metric", "Value", "Notes"], eui_rows,
                        col_widths=[2.1 * inch, 1.9 * inch, 3.0 * inch]))
    story.append(Spacer(1, 0.14 * inch))

    story.append(Paragraph("End-Use Breakdown", s["subsection"]))
    eu_rows = [
        [k, f"{v:.1f}", f"{v / results['site_eui'] * 100:.1f}%",
         f"{v * inp.get('floor_area_m2', 0) / 1000:,.0f} MWh/yr"]
        for k, v in results["end_uses_kWh_m2"].items()
    ]
    eu_rows.append([
        "TOTAL",
        f"{results['site_eui']:.1f}",
        "100.0%",
        f"{results['site_eui'] * inp.get('floor_area_m2',0) / 1000:,.0f} MWh/yr",
    ])
    story.append(_table(["End Use", "kWh/m²·yr", "Share", "Annual Total"], eu_rows,
                        col_widths=[2.6 * inch, 1.5 * inch, 1.1 * inch, 1.8 * inch],
                        right_cols=[1, 2, 3]))
    story.append(Spacer(1, 0.18 * inch))

    if "enduse_pie" in charts:
        story.append(_img(charts["enduse_pie"], width=5.2 * inch))
        story.append(Spacer(1, 0.12 * inch))

    if "sankey" in charts:
        story.append(Paragraph("Annual Energy Flow", s["subsection"]))
        story.append(_img(charts["sankey"], width=6.5 * inch))

    # ══════════════════════════════════════════════════════════════════════════
    # 4. CARBON ANALYSIS
    # ══════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("4. Baseline Carbon Analysis", s["section"]))
    story.append(_rule(ACCENT, 1.5))

    ghg_rows = [
        ["Scope 1 — Natural Gas Combustion",
         f"{results['scope1_tco2e']} tCO₂e/yr",
         f"{results['scope1_tco2e'] / max(results['total_ghg_tco2e'], 0.01) * 100:.0f}%"],
        ["Scope 2 — Purchased Electricity",
         f"{results['scope2_tco2e']} tCO₂e/yr",
         f"{results['scope2_tco2e'] / max(results['total_ghg_tco2e'], 0.01) * 100:.0f}%"],
        ["Total GHG Emissions",
         f"{results['total_ghg_tco2e']} tCO₂e/yr", "100%"],
        ["GHG Intensity",
         f"{results['ghg_intensity_kgco2_m2']} kgCO₂e/m²·yr", "—"],
    ]
    story.append(_table(["Category", "Emissions", "Share"], ghg_rows,
                        col_widths=[3.6 * inch, 1.9 * inch, 1.5 * inch],
                        right_cols=[1, 2]))
    story.append(Spacer(1, 0.06 * inch))
    story.append(Paragraph(
        f"Scope 1 uses ECCC 2023 Natural Gas factor (0.1820 kgCO₂e/kWh). "
        f"Scope 2 uses {results['climate']['province']} grid intensity "
        f"({results['climate']['grid_kgco2_kwh']:.4f} kgCO₂e/kWh) — Canada NIR 2023.",
        s["note"],
    ))

    if "benchmark" in charts:
        story.append(Spacer(1, 0.12 * inch))
        story.append(Paragraph("Montréal Energy Performance Benchmark", s["subsection"]))
        story.append(_img(charts["benchmark"], width=6.2 * inch))

    # ══════════════════════════════════════════════════════════════════════════
    # 5. ENERGY RETROFIT MEASURES
    # ══════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("5. Energy Retrofit Measures", s["section"]))
    story.append(_rule(ACCENT, 1.5))
    story.append(Paragraph(
        f"Measures are ranked by GHG impact. Financial analysis uses a 5% real discount rate "
        f"over a 20-year period. Capital costs are conceptual estimates (±40%).",
        s["body"],
    ))
    story.append(Spacer(1, 0.1 * inch))

    for i, erm in enumerate(results["erms"], 1):
        spp = erm["simple_payback_yrs"]
        spp_str = f"{spp} yrs" if isinstance(spp, (int, float)) else "N/A"
        npv = erm["npv_cad"]
        npv_str = f"${npv:,.0f}" if npv >= 0 else f"(${abs(npv):,.0f})"

        story.append(KeepTogether([
            Paragraph(f"ERM {i}  —  {erm['name']}", s["subsection"]),
            Paragraph(erm["description"], s["body"]),
        ]))
        if erm.get("note"):
            story.append(Paragraph(f"Note: {erm['note']}", s["note"]))

        erm_rows = [
            ["Electricity Savings",     f"{erm['elec_saving_kwh_yr']:,} kWh/yr"],
            ["Gas / Fuel Savings",      f"{erm['gas_saving_kwh_yr']:,} kWh equiv./yr"],
            ["GHG Reduction",           f"{erm['ghg_reduction_tco2e_yr']:.2f} tCO₂e/yr"],
            ["Estimated Capital Cost",  f"${erm['capital_cost_cad']:,.0f} CAD"],
            ["Projected Annual Savings",f"${erm['annual_savings_cad']:,.0f} CAD/yr"],
            ["Simple Payback (SPP)",    spp_str],
            ["Net Present Value (NPV)", npv_str],
        ]
        story.append(_table(["Metric", "Value"], erm_rows,
                            col_widths=[3.2 * inch, 3.8 * inch], right_cols=[1]))
        story.append(Spacer(1, 0.14 * inch))

    # Summary table
    story.append(Paragraph("Summary — All Measures", s["subsection"]))
    summary_rows = []
    for erm in results["erms"]:
        spp = erm["simple_payback_yrs"]
        spp_str = f"{spp} yrs" if isinstance(spp, (int, float)) else "N/A"
        summary_rows.append([
            erm["name"],
            f"${erm['capital_cost_cad']:,.0f}",
            f"${erm['annual_savings_cad']:,.0f}",
            spp_str,
            f"${erm['npv_cad']:,.0f}",
            f"{erm['ghg_reduction_tco2e_yr']:.2f}",
        ])
    story.append(_table(
        ["Measure", "CAPEX", "Savings/yr", "SPP", "NPV", "GHG Red."],
        summary_rows,
        col_widths=[2.4*inch, 0.95*inch, 0.95*inch, 0.65*inch, 0.95*inch, 0.8*inch],
        right_cols=[1, 2, 3, 4, 5],
    ))

    if "waterfall" in charts:
        story.append(PageBreak())
        story.append(Paragraph("GHG Reduction Pathway", s["subsection"]))
        story.append(_img(charts["waterfall"], width=6.5 * inch))

    # ══════════════════════════════════════════════════════════════════════════
    # 6. METHODOLOGY
    # ══════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph("6. Methodology &amp; Limitations", s["section"]))
    story.append(_rule(ACCENT, 1.5))
    story.append(Paragraph(
        "This report uses archetype-based modelling (NRCan NECB 2015 / CBECS) to estimate "
        "baseline energy performance. Results are order-of-magnitude estimates suitable for "
        "early-stage decision-making. A calibrated energy model (eQUEST, OpenStudio, or "
        "EnergyPlus) is recommended for investment-grade analysis.",
        s["body"],
    ))
    story.append(Paragraph(
        "Climate data: ECCC historical normals keyed to the Forward Sortation Area (FSA). "
        "Grid emission factors: Canada NIR 2023. Discount rate: 5% real, 20-year period. "
        "Capital costs: conceptual ±40%.",
        s["body"],
    ))

    # ══════════════════════════════════════════════════════════════════════════
    # APPENDIX
    # ══════════════════════════════════════════════════════════════════════════
    if uploaded_pdf_bytes or inp.get("uploaded_pdfs"):
        story.append(PageBreak())
        story.append(Paragraph("Appendix A — Uploaded Documents", s["section"]))
        story.append(_rule(ACCENT, 1.5))
        for fn in inp.get("uploaded_pdfs", []):
            story.append(Paragraph(f"· {fn}", s["body"]))
        story.append(Paragraph("(Uploaded PDFs follow this page.)", s["note"]))

    # ── Build ──────────────────────────────────────────────────────────────────
    doc.build(story, onFirstPage=dressing.cover, onLaterPages=dressing.page)
    main_bytes = buf.getvalue()

    if uploaded_pdf_bytes:
        try:
            from pypdf import PdfWriter, PdfReader
            writer = PdfWriter()
            for page in PdfReader(io.BytesIO(main_bytes)).pages:
                writer.add_page(page)
            for pdf_b in uploaded_pdf_bytes:
                try:
                    for page in PdfReader(io.BytesIO(pdf_b)).pages:
                        writer.add_page(page)
                except Exception:
                    pass
            merged = io.BytesIO()
            writer.write(merged)
            return merged.getvalue()
        except Exception:
            pass

    return main_bytes
