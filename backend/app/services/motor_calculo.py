"""Motor de cómputo geométrico, inferencia estructural automática y advertencias."""

from dataclasses import dataclass, field
import math
from typing import Any
import uuid

from sqlalchemy.orm import Session

from app.models import (
    Advertencia,
    Componente,
    ComponenteAutomatico,
    Construccion,
    ItemPresupuesto,
    Proyecto,
)
from app.services.factor_k_calculator import FactorKCalculatorService

# ── Constantes configurables (metros reales) ───────────────────────
VERTEX_TOLERANCE: float = 0.15
MAX_PANEL_SPAN: float = 3.0
DEFAULT_WALL_HEIGHT: float = 2.80
DEFAULT_WALL_THICKNESS: float = 0.15
MIN_COLUMN_SECTION: float = 0.15
BEAM_HEIGHT: float = 0.20
LINTEL_SUPPORT_TOTAL: float = 0.40
FOUNDATION_EXTRA_WIDTH: float = 0.15
FOUNDATION_DEPTH: float = 0.60
NON_STRUCTURAL_MAX_THICKNESS: float = 0.10

MAX_SPAN_WARNING: float = 5.0
MIN_WALL_HEIGHT_WARNING: float = 2.0
MAX_WALL_HEIGHT_WARNING: float = 4.5
MIN_WALL_THICKNESS_WARNING: float = 0.08

WALL_TYPES = frozenset({"pared", "muro", "tabique"})
NON_STRUCTURAL_WALL_TYPES = frozenset({"tabique"})
NON_STRUCTURAL_SYSTEMS = frozenset(
    {"durlock", "tabique_liviano", "no_portante", "seco", "placa_yeso"}
)
OPENING_TYPES = frozenset({"puerta", "ventana", "abertura"})
SLAB_ROOF_TYPES = frozenset({"losa", "techo", "cubierta"})
SURFACE_TYPES = frozenset(
    {
        "piso",
        "contrapiso",
        "techo",
        "losa",
        "baño",
        "bano",
        "cocina",
        "pileta",
        "garage",
        "quincho",
        "cubierta",
        "carpeta",
    }
)
STAIR_TYPES = frozenset({"escalera"})

UNIT_COUNT = frozenset({"u", "un", "un.", "unidad", "unidades", "gl", "global"})
UNIT_VOLUME = frozenset({"m3", "m³"})
UNIT_LINEAR = frozenset({"m", "ml"})
UNIT_AREA = frozenset({"m2", "m²"})

ADVERTENCIA_NIVEL_MAP: dict[str, str] = {
    "vano_largo": "alta",
    "fuera_de_rango": "warning",
    "sin_precio": "warning",
    "sin_item": "info",
    "imprevistos": "info",
}


# ── Tipos puros para cálculo geométrico ────────────────────────────
@dataclass(frozen=True)
class WallInput:
    id: str
    x1: float | None
    y1: float | None
    x2: float | None
    y2: float | None
    largo: float
    alto: float
    espesor: float
    sistema_constructivo: str = "mamposteria"
    tipo: str = "pared"

    @property
    def has_coords(self) -> bool:
        return (
            self.x1 is not None
            and self.y1 is not None
            and self.x2 is not None
            and self.y2 is not None
        )

    @property
    def es_portante(self) -> bool:
        return es_muro_portante(self.tipo, self.sistema_constructivo, self.espesor)


@dataclass(frozen=True)
class OpeningInput:
    id: str
    tipo: str
    muro_id: str | None
    offset: float | None
    ancho: float
    alto: float


@dataclass(frozen=True)
class AutoComponentSpec:
    tipo: str
    subtipo: str
    cantidad: float
    unidad: str
    dimensiones: dict[str, Any]


@dataclass
class _VertexNode:
    points: list[tuple[float, float]] = field(default_factory=list)
    heights: list[float] = field(default_factory=list)
    thicknesses: list[float] = field(default_factory=list)
    wall_ids: set[str] = field(default_factory=set)

    @property
    def x(self) -> float:
        return sum(p[0] for p in self.points) / len(self.points)

    @property
    def y(self) -> float:
        return sum(p[1] for p in self.points) / len(self.points)


@dataclass(frozen=True)
class EstructuraInferida:
    componentes: list[AutoComponentSpec]


# ── Helpers numéricos, geométricos y fórmula de mampuestos ─────────
def _as_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _distance(ax: float, ay: float, bx: float, by: float) -> float:
    return math.hypot(bx - ax, by - ay)


def _extract_wall_coords(
    posicion_canvas: dict[str, Any] | None,
) -> tuple[float, float, float, float] | None:
    if not isinstance(posicion_canvas, dict):
        return None
    x1 = _as_float(posicion_canvas.get("x1"))
    y1 = _as_float(posicion_canvas.get("y1"))
    x2 = _as_float(posicion_canvas.get("x2"))
    y2 = _as_float(posicion_canvas.get("y2"))
    if x1 is None or y1 is None or x2 is None or y2 is None:
        return None
    return x1, y1, x2, y2


