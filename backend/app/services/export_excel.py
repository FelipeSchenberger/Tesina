"""Servicio de exportación profesional a Excel (.xlsx) en 4 hojas usando openpyxl."""

from datetime import date
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.models import Componente, ComponenteAutomatico, Proyecto
from app.schemas.calculo import PresupuestoResponse
from app.schemas.corralon import ListaMaterialItemResponse, ListaMaterialesResponse
from app.services.motor_calculo import (
    BEAM_HEIGHT,
    DEFAULT_WALL_HEIGHT,
    FOUNDATION_DEPTH,
    FOUNDATION_EXTRA_WIDTH,
    LINTEL_SUPPORT_TOTAL,
    MAX_PANEL_SPAN,
    MAX_SPAN_WARNING,
    MIN_COLUMN_SECTION,
    NON_STRUCTURAL_MAX_THICKNESS,
    VERTEX_TOLERANCE,
)

# ── Paleta y estilos corporativos ──────────────────────────────────
COLOR_PRIMARY = "14532D"     # Emerald 900
COLOR_SECONDARY = "ECFDF5"   # Emerald 50
COLOR_RUBRO = "F5F5F4"       # Stone 100
COLOR_HEADER_SUB = "1F2937"  # Slate 800
COLOR_BORDER = "D6D3D1"      # Stone 300
COLOR_WARN_HIGH = "FEE2E2"
COLOR_WARN_MED = "FEF3C7"
COLOR_WARN_INFO = "E0F2FE"

FONT_TITLE = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
FONT_SUBTITLE = Font(name="Calibri", size=11, bold=True, color=COLOR_PRIMARY)
FONT_HEADER = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_RUBRO = Font(name="Calibri", size=10, bold=True, color="1C1917")
FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="1C1917")
FONT_REGULAR = Font(name="Calibri", size=10, color="292524")
FONT_MUTED = Font(name="Calibri", size=9, italic=True, color="57534E")

FILL_PRIMARY = PatternFill(start_color=COLOR_PRIMARY, end_color=COLOR_PRIMARY, fill_type="solid")
FILL_HEADER_SUB = PatternFill(start_color=COLOR_HEADER_SUB, end_color=COLOR_HEADER_SUB, fill_type="solid")
FILL_SECONDARY = PatternFill(start_color=COLOR_SECONDARY, end_color=COLOR_SECONDARY, fill_type="solid")
FILL_RUBRO = PatternFill(start_color=COLOR_RUBRO, end_color=COLOR_RUBRO, fill_type="solid")

THIN_SIDE = Side(style="thin", color=COLOR_BORDER)
BORDER_CELL = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

FMT_CURRENCY = '"$" #,##0.00'
FMT_DEC2 = "#,##0.00"
FMT_DEC3 = "#,##0.000"
FMT_DEC4 = "0.0000"


def _style_range(
    ws: Any,
    row: int,
    col_start: int,
    col_end: int,
    font: Font | None = None,
    fill: PatternFill | None = None,
    border: Border | None = BORDER_CELL,
) -> None:
    for col in range(col_start, col_end + 1):
        cell = ws.cell(row=row, column=col)
        if font is not None:
            cell.font = font
        if fill is not None:
            cell.fill = fill
        if border is not None:
            cell.border = border


def _autofit_columns(ws: Any, min_width: int = 10, max_width: int = 54) -> None:
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column)
        max_len = 0
        for cell in col_cells:
            if cell.value is None:
                continue
            text = str(cell.value)
            # Evita que encabezados combinados muy largos estiren la columna A
            if cell.row == 1:
                continue
            lines = text.splitlines() or [text]
            longest = max(len(line) for line in lines)
            if longest > max_len:
                max_len = longest
        ws.column_dimensions[col_letter].width = max(min_width, min(max_width, max_len + 3))


def _configure_print(ws: Any) -> None:
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0


