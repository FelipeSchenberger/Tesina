"""Servicio de cálculo de presupuesto por rubro, despiece de insumos, Factor K y cierre."""

from datetime import date, datetime, timezone
from typing import Any
import uuid

from sqlalchemy.orm import Session, selectinload

from app.models import (
    Componente,
    ComponenteAutomatico,
    ComponenteMaterial,
    ItemPresupuesto,
    ManoDeObra,
    Proyecto,
    Rubro,
)
from app.schemas.calculo import (
    AdvertenciaResponse,
    CierreProyectoResponse,
    DesgloseFactorKPresupuesto,
    InsumoDespieceResponse,
    PresupuestoItemResponse,
    PresupuestoResponse,
    PresupuestoRubroResponse,
)
from app.services.factor_k_calculator import FactorKCalculatorService
from app.services.motor_calculo import (
    UNIT_LINEAR,
    UNIT_VOLUME,
    calcular_total_componente,
    nivel_advertencia,
)

AUTO_ITEM_CODE_DEFAULTS: dict[tuple[str, str | None], str] = {
    ("columna", None): "3.08",
    ("viga", "encadenado"): "3.16",
    ("viga", "dintel"): "4.08",
    ("viga", None): "3.16",
    ("cimiento", None): "3.01",
    ("fundacion", None): "3.01",
}

AUTO_ITEM_KEYWORDS: dict[tuple[str, str | None], tuple[str, ...]] = {
    ("columna", None): ("columna",),
    ("viga", "dintel"): ("dintel", "refuerzo"),
    ("viga", "encadenado"): ("encadenado", "viga"),
    ("viga", None): ("encadenado", "viga"),
    ("cimiento", None): ("zapata", "cimiento", "fundacion"),
    ("fundacion", None): ("zapata", "cimiento", "fundacion"),
}


def _resolver_item_automatico(
    auto: ComponenteAutomatico,
    items_por_codigo: dict[str, ItemPresupuesto],
    todos_items: list[ItemPresupuesto],
) -> ItemPresupuesto | None:
    dims = auto.dimensiones or {}
    subtipo = dims.get("subtipo")
    codigo_ref = dims.get("item_codigo_referencia") or AUTO_ITEM_CODE_DEFAULTS.get(
        (auto.tipo, subtipo)
    ) or AUTO_ITEM_CODE_DEFAULTS.get((auto.tipo, None))

    if codigo_ref and str(codigo_ref) in items_por_codigo:
        return items_por_codigo[str(codigo_ref)]

    keywords = AUTO_ITEM_KEYWORDS.get((auto.tipo, subtipo)) or AUTO_ITEM_KEYWORDS.get(
        (auto.tipo, None), ()
    )
    for kw in keywords:
        for item in todos_items:
            if kw in (item.descripcion or "").lower():
                return item
    return None


def _cantidad_y_unidad_automatico(
    auto: ComponenteAutomatico,
    item: ItemPresupuesto | None,
) -> tuple[float, str]:
    dims = auto.dimensiones or {}
    unidad_item = (item.unidad if item is not None else dims.get("unidad") or "u").strip()
    unidad_norm = unidad_item.lower()

    if unidad_norm in UNIT_VOLUME and dims.get("volumen_m3") is not None:
        return round(float(dims["volumen_m3"]), 4), unidad_item
    if unidad_norm in UNIT_LINEAR and dims.get("largo_m") is not None:
        return round(float(dims["largo_m"]), 3), unidad_item
    return round(float(auto.cantidad or 0.0), 4), unidad_item or "u"


