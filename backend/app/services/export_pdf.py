"""Servicio de exportación profesional a PDF tamaño A4 usando ReportLab."""

from datetime import date
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models import Proyecto
from app.schemas.calculo import PresupuestoResponse
from app.schemas.corralon import ListaMaterialesResponse

COLOR_PRIMARY = colors.HexColor("#14532D")
COLOR_PRIMARY_SOFT = colors.HexColor("#ECFDF5")
COLOR_SLATE = colors.HexColor("#1F2937")
COLOR_STONE_BG = colors.HexColor("#F5F5F4")
COLOR_BORDER = colors.HexColor("#D6D3D1")
COLOR_TEXT = colors.HexColor("#1C1917")
COLOR_MUTED = colors.HexColor("#57534E")
COLOR_WARN_HIGH = colors.HexColor("#FEE2E2")
COLOR_WARN_MED = colors.HexColor("#FEF3C7")
COLOR_WARN_INFO = colors.HexColor("#E0F2FE")


def _fmt_ar(value: float, decimals: int = 2) -> str:
    """Formatea un número al estilo argentino (punto de miles, coma decimal)."""
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def _fmt_currency(value: float) -> str:
    return f"$ {_fmt_ar(value, 2)}"


class _NumberedCanvas(canvas.Canvas):
    """Canvas de ReportLab que estampa pie de página con 'Página X de Y' en cada hoja."""

    def __init__(self, *args: Any, fecha_emision: date | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []
        self._fecha_emision = fecha_emision or date.today()

    def showPage(self) -> None:  # noqa: N802
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(total_pages)
            super().showPage()
        super().save()

    def _draw_footer(self, total_pages: int) -> None:
        self.saveState()
        self.setStrokeColor(COLOR_BORDER)
        self.setLineWidth(0.5)
        self.line(15 * mm, 14 * mm, A4[0] - 15 * mm, 14 * mm)
        self.setFont("Helvetica", 8)
        self.setFillColor(COLOR_MUTED)
        self.drawString(
            15 * mm,
            9.5 * mm,
            f"Tesina · Cómputos Métricos y Presupuesto — Emitido {self._fecha_emision.strftime('%d/%m/%Y')}",
        )
        self.drawRightString(
            A4[0] - 15 * mm,
            9.5 * mm,
            f"Página {self._pageNumber} de {total_pages}",
        )
        self.restoreState()


def generar_pdf_presupuesto(
    proyecto: Proyecto,
    presupuesto: PresupuestoResponse,
    lista_materiales: ListaMaterialesResponse,
    fecha_emision: date | None = None,
) -> bytes:
    """Genera un PDF A4 listo para cliente con presupuesto, materiales y advertencias."""
    emision = fecha_emision or date.today()
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=20 * mm,
        title=f"Presupuesto - {presupuesto.proyecto_nombre}",
        author="Tesina - Cómputos y Presupuestos",
    )

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=colors.white,
    )
    style_subtitle = ParagraphStyle(
        "DocSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#D1FAE5"),
    )
    style_section = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=COLOR_PRIMARY,
        spaceBefore=10,
        spaceAfter=5,
    )
    style_cell = ParagraphStyle(
        "Cell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=COLOR_TEXT,
    )
    style_cell_bold = ParagraphStyle(
        "CellBold",
        parent=style_cell,
        fontName="Helvetica-Bold",
    )
    style_cell_right = ParagraphStyle(
        "CellRight",
        parent=style_cell,
        alignment=2,
    )
    style_cell_right_bold = ParagraphStyle(
        "CellRightBold",
        parent=style_cell_bold,
        alignment=2,
    )
    style_note = ParagraphStyle(
        "Note",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=11,
        textColor=COLOR_MUTED,
    )

    usable_width = A4[0] - 30 * mm
    story: list[Any] = []

    # ── 1. Cabecera técnica ────────────────────────────────────────
    estado_lbl = (
        "Cerrado — Precios congelados"
        if presupuesto.estado == "cerrado"
        else "Activo — Precios de referencia vigentes"
    )
    banner_table = Table(
        [
            [
                Paragraph(
                    f"PRESUPUESTO DE OBRA · {xml_escape(presupuesto.proyecto_nombre)}",
                    style_title,
                ),
            ],
            [
                Paragraph(
                    f"Ubicación: {xml_escape(proyecto.ubicacion or 'Sin especificar')} &nbsp;|&nbsp; "
                    f"Estado: {xml_escape(estado_lbl)} &nbsp;|&nbsp; "
                    f"Emisión: {emision.strftime('%d/%m/%Y')} &nbsp;|&nbsp; "
                    f"Precios al: {presupuesto.fecha_precios.strftime('%d/%m/%Y')}",
                    style_subtitle,
                ),
            ],
        ],
        colWidths=[usable_width],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_PRIMARY),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, 0), 9),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 9),
            ]
        )
    )
    story.append(banner_table)
    story.append(Spacer(1, 5 * mm))

    # ── 2. Resumen económico y desglose Factor K ──────────────────
    story.append(Paragraph("1. Resumen Económico y Factor K", style_section))
    fk = presupuesto.desglose_factor_k
    summary_table = Table(
        [
            [
                Paragraph("<b>Costo Directo Total</b>", style_cell),
                Paragraph(_fmt_currency(presupuesto.costo_directo_total), style_cell_right_bold),
                Paragraph("<b>CIOC / CIOP (Gastos Grales.)</b>", style_cell),
                Paragraph(
                    f"{_fmt_ar(fk.cioc_porcentaje)}% / {_fmt_ar(fk.ciop_porcentaje)}%",
                    style_cell_right,
                ),
            ],
            [
                Paragraph(
                    f"<b>Factor K ({'Automático' if fk.es_automatico else 'Manual'})</b>",
                    style_cell,
                ),
                Paragraph(_fmt_ar(presupuesto.factor_k_aplicado, 4), style_cell_right_bold),
                Paragraph("<b>Contingencias / Financiam.</b>", style_cell),
                Paragraph(
                    f"{_fmt_ar(fk.contingencias_porcentaje)}% / {_fmt_ar(fk.financiamiento_porcentaje)}%",
                    style_cell_right,
                ),
            ],
            [
                Paragraph("<b>PRESUPUESTO FINAL (CON K)</b>", style_cell_bold),
                Paragraph(_fmt_currency(presupuesto.costo_total_final), style_cell_right_bold),
                Paragraph("<b>Beneficio / Impuestos</b>", style_cell),
                Paragraph(
                    f"{_fmt_ar(fk.utilidad_porcentaje)}% / {_fmt_ar(fk.impuestos_porcentaje)}%",
                    style_cell_right,
                ),
            ],
        ],
        colWidths=[usable_width * 0.28, usable_width * 0.22, usable_width * 0.30, usable_width * 0.20],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
                ("BACKGROUND", (0, 2), (1, 2), COLOR_PRIMARY_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 4 * mm))

    # ── 3. Presupuesto agrupado por rubro ─────────────────────────
    story.append(Paragraph("2. Presupuesto Consolidado por Rubro", style_section))
    budget_rows: list[list[Any]] = [
        [
            Paragraph("<b>Cód.</b>", style_cell),
            Paragraph("<b>Descripción</b>", style_cell),
            Paragraph("<b>Un.</b>", style_cell),
            Paragraph("<b>Cant.</b>", style_cell_right),
            Paragraph("<b>C. Unit. Dir.</b>", style_cell_right),
            Paragraph("<b>Costo Directo</b>", style_cell_right),
            Paragraph("<b>Final (con K)</b>", style_cell_right),
        ]
    ]
    budget_styles: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_PRIMARY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    # Estilo texto blanco en fila de encabezado
    header_white = ParagraphStyle("HWhite", parent=style_cell_bold, textColor=colors.white)
    header_white_r = ParagraphStyle("HWhiteR", parent=header_white, alignment=2)
    budget_rows[0] = [
        Paragraph("Cód.", header_white),
        Paragraph("Descripción", header_white),
        Paragraph("Un.", header_white),
        Paragraph("Cant.", header_white_r),
        Paragraph("C. Unit. Dir.", header_white_r),
        Paragraph("Costo Directo", header_white_r),
        Paragraph("Final (con K)", header_white_r),
    ]

    for rubro in presupuesto.rubros:
        r_idx = len(budget_rows)
        budget_rows.append(
            [
                Paragraph(f"<b>{xml_escape(rubro.codigo)}</b>", style_cell_bold),
                Paragraph(f"<b>{xml_escape(rubro.nombre)}</b>", style_cell_bold),
                "",
                "",
                "",
                Paragraph(_fmt_currency(rubro.subtotal_directo), style_cell_right_bold),
                Paragraph(_fmt_currency(rubro.subtotal_final), style_cell_right_bold),
            ]
        )
        budget_styles.append(("BACKGROUND", (0, r_idx), (-1, r_idx), COLOR_STONE_BG))
        budget_styles.append(("SPAN", (1, r_idx), (4, r_idx)))

        for item in rubro.items:
            tag = " [Auto]" if item.es_automatico else ""
            qty_tag = f" ({item.cantidad_elementos} u)" if item.cantidad_elementos > 1 else ""
            budget_rows.append(
                [
                    Paragraph(xml_escape(item.codigo_item or "—"), style_cell),
                    Paragraph(xml_escape(f"{item.descripcion}{qty_tag}{tag}"), style_cell),
                    Paragraph(xml_escape(item.unidad), style_cell),
                    Paragraph(_fmt_ar(item.cantidad, 2), style_cell_right),
                    Paragraph(_fmt_currency(item.costo_unitario_directo), style_cell_right),
                    Paragraph(_fmt_currency(item.costo_directo), style_cell_right),
                    Paragraph(_fmt_currency(item.costo_final_con_k), style_cell_right_bold),
                ]
            )

    tot_idx = len(budget_rows)
    budget_rows.append(
        [
            Paragraph("TOTAL GENERAL", header_white),
            "",
            "",
            "",
            "",
            Paragraph(_fmt_currency(presupuesto.costo_directo_total), header_white_r),
            Paragraph(_fmt_currency(presupuesto.costo_total_final), header_white_r),
        ]
    )
    budget_styles.append(("BACKGROUND", (0, tot_idx), (-1, tot_idx), COLOR_PRIMARY))
    budget_styles.append(("SPAN", (0, tot_idx), (4, tot_idx)))

    budget_table = Table(
        budget_rows,
        colWidths=[
            usable_width * 0.08,
            usable_width * 0.34,
            usable_width * 0.06,
            usable_width * 0.09,
            usable_width * 0.14,
            usable_width * 0.14,
            usable_width * 0.15,
        ],
        repeatRows=1,
    )
    budget_table.setStyle(TableStyle(budget_styles))
    story.append(budget_table)
    story.append(Spacer(1, 5 * mm))

    # ── 4. Resumen de Lista de Materiales (Corralón) ──────────────
    story.append(Paragraph("3. Resumen de Lista de Materiales (Corralón)", style_section))
    if not lista_materiales.materiales and not lista_materiales.mano_de_obra:
        story.append(Paragraph("No hay insumos con despiece cargado para este proyecto.", style_note))
    else:
        mat_rows: list[list[Any]] = [
            [
                Paragraph("Producto", header_white),
                Paragraph("Cant. Técnica", header_white_r),
                Paragraph("Presentación", header_white),
                Paragraph("A Comprar", header_white_r),
                Paragraph("Precio Pres.", header_white_r),
                Paragraph("Subtotal", header_white_r),
            ]
        ]
        mat_styles: list[tuple[Any, ...]] = [
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_SLATE),
            ("GRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]

        for m in lista_materiales.materiales:
            mat_rows.append(
                [
                    Paragraph(xml_escape(m.nombre), style_cell),
                    Paragraph(
                        xml_escape(f"{_fmt_ar(m.cantidad_tecnica_neta, 2)} {m.unidad_calculo}"),
                        style_cell_right,
                    ),
                    Paragraph(xml_escape(m.presentacion_comercial), style_cell),
                    Paragraph(f"<b>{_fmt_ar(m.cantidad_a_comprar, 0)}</b>", style_cell_right_bold),
                    Paragraph(_fmt_currency(m.precio_presentacion), style_cell_right),
                    Paragraph(_fmt_currency(m.subtotal_compra), style_cell_right),
                ]
            )
        for mo in lista_materiales.mano_de_obra:
            mat_rows.append(
                [
                    Paragraph(xml_escape(f"{mo.nombre} (MO)"), style_cell),
                    Paragraph(
                        xml_escape(f"{_fmt_ar(mo.cantidad_tecnica_neta, 2)} {mo.unidad_calculo}"),
                        style_cell_right,
                    ),
                    Paragraph(xml_escape(mo.presentacion_comercial), style_cell),
                    Paragraph(_fmt_ar(mo.cantidad_a_comprar, 2), style_cell_right),
                    Paragraph(_fmt_currency(mo.precio_presentacion), style_cell_right),
                    Paragraph(_fmt_currency(mo.subtotal_compra), style_cell_right),
                ]
            )

        mt_idx = len(mat_rows)
        mat_rows.append(
            [
                Paragraph(
                    f"<b>Total Materiales: {_fmt_currency(lista_materiales.total_materiales)} · "
                    f"Mano de Obra: {_fmt_currency(lista_materiales.total_mano_de_obra)}</b>",
                    style_cell_bold,
                ),
                "",
                "",
                "",
                Paragraph("<b>Total Compra</b>", style_cell_right_bold),
                Paragraph(_fmt_currency(lista_materiales.total_general_compra), style_cell_right_bold),
            ]
        )
        mat_styles.append(("BACKGROUND", (0, mt_idx), (-1, mt_idx), COLOR_STONE_BG))
        mat_styles.append(("SPAN", (0, mt_idx), (3, mt_idx)))

        mat_table = Table(
            mat_rows,
            colWidths=[
                usable_width * 0.30,
                usable_width * 0.14,
                usable_width * 0.16,
                usable_width * 0.11,
                usable_width * 0.14,
                usable_width * 0.15,
            ],
            repeatRows=1,
        )
        mat_table.setStyle(TableStyle(mat_styles))
        story.append(mat_table)

    story.append(Spacer(1, 5 * mm))

    # ── 5. Advertencias técnicas y nota aclaratoria ───────────────
    story.append(Paragraph("4. Advertencias Técnicas y Nota Aclaratoria", style_section))
    if not presupuesto.advertencias:
        story.append(Paragraph("Sin advertencias técnicas ni económicas registradas.", style_cell))
    else:
        adv_rows: list[list[Any]] = [
            [
                Paragraph("Nivel", header_white),
                Paragraph("Tipo", header_white),
                Paragraph("Detalle", header_white),
            ]
        ]
        adv_styles: list[tuple[Any, ...]] = [
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_SLATE),
            ("GRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
        for adv in presupuesto.advertencias:
            r_i = len(adv_rows)
            bg = (
                COLOR_WARN_HIGH
                if adv.nivel == "alta"
                else (COLOR_WARN_MED if adv.nivel == "warning" else COLOR_WARN_INFO)
            )
            adv_rows.append(
                [
                    Paragraph(f"<b>{xml_escape(adv.nivel.upper())}</b>", style_cell_bold),
                    Paragraph(xml_escape(adv.tipo), style_cell),
                    Paragraph(xml_escape(adv.mensaje), style_cell),
                ]
            )
            adv_styles.append(("BACKGROUND", (0, r_i), (-1, r_i), bg))

        adv_table = Table(
            adv_rows,
            colWidths=[usable_width * 0.13, usable_width * 0.17, usable_width * 0.70],
            repeatRows=1,
        )
        adv_table.setStyle(TableStyle(adv_styles))
        story.append(adv_table)

    story.append(Spacer(1, 4 * mm))
    story.append(
        Paragraph(
            "Nota aclaratoria: Este documento constituye una estimación preliminar de cómputos métricos, "
            "estructura derivada y costos de construcción basada en rendimientos y precios de referencia. "
            "No reemplaza el cálculo estructural reglamentario (CIRSOC) ni la verificación en obra por un "
            "profesional matriculado habilitado.",
            style_note,
        )
    )

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(
            *args, fecha_emision=emision, **kwargs
        ),
    )
    return buffer.getvalue()