def es_muro_portante(
    tipo: str | None,
    sistema_constructivo: str | None,
    espesor: float | None,
) -> bool:
    """Determina si un muro requiere estructura de H°A°, cimiento y capa aisladora."""
    tipo_norm = (tipo or "").strip().lower()
    sistema_norm = (sistema_constructivo or "mamposteria").strip().lower()

    if tipo_norm in NON_STRUCTURAL_WALL_TYPES:
        return False
    if sistema_norm in NON_STRUCTURAL_SYSTEMS:
        return False
    if espesor is not None and espesor <= NON_STRUCTURAL_MAX_THICKNESS + 1e-9:
        return False
    return True


def calcular_ladrillos_por_m2(
    largo_cm: float,
    alto_cm: float,
    junta_cm: float = 1.5,
    desperdicio_pct: float = 5.0,
    doble_hoja: bool = False,
) -> dict[str, float]:
    """Fórmula geométrica auditable de mampuestos por m²: 1 / ((L + j) * (H + j)) * (1 + d)."""
    if largo_cm <= 0 or alto_cm <= 0:
        raise ValueError("largo_cm y alto_cm deben ser mayores que cero.")
    if junta_cm < 0 or desperdicio_pct < 0:
        raise ValueError("junta_cm y desperdicio_pct no pueden ser negativos.")

    l_m = largo_cm / 100.0
    h_m = alto_cm / 100.0
    j_m = junta_cm / 100.0
    hojas = 2.0 if doble_hoja else 1.0

    teorico_m2 = (1.0 / ((l_m + j_m) * (h_m + j_m))) * hojas
    real_m2 = teorico_m2 * (1.0 + desperdicio_pct / 100.0)
    return {
        "teorico_m2": round(teorico_m2, 4),
        "real_m2": round(real_m2, 4),
    }


def sincronizar_largo_muro(
    posicion_canvas: dict[str, Any] | None,
    largo: float | None,
) -> float | None:
    """Sincroniza el largo del muro desde sus coordenadas en metros cuando existen."""
    coords = _extract_wall_coords(posicion_canvas)
    if coords is not None:
        x1, y1, x2, y2 = coords
        return round(math.hypot(x2 - x1, y2 - y1), 4)
    return round(largo, 4) if largo is not None else None


def nivel_advertencia(tipo: str) -> str:
    """Deriva el nivel de severidad a partir del tipo de advertencia."""
    return ADVERTENCIA_NIVEL_MAP.get(tipo, "info")


# ── 1. Cómputo de total_calculado por componente manual ────────────
def calcular_total_componente(
    tipo: str,
    ancho: float | None,
    largo: float | None,
    alto: float | None,
    posicion_canvas: dict[str, Any] | None = None,
    aberturas_en_muro: list[tuple[float, float]] | None = None,
    unidad_item: str | None = None,
) -> float | None:
    """Calcula la magnitud neta de un componente manual en metros reales o unidad del catálogo."""
    tipo_norm = (tipo or "").strip().lower()
    unidad_norm = (unidad_item or "").strip().lower()

    if tipo_norm in WALL_TYPES:
        largo_efectivo = sincronizar_largo_muro(posicion_canvas, largo)
        if largo_efectivo is None or largo_efectivo < 0:
            return None
        if unidad_norm in UNIT_LINEAR:
            return round(largo_efectivo, 3)
        if alto is None or alto < 0:
            return None
        superficie_bruta = largo_efectivo * alto
        descuento = 0.0
        if aberturas_en_muro:
            for ab_ancho, ab_alto in aberturas_en_muro:
                if ab_ancho > 0 and ab_alto > 0:
                    descuento += ab_ancho * ab_alto
        superficie_neta = max(0.0, superficie_bruta - descuento)
        if unidad_norm in UNIT_VOLUME and ancho is not None and ancho > 0:
            return round(superficie_neta * ancho, 3)
        return round(superficie_neta, 3)

    if tipo_norm in OPENING_TYPES:
        ancho_efectivo = ancho if ancho is not None else largo
        if unidad_norm in UNIT_COUNT:
            return 1.0
        if ancho_efectivo is not None and alto is not None:
            return round(max(0.0, ancho_efectivo * alto), 3)
        if ancho_efectivo is not None:
            return round(max(0.0, ancho_efectivo), 3)
        return 1.0

    if tipo_norm in SURFACE_TYPES:
        pos = posicion_canvas if isinstance(posicion_canvas, dict) else {}
        ancho_ef = ancho if ancho is not None else _as_float(pos.get("ancho"))
        largo_ef = largo if largo is not None else _as_float(pos.get("largo"))
        if unidad_norm in UNIT_COUNT:
            return 1.0
        if ancho_ef is None or largo_ef is None:
            return None
        area = max(0.0, ancho_ef * largo_ef)
        if unidad_norm in UNIT_VOLUME and alto is not None and alto > 0:
            return round(area * alto, 3)
        return round(area, 3)

    if tipo_norm in STAIR_TYPES:
        pos = posicion_canvas if isinstance(posicion_canvas, dict) else {}
        ancho_ef = ancho if ancho is not None else _as_float(pos.get("ancho"))
        largo_ef = largo if largo is not None else _as_float(pos.get("largo"))
        if unidad_norm in UNIT_COUNT:
            return 1.0
        if unidad_norm in UNIT_VOLUME and ancho_ef and largo_ef and alto:
            return round(max(0.0, ancho_ef * largo_ef * alto), 3)
        if unidad_norm in UNIT_LINEAR and largo_ef is not None:
            return round(max(0.0, largo_ef), 3)
        if ancho_ef is not None and largo_ef is not None:
            return round(max(0.0, ancho_ef * largo_ef), 3)
        if alto is not None:
            return round(max(0.0, alto), 3)
        return None

    # Fallback genérico para tipos personalizados
    if unidad_norm in UNIT_COUNT:
        return 1.0
    if unidad_norm in UNIT_VOLUME and ancho is not None and largo is not None and alto is not None:
        return round(max(0.0, ancho * largo * alto), 3)
    if unidad_norm in UNIT_LINEAR and largo is not None:
        return round(max(0.0, largo), 3)
    if ancho is not None and largo is not None:
        return round(max(0.0, ancho * largo), 3)
    if largo is not None and alto is not None:
        return round(max(0.0, largo * alto), 3)
    if largo is not None:
        return round(max(0.0, largo), 3)
    return None