def _sincronizar_y_valuar_despiece(
    db: Session,
    componente: Componente | None,
    item: ItemPresupuesto,
    cantidad: float,
    proyecto_cerrado: bool,
    sincronizar_materiales: bool,
) -> tuple[float, str, list[InsumoDespieceResponse]]:
    """Calcula el costo unitario directo desde InsumoItem o fallback al precio base del catálogo."""
    insumos = list(item.insumos)
    if insumos:
        existentes: dict[uuid.UUID, ComponenteMaterial] = {}
        if componente is not None:
            existentes = {m.insumo_id: m for m in componente.materiales}

        insumos_ids_vigentes = {ins.id for ins in insumos}
        if componente is not None and sincronizar_materiales and not proyecto_cerrado:
            for ins_id, mat in list(existentes.items()):
                if ins_id not in insumos_ids_vigentes:
                    db.delete(mat)
                    existentes.pop(ins_id, None)

        despiece: list[InsumoDespieceResponse] = []
        costo_unitario_directo = 0.0

        for insumo in insumos:
            mat_existente = existentes.get(insumo.id)
            usar_snapshot = (
                proyecto_cerrado
                and mat_existente is not None
                and mat_existente.precio_snapshot is not None
            )
            precio_efectivo = (
                float(mat_existente.precio_snapshot)
                if usar_snapshot and mat_existente is not None and mat_existente.precio_snapshot is not None
                else float(insumo.precio_unitario)
            )
            cant_insumo = round(cantidad * float(insumo.rendimiento), 4)
            subtotal_insumo = round(cant_insumo * precio_efectivo, 2)
            costo_unitario_directo += float(insumo.rendimiento) * precio_efectivo

            if componente is not None and sincronizar_materiales and not proyecto_cerrado:
                if mat_existente is not None:
                    mat_existente.cantidad_calculada = cant_insumo
                else:
                    nuevo_mat = ComponenteMaterial(
                        componente_id=componente.id,
                        insumo_id=insumo.id,
                        cantidad_calculada=cant_insumo,
                        precio_snapshot=None,
                    )
                    db.add(nuevo_mat)

            despiece.append(
                InsumoDespieceResponse(
                    insumo_id=insumo.id,
                    tipo=insumo.tipo,
                    descripcion=insumo.descripcion,
                    unidad=insumo.unidad,
                    rendimiento=float(insumo.rendimiento),
                    cantidad_calculada=cant_insumo,
                    precio_unitario=round(precio_efectivo, 2),
                    subtotal=subtotal_insumo,
                    precio_congelado=usar_snapshot,
                )
            )

        return round(costo_unitario_directo, 2), "despiece_insumos", despiece

    if item.costo_unitario_referencia is not None and item.costo_unitario_referencia > 0:
        return round(float(item.costo_unitario_referencia), 2), "precio_base_item", []

    return 0.0, "sin_precio", []


def _obtener_fecha_precios(
    db: Session,
    items_usados: list[ItemPresupuesto],
) -> date:
    fechas: list[date] = [
        item.fecha_precio for item in items_usados if item.fecha_precio is not None
    ]
    if not fechas:
        ultima_item = (
            db.query(ItemPresupuesto.fecha_precio)
            .filter(ItemPresupuesto.fecha_precio.is_not(None))
            .order_by(ItemPresupuesto.fecha_precio.desc())
            .first()
        )
        if ultima_item and ultima_item[0] is not None:
            fechas.append(ultima_item[0])

    ultima_mo = (
        db.query(ManoDeObra.fecha_actualizacion)
        .filter(ManoDeObra.fecha_actualizacion.is_not(None))
        .order_by(ManoDeObra.fecha_actualizacion.desc())
        .first()
    )
    if ultima_mo and ultima_mo[0] is not None:
        fechas.append(ultima_mo[0])

    return max(fechas) if fechas else date.today()