def _build_resumen_y_presupuesto(
    ws: Any,
    proyecto: Proyecto,
    presupuesto: PresupuestoResponse,
    fecha_emision: date,
) -> None:
    ws.title = "Resumen y Presupuesto"
    _configure_print(ws)

    # Cabecera
    ws.merge_cells("A1:I1")
    ws["A1"] = f"PRESUPUESTO DE OBRA — {presupuesto.proyecto_nombre.upper()}"
    ws["A1"].font = FONT_TITLE
    ws["A1"].fill = FILL_PRIMARY
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    estado_texto = (
        "Cerrado (Precios congelados)" if presupuesto.estado == "cerrado" else "Activo (Precios vigentes)"
    )
    meta = [
        ("Proyecto:", presupuesto.proyecto_nombre, "Fecha de emisión:", fecha_emision.strftime("%d/%m/%Y")),
        ("Ubicación:", proyecto.ubicacion or "Sin especificar", "Fecha de precios:", presupuesto.fecha_precios.strftime("%d/%m/%Y")),
        ("Estado:", estado_texto, "Modalidad / Plazo:", f"{proyecto.modalidad_ejecucion} ({presupuesto.desglose_factor_k.plazo_meses_calculado} meses)"),
    ]
    row = 3
    for l1, v1, l2, v2 in meta:
        ws.cell(row=row, column=1, value=l1).font = FONT_BOLD
        ws.cell(row=row, column=2, value=v1).font = FONT_REGULAR
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
        ws.cell(row=row, column=6, value=l2).font = FONT_BOLD
        ws.cell(row=row, column=7, value=v2).font = FONT_REGULAR
        ws.merge_cells(start_row=row, start_column=7, end_row=row, end_column=9)
        row += 1

    # Bloque resumen económico + Factor K
    row += 1
    ws.cell(row=row, column=1, value="RESUMEN ECONÓMICO Y FACTOR K").font = FONT_SUBTITLE
    row += 1

    fk = presupuesto.desglose_factor_k
    resumen_rows = [
        ("Costo Directo Total", presupuesto.costo_directo_total, FMT_CURRENCY, "CIOC (Oficina Central)", fk.cioc_porcentaje / 100.0),
        ("Factor K Aplicado", presupuesto.factor_k_aplicado, FMT_DEC4, "CIOP (Obrador / Obra)", fk.ciop_porcentaje / 100.0),
        ("PRESUPUESTO FINAL (CON K)", presupuesto.costo_total_final, FMT_CURRENCY, "Contingencias / Imprevistos", fk.contingencias_porcentaje / 100.0),
        ("Modo Factor K", "Automático" if fk.es_automatico else "Manual", None, "Financiamiento", fk.financiamiento_porcentaje / 100.0),
        ("", "", None, "Beneficio / Utilidad", fk.utilidad_porcentaje / 100.0),
        ("", "", None, "Impuestos", fk.impuestos_porcentaje / 100.0),
    ]
    for idx, (lbl_l, val_l, fmt_l, lbl_r, pct_r) in enumerate(resumen_rows):
        if lbl_l:
            c_ll = ws.cell(row=row, column=1, value=lbl_l)
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
            c_vl = ws.cell(row=row, column=3, value=val_l)
            ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=4)
            is_final = idx == 2
            _style_range(
                ws,
                row,
                1,
                4,
                font=FONT_BOLD if is_final else FONT_REGULAR,
                fill=FILL_SECONDARY if is_final else None,
            )
            c_ll.font = FONT_BOLD
            if fmt_l:
                c_vl.number_format = fmt_l
            c_vl.alignment = Alignment(horizontal="right")

        c_lr = ws.cell(row=row, column=6, value=lbl_r)
        ws.merge_cells(start_row=row, start_column=6, end_row=row, end_column=8)
        c_vr = ws.cell(row=row, column=9, value=pct_r)
        c_vr.number_format = "0.00%"
        c_vr.alignment = Alignment(horizontal="right")
        _style_range(ws, row, 6, 9, font=FONT_REGULAR)
        c_lr.font = FONT_BOLD
        row += 1

    # Tabla de presupuesto por rubro
    row += 1
    ws.cell(row=row, column=1, value="DETALLE DEL PRESUPUESTO POR RUBRO").font = FONT_SUBTITLE
    row += 1

    headers = [
        "Código",
        "Descripción",
        "Origen",
        "Elem.",
        "Unidad",
        "Cantidad",
        "C. Unit. Directo",
        "Costo Directo",
        "Costo Final (K)",
    ]
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col_idx, value=h)
        cell.alignment = Alignment(
            horizontal="right" if col_idx >= 6 else ("center" if col_idx in {1, 3, 4, 5} else "left"),
            vertical="center",
        )
    _style_range(ws, row, 1, 9, font=FONT_HEADER, fill=FILL_PRIMARY)
    ws.row_dimensions[row].height = 22
    row += 1

    for rubro in presupuesto.rubros:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
        ws.cell(row=row, column=1, value=f"Rubro {rubro.codigo} — {rubro.nombre}")
        c_sub_dir = ws.cell(row=row, column=8, value=rubro.subtotal_directo)
        c_sub_fin = ws.cell(row=row, column=9, value=rubro.subtotal_final)
        c_sub_dir.number_format = FMT_CURRENCY
        c_sub_fin.number_format = FMT_CURRENCY
        _style_range(ws, row, 1, 9, font=FONT_RUBRO, fill=FILL_RUBRO)
        row += 1

        for item in rubro.items:
            ws.cell(row=row, column=1, value=item.codigo_item or "—").alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=2, value=item.descripcion)
            ws.cell(row=row, column=3, value="Automático" if item.es_automatico else "Manual").alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=4, value=item.cantidad_elementos).alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=5, value=item.unidad).alignment = Alignment(horizontal="center")

            c_cant = ws.cell(row=row, column=6, value=item.cantidad)
            c_unit = ws.cell(row=row, column=7, value=item.costo_unitario_directo)
            c_dir = ws.cell(row=row, column=8, value=item.costo_directo)
            c_fin = ws.cell(row=row, column=9, value=item.costo_final_con_k)

            c_cant.number_format = FMT_DEC2
            c_unit.number_format = FMT_CURRENCY
            c_dir.number_format = FMT_CURRENCY
            c_fin.number_format = FMT_CURRENCY
            _style_range(ws, row, 1, 9, font=FONT_REGULAR)
            row += 1

    # Fila total general
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
    ws.cell(row=row, column=1, value="TOTAL GENERAL DEL PROYECTO").alignment = Alignment(horizontal="right")
    c_tot_dir = ws.cell(row=row, column=8, value=presupuesto.costo_directo_total)
    c_tot_fin = ws.cell(row=row, column=9, value=presupuesto.costo_total_final)
    c_tot_dir.number_format = FMT_CURRENCY
    c_tot_fin.number_format = FMT_CURRENCY
    _style_range(ws, row, 1, 9, font=FONT_HEADER, fill=FILL_PRIMARY)
    ws.row_dimensions[row].height = 24

    _autofit_columns(ws)
    ws.column_dimensions["B"].width = max(ws.column_dimensions["B"].width or 32, 42)