def _aberturas_por_muro(componentes: list[Componente]) -> dict[str, list[tuple[float, float]]]:
    agrupadas: dict[str, list[tuple[float, float]]] = {}
    for comp in componentes:
        if (comp.tipo or "").strip().lower() not in OPENING_TYPES:
            continue
        pos = comp.posicion_canvas if isinstance(comp.posicion_canvas, dict) else None
        muro_id = pos.get("muro_id") if pos else None
        if not muro_id:
            continue
        ab_ancho = comp.ancho if comp.ancho is not None else comp.largo
        ab_alto = comp.alto
        if ab_ancho is not None and ab_alto is not None and ab_ancho > 0 and ab_alto > 0:
            agrupadas.setdefault(str(muro_id), []).append((float(ab_ancho), float(ab_alto)))
    return agrupadas


def recalcular_totales_construccion(construccion: Construccion) -> int:
    """Sincroniza largos de muros y actualiza total_calculado de todos los componentes manuales."""
    componentes = list(construccion.componentes)
    aberturas_map = _aberturas_por_muro(componentes)
    actualizados = 0

    for comp in componentes:
        tipo_norm = (comp.tipo or "").strip().lower()
        if tipo_norm in WALL_TYPES:
            largo_sync = sincronizar_largo_muro(comp.posicion_canvas, comp.largo)
            if largo_sync is not None:
                comp.largo = largo_sync
        unidad_item = comp.item.unidad if comp.item is not None else None
        comp.total_calculado = calcular_total_componente(
            tipo=comp.tipo,
            ancho=comp.ancho,
            largo=comp.largo,
            alto=comp.alto,
            posicion_canvas=comp.posicion_canvas,
            aberturas_en_muro=aberturas_map.get(str(comp.id)),
            unidad_item=unidad_item,
        )
        actualizados += 1

    return actualizados


def actualizar_total_componente_y_relacionados(
    db: Session,
    construccion: Construccion,
    componente: Componente | None = None,
    muro_ids_afectados: set[str] | None = None,
) -> None:
    """Actualiza total_calculado del componente modificado y de muros afectados por aberturas."""
    componentes = (
        db.query(Componente)
        .filter(Componente.construccion_id == construccion.id)
        .all()
    )
    aberturas_map = _aberturas_por_muro(componentes)
    objetivos: set[str] = set(muro_ids_afectados or set())
    if componente is not None:
        objetivos.add(str(componente.id))
        if (componente.tipo or "").strip().lower() in OPENING_TYPES and isinstance(
            componente.posicion_canvas, dict
        ):
            muro_id = componente.posicion_canvas.get("muro_id")
            if muro_id:
                objetivos.add(str(muro_id))

    for comp in componentes:
        if objetivos and str(comp.id) not in objetivos:
            continue
        if (comp.tipo or "").strip().lower() in WALL_TYPES:
            largo_sync = sincronizar_largo_muro(comp.posicion_canvas, comp.largo)
            if largo_sync is not None:
                comp.largo = largo_sync
        unidad_item = comp.item.unidad if comp.item is not None else None
        comp.total_calculado = calcular_total_componente(
            tipo=comp.tipo,
            ancho=comp.ancho,
            largo=comp.largo,
            alto=comp.alto,
            posicion_canvas=comp.posicion_canvas,
            aberturas_en_muro=aberturas_map.get(str(comp.id)),
            unidad_item=unidad_item,
        )


# ── 2. Inferencia estructural automática (grafo planar en metros) ──
def _project_point_to_segment(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float
) -> tuple[float, float, float, float]:
    """Proyecta un punto sobre un segmento; devuelve (proj_x, proj_y, ratio, dist)."""
    dx = x2 - x1
    dy = y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq <= 1e-12:
        return x1, y1, 0.0, _distance(px, py, x1, y1)
    ratio = ((px - x1) * dx + (py - y1) * dy) / len_sq
    ratio_clamped = max(0.0, min(1.0, ratio))
    proj_x = x1 + ratio_clamped * dx
    proj_y = y1 + ratio_clamped * dy
    return proj_x, proj_y, ratio_clamped, _distance(px, py, proj_x, proj_y)