def calcular_presupuesto_proyecto(
    db: Session,
    proyecto: Proyecto,
    sincronizar_materiales: bool = True,
) -> PresupuestoResponse:
    """Genera el presupuesto completo por rubro aplicando Factor K y despiece de insumos."""
    proyecto_cerrado = proyecto.estado == "cerrado"

    # Garantizar Factor K actualizado y sincronizado
    factor_k = proyecto.factor_k
    if factor_k is None:
        factor_k = FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    else:
        FactorKCalculatorService._sincronizar_y_calcular(factor_k)
    k_val = float(factor_k.factor_k_calculado)

    # Cargar catálogo con rubros e insumos en memoria (evita N+1)
    todos_items = (
        db.query(ItemPresupuesto)
        .options(
            selectinload(ItemPresupuesto.rubro),
            selectinload(ItemPresupuesto.insumos),
        )
        .all()
    )
    items_por_id: dict[uuid.UUID, ItemPresupuesto] = {it.id: it for it in todos_items}
    items_por_codigo: dict[str, ItemPresupuesto] = {it.codigo: it for it in todos_items}

    # Agrupación por rubro
    rubros_bucket: dict[str, dict[str, Any]] = {}
    items_usados: list[ItemPresupuesto] = []

    def _agregar_item_a_rubro(
        rubro: Rubro | None,
        linea: PresupuestoItemResponse,
    ) -> None:
        key = str(rubro.id) if rubro is not None else "__sin_rubro__"
        if key not in rubros_bucket:
            rubros_bucket[key] = {
                "rubro_id": rubro.id if rubro is not None else None,
                "codigo": rubro.codigo if rubro is not None else "0",
                "nombre": rubro.nombre if rubro is not None else "Sin rubro / Sin ítem asignado",
                "orden": rubro.orden if rubro is not None else 999,
                "items": [],
            }
        rubros_bucket[key]["items"].append(linea)

    # 1) Componentes manuales
    for construccion in proyecto.construcciones:
        for comp in construccion.componentes:
            item = items_por_id.get(comp.item_id) if comp.item_id is not None else None
            if item is not None:
                items_usados.append(item)

            cantidad = comp.total_calculado
            if cantidad is None:
                cantidad = calcular_total_componente(
                    tipo=comp.tipo,
                    ancho=comp.ancho,
                    largo=comp.largo,
                    alto=comp.alto,
                    posicion_canvas=comp.posicion_canvas,
                    unidad_item=item.unidad if item is not None else None,
                )
            cantidad_val = round(float(cantidad or 0.0), 4)

            if item is not None:
                costo_unit, origen, despiece = _sincronizar_y_valuar_despiece(
                    db=db,
                    componente=comp,
                    item=item,
                    cantidad=cantidad_val,
                    proyecto_cerrado=proyecto_cerrado,
                    sincronizar_materiales=sincronizar_materiales,
                )
                unidad = item.unidad or "u"
                descripcion = item.descripcion
                codigo_item = item.codigo
                rubro = item.rubro
            else:
                costo_unit, origen, despiece = 0.0, "sin_precio", []
                unidad = "m2"
                descripcion = f"{comp.tipo.capitalize()} ({construccion.nombre}) — sin ítem asignado"
                codigo_item = None
                rubro = None

            costo_directo = round(cantidad_val * costo_unit, 2)
            costo_final = round(costo_directo * k_val, 2)

            linea = PresupuestoItemResponse(
                componente_id=comp.id,
                construccion_id=construccion.id,
                es_automatico=False,
                tipo_componente=comp.tipo,
                item_id=item.id if item is not None else None,
                codigo_item=codigo_item,
                descripcion=descripcion,
                unidad=unidad,
                cantidad=cantidad_val,
                costo_unitario_directo=costo_unit,
                costo_directo=costo_directo,
                costo_final_con_k=costo_final,
                origen_precio=origen,
                insumos_despiece=despiece,
            )
            _agregar_item_a_rubro(rubro, linea)

        # 2) Componentes automáticos derivados
        for auto in construccion.componentes_automaticos:
            item = _resolver_item_automatico(auto, items_por_codigo, todos_items)
            if item is not None:
                items_usados.append(item)
            cantidad_val, unidad = _cantidad_y_unidad_automatico(auto, item)
            subtipo = (auto.dimensiones or {}).get("subtipo")

            if item is not None:
                costo_unit, origen, despiece = _sincronizar_y_valuar_despiece(
                    db=db,
                    componente=None,
                    item=item,
                    cantidad=cantidad_val,
                    proyecto_cerrado=proyecto_cerrado,
                    sincronizar_materiales=False,
                )
                descripcion = (
                    f"{item.descripcion} (auto: {auto.tipo}"
                    f"{f'/{subtipo}' if subtipo else ''})"
                )
                codigo_item = item.codigo
                rubro = item.rubro
            else:
                costo_unit, origen, despiece = 0.0, "sin_precio", []
                descripcion = (
                    f"Estructura automática: {auto.tipo}"
                    f"{f' ({subtipo})' if subtipo else ''} — sin ítem en catálogo"
                )
                codigo_item = None
                rubro = None

            costo_directo = round(cantidad_val * costo_unit, 2)
            costo_final = round(costo_directo * k_val, 2)

            linea = PresupuestoItemResponse(
                componente_id=auto.id,
                construccion_id=construccion.id,
                es_automatico=True,
                tipo_componente=auto.tipo,
                item_id=item.id if item is not None else None,
                codigo_item=codigo_item,
                descripcion=descripcion,
                unidad=unidad,
                cantidad=cantidad_val,
                costo_unitario_directo=costo_unit,
                costo_directo=costo_directo,
                costo_final_con_k=costo_final,
                origen_precio=origen,
                insumos_despiece=despiece,
            )
            _agregar_item_a_rubro(rubro, linea)

    if sincronizar_materiales and not proyecto_cerrado:
        db.flush()

    rubros_ordenados: list[PresupuestoRubroResponse] = []
    costo_directo_total = 0.0
    for bucket in sorted(rubros_bucket.values(), key=lambda r: (r["orden"], r["codigo"])):
        items_rubro: list[PresupuestoItemResponse] = bucket["items"]
        sub_directo = round(sum(it.costo_directo for it in items_rubro), 2)
        sub_final = round(sub_directo * k_val, 2)
        costo_directo_total += sub_directo
        rubros_ordenados.append(
            PresupuestoRubroResponse(
                rubro_id=bucket["rubro_id"],
                codigo=bucket["codigo"],
                nombre=bucket["nombre"],
                orden=bucket["orden"],
                subtotal_directo=sub_directo,
                subtotal_final=sub_final,
                items=items_rubro,
            )
        )

    costo_directo_total = round(costo_directo_total, 2)
    costo_total_final = round(costo_directo_total * k_val, 2)

    desglose_fk = DesgloseFactorKPresupuesto(
        factor_k_calculado=k_val,
        es_automatico=bool(factor_k.es_automatico),
        cioc_porcentaje=float(factor_k.cioc_porcentaje),
        ciop_porcentaje=float(factor_k.ciop_porcentaje),
        contingencias_porcentaje=float(factor_k.contingencias_porcentaje),
        financiamiento_porcentaje=float(factor_k.financiamiento_porcentaje),
        utilidad_porcentaje=float(factor_k.utilidad_porcentaje),
        impuestos_porcentaje=float(factor_k.impuestos_porcentaje),
        gastos_generales_pct=float(factor_k.gastos_generales_pct),
        gastos_financieros_pct=float(factor_k.gastos_financieros_pct),
        beneficio_pct=float(factor_k.beneficio_pct),
        gastos_impositivos_pct=float(factor_k.gastos_impositivos_pct),
        plazo_meses_calculado=int(factor_k.plazo_meses_calculado),
        desglose_justificacion=factor_k.desglose_justificacion,
    )

    advertencias_resp = [
        AdvertenciaResponse(
            id=adv.id,
            proyecto_id=adv.proyecto_id,
            tipo=adv.tipo,
            nivel=nivel_advertencia(adv.tipo),
            mensaje=adv.mensaje,
            created_at=adv.created_at,
        )
        for adv in proyecto.advertencias
    ]

    return PresupuestoResponse(
        proyecto_id=proyecto.id,
        proyecto_nombre=proyecto.nombre,
        estado=proyecto.estado,
        costo_directo_total=costo_directo_total,
        factor_k_aplicado=k_val,
        costo_total_final=costo_total_final,
        desglose_factor_k=desglose_fk,
        fecha_precios=_obtener_fecha_precios(db, items_usados),
        rubros=rubros_ordenados,
        advertencias=advertencias_resp,
    )