def _build_computo_detallado(
    ws: Any,
    proyecto: Proyecto,
) -> None:
    _configure_print(ws)
    ws.merge_cells("A1:K1")
    ws["A1"] = f"CÓMPUTO MÉTRICO DETALLADO — {proyecto.nombre.upper()}"
    ws["A1"].font = FONT_TITLE
    ws["A1"].fill = FILL_PRIMARY
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 26

    headers = [
        "Construcción",
        "Origen",
        "Tipo",
        "Sistema / Subtipo",
        "Largo (m)",
        "Ancho / Esp. (m)",
        "Alto / Prof. (m)",
        "Cantidad",
        "Unidad",
        "Código Ítem",
        "Ítem Asociado",
    ]
    row = 3
    for col_idx, h in enumerate(headers, start=1):
        ws.cell(row=row, column=col_idx, value=h).alignment = Alignment(
            horizontal="right" if col_idx in {5, 6, 7, 8} else ("center" if col_idx in {2, 9, 10} else "left"),
            vertical="center",
        )
    _style_range(ws, row, 1, 11, font=FONT_HEADER, fill=FILL_PRIMARY)
    ws.row_dimensions[row].height = 22
    ws.freeze_panes = "A4"
    row += 1

    for construccion in proyecto.construcciones:
        for comp in construccion.componentes:
            item = comp.item
            _write_manual_computo_row(ws, row, construccion.nombre, comp, item)
            row += 1

        for auto in construccion.componentes_automaticos:
            _write_auto_computo_row(ws, row, construccion.nombre, auto)
            row += 1

    if row == 4:
        ws.merge_cells("A4:K4")
        ws["A4"] = "No hay componentes cargados en este proyecto."
        ws["A4"].font = FONT_MUTED

    _autofit_columns(ws)