def _segment_intersection(
    ax1: float,
    ay1: float,
    ax2: float,
    ay2: float,
    bx1: float,
    by1: float,
    bx2: float,
    by2: float,
) -> tuple[float, float, float, float] | None:
    """Intersección estricta interior entre dos segmentos; devuelve (x, y, t_a, t_b)."""
    r_x, r_y = ax2 - ax1, ay2 - ay1
    s_x, s_y = bx2 - bx1, by2 - by1
    denom = r_x * s_y - r_y * s_x
    if abs(denom) <= 1e-9:
        return None
    qp_x, qp_y = bx1 - ax1, by1 - ay1
    t = (qp_x * s_y - qp_y * s_x) / denom
    u = (qp_x * r_y - qp_y * r_x) / denom
    eps = 1e-4
    if eps < t < 1.0 - eps and eps < u < 1.0 - eps:
        return ax1 + t * r_x, ay1 + t * r_y, t, u
    return None


def _split_walls_at_junctions(
    walls: list[WallInput],
    vertex_tolerance: float,
) -> list[tuple[WallInput, float, float, float, float]]:
    """Divide tramos de muro en encuentros en T o cruces en X para el grafo planar."""
    split_ratios: dict[str, list[float]] = {w.id: [0.0, 1.0] for w in walls}

    for i, wall_a in enumerate(walls):
        if not wall_a.has_coords or wall_a.largo <= 1e-6:
            continue
        ax1, ay1, ax2, ay2 = wall_a.x1, wall_a.y1, wall_a.x2, wall_a.y2
        assert ax1 is not None and ay1 is not None and ax2 is not None and ay2 is not None

        for j, wall_b in enumerate(walls):
            if i == j or not wall_b.has_coords or wall_b.largo <= 1e-6:
                continue
            bx1, by1, bx2, by2 = wall_b.x1, wall_b.y1, wall_b.x2, wall_b.y2
            assert bx1 is not None and by1 is not None and bx2 is not None and by2 is not None

            # Encuentros en T: extremos de wall_b sobre interior de wall_a
            for px, py in ((bx1, by1), (bx2, by2)):
                _, _, ratio, dist = _project_point_to_segment(px, py, ax1, ay1, ax2, ay2)
                if dist <= vertex_tolerance:
                    dist_start = ratio * wall_a.largo
                    dist_end = (1.0 - ratio) * wall_a.largo
                    if dist_start > vertex_tolerance and dist_end > vertex_tolerance:
                        split_ratios[wall_a.id].append(ratio)

            # Cruces en X (solo una vez por par i < j)
            if i < j:
                cross = _segment_intersection(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2)
                if cross is not None:
                    _, _, t_a, t_b = cross
                    if (
                        t_a * wall_a.largo > vertex_tolerance
                        and (1.0 - t_a) * wall_a.largo > vertex_tolerance
                    ):
                        split_ratios[wall_a.id].append(t_a)
                    if (
                        t_b * wall_b.largo > vertex_tolerance
                        and (1.0 - t_b) * wall_b.largo > vertex_tolerance
                    ):
                        split_ratios[wall_b.id].append(t_b)

    subsegments: list[tuple[WallInput, float, float, float, float]] = []
    for wall in walls:
        if not wall.has_coords or wall.largo <= 1e-6:
            continue
        assert wall.x1 is not None and wall.y1 is not None and wall.x2 is not None and wall.y2 is not None
        ratios = sorted(split_ratios[wall.id])
        clean_ratios: list[float] = [ratios[0]]
        for r in ratios[1:]:
            if (r - clean_ratios[-1]) * wall.largo > vertex_tolerance:
                clean_ratios.append(r)
        if clean_ratios[-1] < 1.0:
            clean_ratios[-1] = 1.0

        dx = wall.x2 - wall.x1
        dy = wall.y2 - wall.y1
        for k in range(len(clean_ratios) - 1):
            r0, r1 = clean_ratios[k], clean_ratios[k + 1]
            sx1 = wall.x1 + r0 * dx
            sy1 = wall.y1 + r0 * dy
            sx2 = wall.x1 + r1 * dx
            sy2 = wall.y1 + r1 * dy
            if _distance(sx1, sy1, sx2, sy2) > 1e-4:
                subsegments.append((wall, sx1, sy1, sx2, sy2))

    return subsegments