def cerrar_proyecto_con_snapshot(
    db: Session,
    proyecto: Proyecto,
) -> CierreProyectoResponse:
    """Cierra el proyecto y congela precio_snapshot en ComponenteMaterial."""
    # Si todavía está activo, sincronizar despiece de ComponenteMaterial antes de congelar
    presupuesto = calcular_presupuesto_proyecto(
        db=db,
        proyecto=proyecto,
        sincronizar_materiales=(proyecto.estado != "cerrado"),
    )
    db.flush()

    materiales_congelados = 0
    for construccion in proyecto.construcciones:
        for comp in construccion.componentes:
            db.refresh(comp, ["materiales"])
            for mat in comp.materiales:
                if mat.precio_snapshot is None and mat.insumo is not None:
                    mat.precio_snapshot = float(mat.insumo.precio_unitario)
                materiales_congelados += 1

    proyecto.estado = "cerrado"
    db.flush()

    return CierreProyectoResponse(
        proyecto_id=proyecto.id,
        estado=proyecto.estado,
        materiales_congelados=materiales_congelados,
        factor_k_snapshot=presupuesto.factor_k_aplicado,
        costo_directo_total=presupuesto.costo_directo_total,
        costo_total_final=presupuesto.costo_total_final,
        fecha_cierre=datetime.now(timezone.utc),
    )