def _write_manual_computo_row(
    ws: Any, row: int, cons_nombre: str, comp: Componente, item: Any
) -> None:
    ws.cell(row=row, column=1, value=cons_nombre)
    ws.cell(row=row, column=2, value="Manual").alignment = Alignment(horizontal="center")
    ws.cell(row=row, column=3, value=comp.tipo)
    ws.cell(row=row, column=4, value=comp.sistema_constructivo or "mamposteria")

    for col_idx, val in ((5, comp.largo), (6, comp.ancho), (7, comp.alto)):
        c = ws.cell(row=row, column=col_idx, value=val if val is not None else "—")
        if val is not None:
            c.number_format = FMT_DEC2
            c.alignment = Alignment(horizontal="right")
        else:
            c.alignment = Alignment(horizontal="center")

    c_cant = ws.cell(row=row, column=8, value=comp.total_calculado if comp.total_calculado is not None else 0.0)
    c_cant.number_format = FMT_DEC3
    ws.cell(row=row, column=9, value=item.unidad if item is not None else "m2").alignment = Alignment(horizontal="center")
    ws.cell(row=row, column=10, value=item.codigo if item is not None else "—").alignment = Alignment(horizontal="center")
    ws.cell(row=row, column=11, value=item.descripcion if item is not None else "Sin ítem asignado")
    _style_range(ws, row, 1, 11, font=FONT_REGULAR)


def _write_auto_computo_row(
    ws: Any, row: int, cons_nombre: str, auto: ComponenteAutomatico
) -> None:
    dims = auto.dimensiones or {}
    subtipo = str(dims.get("subtipo") or "inferido")
    largo = dims.get("largo_m")
    ancho = dims.get("ancho_m")
    alto = dims.get("alto_m") if dims.get("alto_m") is not None else dims.get("profundidad_m")
    unidad = str(dims.get("unidad") or "u")
    codigo_ref = str(dims.get("item_codigo_referencia") or "—")

    ws.cell(row=row, column=1, value=cons_nombre)
    ws.cell(row=row, column=2, value="Automático").alignment = Alignment(horizontal="center")
    ws.cell(row=row, column=3, value=auto.tipo)
    ws.cell(row=row, column=4, value=subtipo)

    for col_idx, val in ((5, largo), (6, ancho), (7, alto)):
        c = ws.cell(row=row, column=col_idx, value=float(val) if val is not None else "—")
        if val is not None:
            c.number_format = FMT_DEC2
            c.alignment = Alignment(horizontal="right")
        else:
            c.alignment = Alignment(horizontal="center")

    c_cant = ws.cell(row=row, column=8, value=float(auto.cantidad))
    c_cant.number_format = FMT_DEC3
    ws.cell(row=row, column=9, value=unidad).alignment = Alignment(horizontal="center")
    ws.cell(row=row, column=10, value=codigo_ref).alignment = Alignment(horizontal="center")
    ws.cell(row=row, column=11, value=f"Estructura derivada ({auto.tipo}/{subtipo})")
    _style_range(ws, row, 1, 11, font=FONT_REGULAR, fill=FILL_SECONDARY)