def inferir_estructura_desde_geometria(
    walls: list[WallInput],
    openings: list[OpeningInput],
    vertex_tolerance: float = VERTEX_TOLERANCE,
    max_panel_span: float = MAX_PANEL_SPAN,
    foundation_depth: float = FOUNDATION_DEPTH,
    beam_height: float = BEAM_HEIGHT,
    incluir_capa_aisladora: bool = True,
) -> EstructuraInferida:
    """Infiere columnas, vigas, dinteles, cimientos y capa aisladora solo sobre muros portantes."""
    resultado: list[AutoComponentSpec] = []

    # Solo muros portantes/estructurales derivan H°A°, cimientos y capa aisladora
    structural_walls = [w for w in walls if w.es_portante and w.largo > 1e-4]
    structural_by_id = {w.id: w for w in structural_walls}
    walls_with_coords = [w for w in structural_walls if w.has_coords]
    walls_without_coords = [w for w in structural_walls if not w.has_coords]

    # ── 1) Grafo planar de muros portantes con coordenadas ─────────
    subsegments = _split_walls_at_junctions(walls_with_coords, vertex_tolerance)
    vertices: list[_VertexNode] = []

    def _register_vertex(px: float, py: float, wall: WallInput) -> _VertexNode:
        for node in vertices:
            if _distance(node.x, node.y, px, py) <= vertex_tolerance:
                node.points.append((px, py))
                node.heights.append(wall.alto)
                node.thicknesses.append(wall.espesor)
                node.wall_ids.add(wall.id)
                return node
        node = _VertexNode(
            points=[(px, py)],
            heights=[wall.alto],
            thicknesses=[wall.espesor],
            wall_ids={wall.id},
        )
        vertices.append(node)
        return node

    subsegment_nodes: list[tuple[WallInput, _VertexNode, _VertexNode]] = []
    for wall, sx1, sy1, sx2, sy2 in subsegments:
        n1 = _register_vertex(sx1, sy1, wall)
        n2 = _register_vertex(sx2, sy2, wall)
        if n1 is not n2:
            subsegment_nodes.append((wall, n1, n2))

    # Columnas en vértices del grafo (esquinas, T, cruces, extremos libres)
    column_coords: list[tuple[float, float]] = []
    for node in vertices:
        cx = round(node.x, 4)
        cy = round(node.y, 4)
        alto = round(max(node.heights) if node.heights else DEFAULT_WALL_HEIGHT, 3)
        seccion = round(
            max(
                MIN_COLUMN_SECTION,
                max(node.thicknesses) if node.thicknesses else DEFAULT_WALL_THICKNESS,
            ),
            3,
        )
        volumen = round(seccion * seccion * alto, 4)
        column_coords.append((cx, cy))
        resultado.append(
            AutoComponentSpec(
                tipo="columna",
                subtipo="vertice",
                cantidad=volumen,
                unidad="m3",
                dimensiones={
                    "subtipo": "vertice",
                    "ancho_m": seccion,
                    "largo_m": seccion,
                    "alto_m": alto,
                    "volumen_m3": volumen,
                    "unidad": "m3",
                    "muro_ids": sorted(node.wall_ids),
                    "posicion_canvas": {"x": cx, "y": cy},
                    "item_codigo_referencia": "3.08",
                },
            )
        )

    # Columnas intermedias equiespaciadas cuando un tramo supera MAX_PANEL_SPAN
    for wall, n1, n2 in subsegment_nodes:
        span = _distance(n1.x, n1.y, n2.x, n2.y)
        if span > max_panel_span + 1e-6:
            num_panels = math.ceil(span / max_panel_span)
            seccion = round(max(MIN_COLUMN_SECTION, wall.espesor), 3)
            alto = round(wall.alto, 3)
            volumen = round(seccion * seccion * alto, 4)
            for idx in range(1, num_panels):
                t = idx / num_panels
                ix = round(n1.x + (n2.x - n1.x) * t, 4)
                iy = round(n1.y + (n2.y - n1.y) * t, 4)
                if any(_distance(ix, iy, ex, ey) <= vertex_tolerance for ex, ey in column_coords):
                    continue
                column_coords.append((ix, iy))
                resultado.append(
                    AutoComponentSpec(
                        tipo="columna",
                        subtipo="intermedia",
                        cantidad=volumen,
                        unidad="m3",
                        dimensiones={
                            "subtipo": "intermedia",
                            "ancho_m": seccion,
                            "largo_m": seccion,
                            "alto_m": alto,
                            "volumen_m3": volumen,
                            "unidad": "m3",
                            "muro_ids": [wall.id],
                            "posicion_canvas": {"x": ix, "y": iy},
                            "item_codigo_referencia": "3.08",
                        },
                    )
                )

    # Columnas para muros portantes sin coordenadas de canvas (fallback API)
    for wall in walls_without_coords:
        num_panels = max(1, math.ceil(wall.largo / max_panel_span))
        num_cols = num_panels + 1
        seccion = round(max(MIN_COLUMN_SECTION, wall.espesor), 3)
        alto = round(wall.alto, 3)
        volumen = round(seccion * seccion * alto, 4)
        for idx in range(num_cols):
            subtipo = "vertice" if idx in {0, num_cols - 1} else "intermedia"
            resultado.append(
                AutoComponentSpec(
                    tipo="columna",
                    subtipo=subtipo,
                    cantidad=volumen,
                    unidad="m3",
                    dimensiones={
                        "subtipo": subtipo,
                        "ancho_m": seccion,
                        "largo_m": seccion,
                        "alto_m": alto,
                        "volumen_m3": volumen,
                        "unidad": "m3",
                        "muro_ids": [wall.id],
                        "posicion_canvas": None,
                        "item_codigo_referencia": "3.08",
                    },
                )
            )

    # ── 2) Vigas de encadenado, cimientos corridos y capa aisladora ─
    for wall in structural_walls:
        largo = round(wall.largo, 3)
        espesor = round(max(MIN_WALL_THICKNESS_WARNING, wall.espesor), 3)
        pos_segmento: dict[str, float] | None = (
            {
                "x1": round(wall.x1, 4),
                "y1": round(wall.y1, 4),
                "x2": round(wall.x2, 4),
                "y2": round(wall.y2, 4),
            }
            if wall.has_coords
            and wall.x1 is not None
            and wall.y1 is not None
            and wall.x2 is not None
            and wall.y2 is not None
            else None
        )

        # Viga de encadenado superior
        viga_vol = round(largo * espesor * beam_height, 4)
        resultado.append(
            AutoComponentSpec(
                tipo="viga",
                subtipo="encadenado",
                cantidad=largo,
                unidad="ml",
                dimensiones={
                    "subtipo": "encadenado",
                    "largo_m": largo,
                    "ancho_m": espesor,
                    "alto_m": round(beam_height, 3),
                    "volumen_m3": viga_vol,
                    "unidad": "ml",
                    "muro_id": wall.id,
                    "posicion_canvas": pos_segmento,
                    "item_codigo_referencia": "3.16",
                },
            )
        )

        # Cimiento corrido bajo la traza del muro portante
        ancho_cimiento = round(espesor + FOUNDATION_EXTRA_WIDTH, 3)
        cimiento_vol = round(largo * ancho_cimiento * foundation_depth, 4)
        resultado.append(
            AutoComponentSpec(
                tipo="cimiento",
                subtipo="cimiento_corrido",
                cantidad=largo,
                unidad="ml",
                dimensiones={
                    "subtipo": "cimiento_corrido",
                    "largo_m": largo,
                    "ancho_m": ancho_cimiento,
                    "profundidad_m": round(foundation_depth, 3),
                    "volumen_m3": cimiento_vol,
                    "unidad": "ml",
                    "muro_id": wall.id,
                    "posicion_canvas": pos_segmento,
                    "item_codigo_referencia": "3.01",
                },
            )
        )

        # Capa aisladora horizontal sobre cimiento (criterio de Chandías)
        if incluir_capa_aisladora:
            sup_capa = round(largo * espesor, 4)
            resultado.append(
                AutoComponentSpec(
                    tipo="capa_aisladora",
                    subtipo="horizontal",
                    cantidad=sup_capa,
                    unidad="m2",
                    dimensiones={
                        "subtipo": "horizontal",
                        "largo_m": largo,
                        "ancho_m": espesor,
                        "superficie_m2": sup_capa,
                        "unidad": "m2",
                        "muro_id": wall.id,
                        "posicion_canvas": pos_segmento,
                        "item_codigo_referencia": "5.01",
                    },
                )
            )

    # ── 3) Refuerzos de dintel sobre aberturas en muros portantes ──
    for opening in openings:
        if not opening.muro_id or opening.ancho <= 0:
            continue
        wall = structural_by_id.get(opening.muro_id)
        if wall is None or wall.largo <= 1e-4:
            continue
        largo_dintel = round(min(wall.largo, opening.ancho + LINTEL_SUPPORT_TOTAL), 3)
        espesor = round(max(MIN_WALL_THICKNESS_WARNING, wall.espesor), 3)
        dintel_vol = round(largo_dintel * espesor * beam_height, 4)

        pos_dintel: dict[str, float] | None = None
        if (
            wall.has_coords
            and wall.x1 is not None
            and wall.y1 is not None
            and wall.x2 is not None
            and wall.y2 is not None
        ):
            ux = (wall.x2 - wall.x1) / wall.largo
            uy = (wall.y2 - wall.y1) / wall.largo
            offset = opening.offset if opening.offset is not None else wall.largo / 2.0
            half = largo_dintel / 2.0
            start_d = max(0.0, min(wall.largo - largo_dintel, offset - half))
            end_d = min(wall.largo, start_d + largo_dintel)
            pos_dintel = {
                "x1": round(wall.x1 + ux * start_d, 4),
                "y1": round(wall.y1 + uy * start_d, 4),
                "x2": round(wall.x1 + ux * end_d, 4),
                "y2": round(wall.y1 + uy * end_d, 4),
            }

        resultado.append(
            AutoComponentSpec(
                tipo="viga",
                subtipo="dintel",
                cantidad=largo_dintel,
                unidad="ml",
                dimensiones={
                    "subtipo": "dintel",
                    "largo_m": largo_dintel,
                    "ancho_m": espesor,
                    "alto_m": round(beam_height, 3),
                    "volumen_m3": dintel_vol,
                    "unidad": "ml",
                    "muro_id": wall.id,
                    "abertura_id": opening.id,
                    "ancho_abertura_m": round(opening.ancho, 3),
                    "posicion_canvas": pos_dintel,
                    "item_codigo_referencia": "4.08",
                },
            )
        )

    return EstructuraInferida(componentes=resultado)


def _construir_inputs_construccion(
    construccion: Construccion,
) -> tuple[list[WallInput], list[OpeningInput]]:
    walls: list[WallInput] = []
    openings: list[OpeningInput] = []

    for comp in construccion.componentes:
        tipo_norm = (comp.tipo or "").strip().lower()
        if tipo_norm in WALL_TYPES:
            coords = _extract_wall_coords(comp.posicion_canvas)
            largo = sincronizar_largo_muro(comp.posicion_canvas, comp.largo) or 0.0
            alto = (
                float(comp.alto)
                if comp.alto is not None and comp.alto > 0
                else DEFAULT_WALL_HEIGHT
            )
            espesor = (
                float(comp.ancho)
                if comp.ancho is not None and comp.ancho > 0
                else DEFAULT_WALL_THICKNESS
            )
            walls.append(
                WallInput(
                    id=str(comp.id),
                    x1=coords[0] if coords else None,
                    y1=coords[1] if coords else None,
                    x2=coords[2] if coords else None,
                    y2=coords[3] if coords else None,
                    largo=largo,
                    alto=alto,
                    espesor=espesor,
                    sistema_constructivo=comp.sistema_constructivo or "mamposteria",
                    tipo=tipo_norm,
                )
            )
        elif tipo_norm in OPENING_TYPES:
            pos = comp.posicion_canvas if isinstance(comp.posicion_canvas, dict) else {}
            muro_id = str(pos["muro_id"]) if pos.get("muro_id") else None
            offset = _as_float(pos.get("offset"))
            ancho = comp.ancho if comp.ancho is not None else (comp.largo or 0.0)
            alto = comp.alto if comp.alto is not None else 0.0
            openings.append(
                OpeningInput(
                    id=str(comp.id),
                    tipo=tipo_norm,
                    muro_id=muro_id,
                    offset=offset,
                    ancho=float(ancho),
                    alto=float(alto),
                )
            )

    return walls, openings