def _build_materiales_corralon(
    ws: Any,
    lista: ListaMaterialesResponse,
) -> None:
    _configure_print(ws)
    ws.merge_cells("A1:L1")
    ws["A1"] = f"LISTA DE MATERIALES Y MANO DE OBRA (CORRALÓN) — {lista.proyecto_nombre.upper()}"
    ws["A1"].font = FONT_TITLE
    ws["A1"].fill = FILL_PRIMARY
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 26

    es_congelado = lista.estado == "cerrado"
    ws["A2"] = f"Fecha de precios: {lista.fecha_precios.strftime('%d/%m/%Y')} · Estado: {'Congelado (Snapshot)' if es_congelado else 'Vigente'}"
    ws["A2"].font = FONT_MUTED

    headers = [
        "Código",
        "Producto",
        "Categoría",
        "Cant. Técnica Neta",
        "Unidad",
        "Presentación Comercial",
        "Cant. x Pres.",
        "Cantidad a Comprar",
        "Precio Presentación",
        "Subtotal Compra",
        "Precio Snapshot",
        "Desglose de Origen",
    ]
    row = 4

    def _write_section(titulo: str, items: list[ListaMaterialItemResponse], subtotal: float) -> None:
        nonlocal row
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=12)
        ws.cell(row=row, column=1, value=titulo)
        _style_range(ws, row, 1, 12, font=FONT_HEADER, fill=FILL_HEADER_SUB)
        ws.row_dimensions[row].height = 20
        row += 1

        for col_idx, h in enumerate(headers, start=1):
            ws.cell(row=row, column=col_idx, value=h).alignment = Alignment(
                horizontal="right" if col_idx in {4, 7, 8, 9, 10} else ("center" if col_idx in {1, 3, 5, 11} else "left"),
                vertical="center",
            )
        _style_range(ws, row, 1, 12, font=FONT_HEADER, fill=FILL_PRIMARY)
        ws.row_dimensions[row].height = 20
        row += 1

        if not items:
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=12)
            ws.cell(row=row, column=1, value="Sin ítems computados en esta categoría.").font = FONT_MUTED
            row += 2
            return

        for item in items:
            origen_str = "; ".join(
                f"{o.descripcion_item}: {o.cantidad_tecnica:.2f} {o.unidad_calculo}"
                for o in item.desglose_origen
            )
            ws.cell(row=row, column=1, value=item.codigo or "—").alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=2, value=item.nombre)
            ws.cell(row=row, column=3, value=item.categoria).alignment = Alignment(horizontal="center")

            c_net = ws.cell(row=row, column=4, value=item.cantidad_tecnica_neta)
            c_net.number_format = FMT_DEC2
            ws.cell(row=row, column=5, value=item.unidad_calculo).alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=6, value=item.presentacion_comercial)

            c_cpres = ws.cell(row=row, column=7, value=item.cantidad_por_presentacion)
            c_cpres.number_format = FMT_DEC2

            c_buy = ws.cell(row=row, column=8, value=item.cantidad_a_comprar)
            c_buy.number_format = "#,##0" if item.categoria == "material" else FMT_DEC2
            c_buy.font = FONT_BOLD

            c_ppres = ws.cell(row=row, column=9, value=item.precio_presentacion)
            c_ppres.number_format = FMT_CURRENCY
            c_sub = ws.cell(row=row, column=10, value=item.subtotal_compra)
            c_sub.number_format = FMT_CURRENCY

            ws.cell(row=row, column=11, value="Congelado" if es_congelado else "Vigente").alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=12, value=origen_str or "—")
            _style_range(ws, row, 1, 12, font=FONT_REGULAR)
            ws.cell(row=row, column=8).font = FONT_BOLD
            row += 1

        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=9)
        ws.cell(row=row, column=1, value=f"SUBTOTAL {titulo.upper()}").alignment = Alignment(horizontal="right")
        c_s = ws.cell(row=row, column=10, value=subtotal)
        c_s.number_format = FMT_CURRENCY
        _style_range(ws, row, 1, 12, font=FONT_BOLD, fill=FILL_RUBRO)
        row += 2

    _write_section("Materiales comerciales (Corralón)", lista.materiales, lista.total_materiales)
    _write_section("Mano de Obra", lista.mano_de_obra, lista.total_mano_de_obra)
    if lista.equipos:
        _write_section("Equipos", lista.equipos, lista.total_equipos)

    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=9)
    ws.cell(row=row, column=1, value="TOTAL COMPRA DIRECTA (SIN FACTOR K)").alignment = Alignment(horizontal="right")
    c_tot = ws.cell(row=row, column=10, value=lista.total_general_compra)
    c_tot.number_format = FMT_CURRENCY
    _style_range(ws, row, 1, 12, font=FONT_HEADER, fill=FILL_PRIMARY)
    ws.row_dimensions[row].height = 24

    _autofit_columns(ws)
    ws.column_dimensions["L"].width = 48