# ── 3. Evaluación de Advertencias del proyecto ─────────────────────
def evaluar_advertencias_proyecto(
    proyecto: Proyecto,
) -> list[tuple[str, str]]:
    """Evalúa y devuelve pares (tipo, mensaje) para las advertencias del proyecto."""
    advertencias: list[tuple[str, str]] = []

    for construccion in proyecto.construcciones:
        nombre_c = construccion.nombre

        for comp in construccion.componentes:
            tipo_norm = (comp.tipo or "").strip().lower()

            # Vano excesivo en aberturas (> 5.0 m)
            if tipo_norm in OPENING_TYPES:
                ancho_ab = comp.ancho if comp.ancho is not None else (comp.largo or 0.0)
                if ancho_ab > MAX_SPAN_WARNING:
                    advertencias.append(
                        (
                            "vano_largo",
                            f"[{nombre_c}] Abertura ({comp.tipo}) de {ancho_ab:.2f} m supera el límite "
                            f"de {MAX_SPAN_WARNING:.1f} m: requiere verificación por calculista estructural.",
                        )
                    )

            # Luz libre excesiva en losas/techos/cubiertas (lado menor > 5.0 m)
            if tipo_norm in SLAB_ROOF_TYPES:
                pos = comp.posicion_canvas if isinstance(comp.posicion_canvas, dict) else {}
                ancho_sup = comp.ancho if comp.ancho is not None else _as_float(pos.get("ancho"))
                largo_sup = comp.largo if comp.largo is not None else _as_float(pos.get("largo"))
                if ancho_sup is not None and largo_sup is not None:
                    luz_libre = min(float(ancho_sup), float(largo_sup))
                    if luz_libre > MAX_SPAN_WARNING:
                        advertencias.append(
                            (
                                "vano_largo",
                                f"[{nombre_c}] Superficie '{comp.tipo}' con luz libre menor de "
                                f"{luz_libre:.2f} m (> {MAX_SPAN_WARNING:.1f} m): requiere verificación "
                                "por calculista estructural.",
                            )
                        )

            # Dimensiones atípicas en muros
            if tipo_norm in WALL_TYPES:
                if comp.alto is not None and (
                    comp.alto < MIN_WALL_HEIGHT_WARNING or comp.alto > MAX_WALL_HEIGHT_WARNING
                ):
                    advertencias.append(
                        (
                            "fuera_de_rango",
                            f"[{nombre_c}] Muro con altura atípica de {comp.alto:.2f} m "
                            f"(rango recomendado: {MIN_WALL_HEIGHT_WARNING:.1f} m a {MAX_WALL_HEIGHT_WARNING:.1f} m).",
                        )
                    )
                if comp.ancho is not None and comp.ancho < MIN_WALL_THICKNESS_WARNING:
                    advertencias.append(
                        (
                            "fuera_de_rango",
                            f"[{nombre_c}] Muro con espesor atípico de {comp.ancho:.2f} m "
                            f"(< {MIN_WALL_THICKNESS_WARNING:.2f} m).",
                        )
                    )

            # Componentes sin ítem o sin precio
            if comp.item_id is None or comp.item is None:
                advertencias.append(
                    (
                        "sin_item",
                        f"[{nombre_c}] Componente '{comp.tipo}' ({str(comp.id)[:8]}) sin ítem de "
                        "catálogo asignado: no suma al presupuesto hasta seleccionar un material/ítem.",
                    )
                )
            else:
                item: ItemPresupuesto = comp.item
                tiene_insumos_con_precio = any(
                    (
                        ins.producto.precio_unitario_calculo
                        if ins.producto is not None
                        else float(ins.precio_unitario or 0.0)
                    )
                    > 0
                    for ins in item.insumos
                )
                tiene_precio_base = (
                    item.costo_unitario_referencia is not None
                    and item.costo_unitario_referencia > 0
                )
                if not tiene_insumos_con_precio and not tiene_precio_base:
                    advertencias.append(
                        (
                            "sin_precio",
                            f"[{nombre_c}] El ítem '{item.codigo} - {item.descripcion}' no tiene "
                            "precio ni despiece de insumos cargado: aporta $0 al total.",
                        )
                    )

    # Contingencias del Factor K en 0%
    if proyecto.factor_k is not None and (proyecto.factor_k.contingencias_porcentaje or 0.0) <= 0.0:
        advertencias.append(
            (
                "imprevistos",
                "El margen de imprevistos/contingencias del Factor K está en 0%. "
                "Se recomienda contemplar al menos 1% para desvíos de obra.",
            )
        )

    return advertencias