def _build_advertencias_y_supuestos(
    ws: Any,
    presupuesto: PresupuestoResponse,
) -> None:
    _configure_print(ws)
    ws.merge_cells("A1:C1")
    ws["A1"] = f"ADVERTENCIAS TÉCNICAS Y SUPUESTOS CONSTRUCTIVOS — {presupuesto.proyecto_nombre.upper()}"
    ws["A1"].font = FONT_TITLE
    ws["A1"].fill = FILL_PRIMARY
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 26

    row = 3
    ws.cell(row=row, column=1, value="1. ADVERTENCIAS ACTIVAS DEL PROYECTO").font = FONT_SUBTITLE
    row += 1

    for col_idx, h in enumerate(("Severidad", "Tipo", "Mensaje"), start=1):
        ws.cell(row=row, column=col_idx, value=h)
    _style_range(ws, row, 1, 3, font=FONT_HEADER, fill=FILL_PRIMARY)
    row += 1

    if not presupuesto.advertencias:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
        ws.cell(row=row, column=1, value="No se registran advertencias activas para este proyecto.")
        _style_range(ws, row, 1, 3, font=FONT_MUTED)
        row += 1
    else:
        for adv in presupuesto.advertencias:
            fill_color = (
                COLOR_WARN_HIGH
                if adv.nivel == "alta"
                else (COLOR_WARN_MED if adv.nivel == "warning" else COLOR_WARN_INFO)
            )
            fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
            ws.cell(row=row, column=1, value=adv.nivel.upper()).alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=2, value=adv.tipo)
            c_msg = ws.cell(row=row, column=3, value=adv.mensaje)
            c_msg.alignment = Alignment(wrap_text=True)
            _style_range(ws, row, 1, 3, font=FONT_REGULAR, fill=fill)
            row += 1

    row += 2
    ws.cell(row=row, column=1, value="2. SUPUESTOS CONSTRUCTIVOS APLICADOS POR EL MOTOR").font = FONT_SUBTITLE
    row += 1

    for col_idx, h in enumerate(("Parámetro", "Valor aplicado", "Criterio técnico"), start=1):
        ws.cell(row=row, column=col_idx, value=h)
    _style_range(ws, row, 1, 3, font=FONT_HEADER, fill=FILL_HEADER_SUB)
    row += 1

    supuestos = [
        ("Luz máxima entre columnas", f"{MAX_PANEL_SPAN:.2f} m", "Inserción automática de columnas intermedias equiespaciadas en tramos mayores."),
        ("Sección mínima de columna H°A°", f"{MIN_COLUMN_SECTION:.2f} × {MIN_COLUMN_SECTION:.2f} m", "Adaptada al espesor del muro incidente si supera el mínimo."),
        ("Altura estándar de muro", f"{DEFAULT_WALL_HEIGHT:.2f} m", "Valor por defecto cuando el usuario no indica otra altura."),
        ("Altura de viga de encadenado", f"{BEAM_HEIGHT:.2f} m", "Viga superior continua sobre muros portantes (espesor muro × 0,20 m)."),
        ("Apoyo mínimo de dintel", f"+{LINTEL_SUPPORT_TOTAL:.2f} m totales", "0,20 m de apoyo a cada lado sobre aberturas en muros portantes."),
        ("Cimiento corrido", f"Espesor + {FOUNDATION_EXTRA_WIDTH:.2f} m × {FOUNDATION_DEPTH:.2f} m prof.", "Zapata corrida bajo traza de muros portantes."),
        ("Capa aisladora horizontal", "Largo × Espesor (m²)", "Derivada automáticamente sobre cimiento en muros portantes (criterio Chandías)."),
        ("Tabiques no portantes", f"Espesor <= {NON_STRUCTURAL_MAX_THICKNESS:.2f} m o liviano", "No generan columnas, vigas, cimientos ni capa aisladora."),
        ("Tolerancia de fusión de vértices", f"{VERTEX_TOLERANCE:.2f} m", "Unifica esquinas, encuentros en T y cruces en X en el grafo planar."),
        ("Umbral alerta vano largo", f"> {MAX_SPAN_WARNING:.2f} m", "Alerta obligatoria en aberturas o luz menor de losas/techos."),
    ]
    for param, valor, criterio in supuestos:
        ws.cell(row=row, column=1, value=param).font = FONT_BOLD
        ws.cell(row=row, column=2, value=valor).alignment = Alignment(horizontal="center")
        ws.cell(row=row, column=3, value=criterio).alignment = Alignment(wrap_text=True)
        _style_range(ws, row, 1, 3, font=FONT_REGULAR)
        ws.cell(row=row, column=1).font = FONT_BOLD
        row += 1

    row += 2
    ws.merge_cells(start_row=row, start_column=1, end_row=row + 1, end_column=3)
    nota = ws.cell(
        row=row,
        column=1,
        value=(
            "NOTA LEGAL Y TÉCNICA: El presente cómputo métrico, la inferencia estructural automática y el "
            "presupuesto estimativo son de carácter preliminar y orientativo. No reemplazan el proyecto "
            "ejecutivo, el cálculo estructural reglamentario (CIRSOC) ni la verificación por un profesional "
            "matriculado habilitado."
        ),
    )
    nota.font = FONT_MUTED
    nota.alignment = Alignment(wrap_text=True, vertical="center")
    _style_range(ws, row, 1, 3, font=FONT_MUTED, fill=FILL_RUBRO)
    _style_range(ws, row + 1, 1, 3, font=FONT_MUTED, fill=FILL_RUBRO)

    _autofit_columns(ws)
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 26
    ws.column_dimensions["C"].width = 72


def generar_excel_presupuesto(
    proyecto: Proyecto,
    presupuesto: PresupuestoResponse,
    lista_materiales: ListaMaterialesResponse,
    fecha_emision: date | None = None,
) -> bytes:
    """Construye el archivo .xlsx completo (4 hojas) y devuelve sus bytes en memoria."""
    emision = fecha_emision or date.today()
    wb = Workbook()

    ws_resumen = wb.active
    _build_resumen_y_presupuesto(ws_resumen, proyecto, presupuesto, emision)

    ws_computo = wb.create_sheet(title="Cómputo Detallado")
    _build_computo_detallado(ws_computo, proyecto)

    ws_materiales = wb.create_sheet(title="Materiales (Corralón)")
    _build_materiales_corralon(ws_materiales, lista_materiales)

    ws_adv = wb.create_sheet(title="Advertencias y Supuestos")
    _build_advertencias_y_supuestos(ws_adv, presupuesto)

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