# ── 4. Orquestación transaccional en base de datos ─────────────────
def recalcular_estructura_proyecto(
    db: Session,
    proyecto: Proyecto,
    construccion_id: uuid.UUID | None = None,
) -> tuple[list[ComponenteAutomatico], list[Advertencia], dict[str, Any]]:
    """Recalcula totales manuales, estructura derivada y advertencias dentro de la transacción."""
    construcciones_objetivo = (
        [c for c in proyecto.construcciones if c.id == construccion_id]
        if construccion_id is not None
        else list(proyecto.construcciones)
    )

    manuales_actualizados = 0
    nuevos_automaticos: list[ComponenteAutomatico] = []

    for construccion in construcciones_objetivo:
        manuales_actualizados += recalcular_totales_construccion(construccion)
        walls, openings = _construir_inputs_construccion(construccion)
        inferencia = inferir_estructura_desde_geometria(walls, openings)

        # Idempotencia: reemplazar registros previos de la construcción
        db.query(ComponenteAutomatico).filter(
            ComponenteAutomatico.construccion_id == construccion.id
        ).delete(synchronize_session="fetch")

        for spec in inferencia.componentes:
            auto = ComponenteAutomatico(
                construccion_id=construccion.id,
                tipo=spec.tipo,
                cantidad=spec.cantidad,
                dimensiones=spec.dimensiones,
            )
            db.add(auto)
            nuevos_automaticos.append(auto)

    db.flush()

    # Regenerar advertencias automáticas del proyecto
    db.query(Advertencia).filter(Advertencia.proyecto_id == proyecto.id).delete(
        synchronize_session="fetch"
    )
    nuevas_advertencias: list[Advertencia] = []
    for tipo_adv, mensaje in evaluar_advertencias_proyecto(proyecto):
        adv = Advertencia(proyecto_id=proyecto.id, tipo=tipo_adv, mensaje=mensaje)
        db.add(adv)
        nuevas_advertencias.append(adv)

    db.flush()
    db.expire(proyecto, ["advertencias"])
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.flush()

    # Resumen cuantitativo
    total_columnas = 0
    total_vigas = 0
    total_dinteles = 0
    total_cimientos = 0
    total_capas_aisladoras = 0
    volumen_hormigon_m3 = 0.0
    longitud_vigas_ml = 0.0
    longitud_cimientos_ml = 0.0
    superficie_capa_aisladora_m2 = 0.0

    for auto in nuevos_automaticos:
        dims = auto.dimensiones or {}
        subtipo = dims.get("subtipo")
        vol = _as_float(dims.get("volumen_m3")) or 0.0
        largo_m = _as_float(dims.get("largo_m")) or 0.0
        sup_m2 = _as_float(dims.get("superficie_m2")) or 0.0
        volumen_hormigon_m3 += vol

        if auto.tipo == "columna":
            total_columnas += 1
        elif auto.tipo == "viga":
            longitud_vigas_ml += largo_m
            if subtipo == "dintel":
                total_dinteles += 1
            else:
                total_vigas += 1
        elif auto.tipo == "cimiento":
            total_cimientos += 1
            longitud_cimientos_ml += largo_m
        elif auto.tipo == "capa_aisladora":
            total_capas_aisladoras += 1
            superficie_capa_aisladora_m2 += sup_m2

    resumen = {
        "total_columnas": total_columnas,
        "total_vigas": total_vigas,
        "total_dinteles": total_dinteles,
        "total_cimientos": total_cimientos,
        "total_capas_aisladoras": total_capas_aisladoras,
        "volumen_hormigon_m3": round(volumen_hormigon_m3, 3),
        "longitud_vigas_ml": round(longitud_vigas_ml, 3),
        "longitud_cimientos_ml": round(longitud_cimientos_ml, 3),
        "superficie_capa_aisladora_m2": round(superficie_capa_aisladora_m2, 3),
        "componentes_manuales_actualizados": manuales_actualizados,
    }
    return nuevos_automaticos, nuevas_advertencias, resumen
