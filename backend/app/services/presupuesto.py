"""Servicio de presupuesto consolidado, despiece con ProductoCorralon, lista de compras y cierre."""

from datetime import date, datetime, timezone
import math
from typing import Any
import uuid

from sqlalchemy.orm import Session, selectinload

from app.models import (
    Componente,
    ComponenteAutomatico,
    ComponenteMaterial,
    InsumoItem,
    ItemPresupuesto,
    ManoDeObra,
    ProductoCorralon,
    Proyecto,
    Rubro,
)
from app.schemas.calculo import (
    AdvertenciaResponse,
    CierreProyectoResponse,
    DesgloseFactorKPresupuesto,
    DetalleComponentePresupuesto,
    InsumoDespieceResponse,
    PresupuestoItemResponse,
    PresupuestoResponse,
    PresupuestoRubroResponse,
)
from app.schemas.corralon import (
    DesgloseOrigenMaterial,
    ListaMaterialItemResponse,
    ListaMaterialesResponse,
)
from app.services.factor_k_calculator import FactorKCalculatorService
from app.services.motor_calculo import (
    UNIT_AREA,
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
    ("capa_aisladora", None): "5.01",
}

AUTO_ITEM_KEYWORDS: dict[tuple[str, str | None], tuple[str, ...]] = {
    ("columna", None): ("columna",),
    ("viga", "dintel"): ("dintel", "refuerzo"),
    ("viga", "encadenado"): ("encadenado", "viga"),
    ("viga", None): ("encadenado", "viga"),
    ("cimiento", None): ("zapata", "cimiento", "fundacion"),
    ("fundacion", None): ("zapata", "cimiento", "fundacion"),
    ("capa_aisladora", None): ("horizontal en muros", "capa aisladora"),
}


def _resolver_item_automatico(
    auto: ComponenteAutomatico,
    items_por_codigo: dict[str, ItemPresupuesto],
    todos_items: list[ItemPresupuesto],
) -> ItemPresupuesto | None:
    dims = auto.dimensiones or {}
    subtipo = dims.get("subtipo")
    codigo_ref = (
        dims.get("item_codigo_referencia")
        or AUTO_ITEM_CODE_DEFAULTS.get((auto.tipo, subtipo))
        or AUTO_ITEM_CODE_DEFAULTS.get((auto.tipo, None))
    )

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
    if unidad_norm in UNIT_AREA and dims.get("superficie_m2") is not None:
        return round(float(dims["superficie_m2"]), 4), unidad_item
    return round(float(auto.cantidad or 0.0), 4), unidad_item or "u"


def _precio_vigente_insumo(insumo: InsumoItem) -> float:
    """Lee el precio actualizado desde ProductoCorralon si está vinculado, sino insumo.precio_unitario."""
    if insumo.producto is not None:
        return insumo.producto.precio_unitario_calculo
    return float(insumo.precio_unitario)


def _sincronizar_y_valuar_despiece(
    db: Session,
    componente: Componente | None,
    item: ItemPresupuesto,
    cantidad: float,
    proyecto_cerrado: bool,
    sincronizar_materiales: bool,
) -> tuple[float, str, list[InsumoDespieceResponse]]:
    """Calcula el costo unitario directo desde InsumoItem (con ProductoCorralon) o precio base."""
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
                if usar_snapshot
                and mat_existente is not None
                and mat_existente.precio_snapshot is not None
                else _precio_vigente_insumo(insumo)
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
                    tipo=insumo.producto.categoria if insumo.producto is not None else insumo.tipo,
                    descripcion=insumo.producto.nombre if insumo.producto is not None else insumo.descripcion,
                    unidad=insumo.producto.unidad_calculo if insumo.producto is not None else insumo.unidad,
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
    for item in items_usados:
        for ins in item.insumos:
            if ins.producto is not None and ins.producto.fecha_actualizacion is not None:
                fechas.append(ins.producto.fecha_actualizacion)

    if not fechas:
        ultima_item = (
            db.query(ItemPresupuesto.fecha_precio)
            .filter(ItemPresupuesto.fecha_precio.is_not(None))
            .order_by(ItemPresupuesto.fecha_precio.desc())
            .first()
        )
        if ultima_item and ultima_item[0] is not None:
            fechas.append(ultima_item[0])

    ultima_prod = (
        db.query(ProductoCorralon.fecha_actualizacion)
        .filter(ProductoCorralon.fecha_actualizacion.is_not(None))
        .order_by(ProductoCorralon.fecha_actualizacion.desc())
        .first()
    )
    if ultima_prod and ultima_prod[0] is not None:
        fechas.append(ultima_prod[0])

    ultima_mo = (
        db.query(ManoDeObra.fecha_actualizacion)
        .filter(ManoDeObra.fecha_actualizacion.is_not(None))
        .order_by(ManoDeObra.fecha_actualizacion.desc())
        .first()
    )
    if ultima_mo and ultima_mo[0] is not None:
        fechas.append(ultima_mo[0])

    return max(fechas) if fechas else date.today()


def _cargar_catalogo_completo(db: Session) -> list[ItemPresupuesto]:
    return (
        db.query(ItemPresupuesto)
        .options(
            selectinload(ItemPresupuesto.rubro),
            selectinload(ItemPresupuesto.insumos).selectinload(InsumoItem.producto),
        )
        .all()
    )


def _consolidar_items_rubro(
    lineas: list[PresupuestoItemResponse],
    k_val: float,
) -> list[PresupuestoItemResponse]:
    """Agrupa ítems idénticos por (item_id, es_automatico) preservando detalle_componentes."""
    grupos: dict[tuple[str, bool], list[PresupuestoItemResponse]] = {}
    orden_claves: list[tuple[str, bool]] = []

    for linea in lineas:
        clave_item = (
            str(linea.item_id)
            if linea.item_id is not None
            else f"sin_item:{linea.tipo_componente}"
        )
        clave = (clave_item, linea.es_automatico)
        if clave not in grupos:
            grupos[clave] = []
            orden_claves.append(clave)
        grupos[clave].append(linea)

    consolidadas: list[PresupuestoItemResponse] = []
    for clave in orden_claves:
        grupo = grupos[clave]
        primero = grupo[0]
        cantidad_total = round(sum(it.cantidad for it in grupo), 4)
        mismo_unitario = all(
            it.costo_unitario_directo == primero.costo_unitario_directo for it in grupo
        )
        if mismo_unitario:
            costo_directo_total = round(cantidad_total * primero.costo_unitario_directo, 2)
        else:
            costo_directo_total = round(sum(it.costo_directo for it in grupo), 2)
        costo_final_total = round(costo_directo_total * k_val, 2)

        # Si el grupo automático mezcla subtipos (ej. columna/vertice + columna/intermedia), usar etiqueta consolidada
        descripciones_distintas = {it.descripcion for it in grupo}
        if primero.es_automatico and len(descripciones_distintas) > 1:
            base_desc = primero.descripcion.split(" (auto:")[0]
            descripcion_final = f"{base_desc} (auto: {primero.tipo_componente})"
        else:
            descripcion_final = primero.descripcion

        # Consolidar despiece de insumos por insumo_id
        insumos_map: dict[uuid.UUID, InsumoDespieceResponse] = {}
        insumos_orden: list[uuid.UUID] = []
        for it in grupo:
            for ins in it.insumos_despiece:
                if ins.insumo_id not in insumos_map:
                    insumos_map[ins.insumo_id] = ins.model_copy()
                    insumos_orden.append(ins.insumo_id)
                else:
                    acc = insumos_map[ins.insumo_id]
                    acc.cantidad_calculada = round(
                        acc.cantidad_calculada + ins.cantidad_calculada, 4
                    )
                    acc.subtotal = round(acc.subtotal + ins.subtotal, 2)

        detalles = [
            DetalleComponentePresupuesto(
                componente_id=it.componente_id,
                construccion_id=it.construccion_id,
                tipo_componente=it.tipo_componente,
                cantidad=it.cantidad,
            )
            for it in grupo
        ]

        consolidadas.append(
            PresupuestoItemResponse(
                componente_id=primero.componente_id,
                construccion_id=primero.construccion_id,
                es_automatico=primero.es_automatico,
                tipo_componente=primero.tipo_componente,
                item_id=primero.item_id,
                codigo_item=primero.codigo_item,
                descripcion=descripcion_final,
                unidad=primero.unidad,
                cantidad=cantidad_total,
                cantidad_elementos=len(grupo),
                costo_unitario_directo=primero.costo_unitario_directo,
                costo_directo=costo_directo_total,
                costo_final_con_k=costo_final_total,
                origen_precio=primero.origen_precio,
                insumos_despiece=[insumos_map[uid] for uid in insumos_orden],
                detalle_componentes=detalles,
            )
        )

    return consolidadas


def calcular_presupuesto_proyecto(
    db: Session,
    proyecto: Proyecto,
    sincronizar_materiales: bool = True,
    ignorar_snapshot: bool = False,
) -> PresupuestoResponse:
    """Genera el presupuesto consolidado por rubro aplicando Factor K y snapshot si está cerrado."""
    proyecto_cerrado = proyecto.estado == "cerrado"

    if (
        proyecto_cerrado
        and not ignorar_snapshot
        and isinstance(proyecto.presupuesto_snapshot, dict)
        and "presupuesto" in proyecto.presupuesto_snapshot
    ):
        return PresupuestoResponse.model_validate(
            proyecto.presupuesto_snapshot["presupuesto"]
        )

    # Garantizar Factor K actualizado y sincronizado
    factor_k = proyecto.factor_k
    if factor_k is None:
        factor_k = FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    else:
        FactorKCalculatorService._sincronizar_y_calcular(factor_k)
    k_val = float(factor_k.factor_k_calculado)

    todos_items = _cargar_catalogo_completo(db)
    items_por_id: dict[uuid.UUID, ItemPresupuesto] = {it.id: it for it in todos_items}
    items_por_codigo: dict[str, ItemPresupuesto] = {it.codigo: it for it in todos_items}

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
                descripcion = f"{comp.tipo.capitalize()} — sin ítem asignado"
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
                cantidad_elementos=1,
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
                cantidad_elementos=1,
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
        items_consolidados = _consolidar_items_rubro(bucket["items"], k_val)
        sub_directo = round(sum(it.costo_directo for it in items_consolidados), 2)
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
                items=items_consolidados,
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


def calcular_lista_materiales_proyecto(
    db: Session,
    proyecto: Proyecto,
    ignorar_snapshot: bool = False,
) -> ListaMaterialesResponse:
    """Agrupa todos los insumos de la obra (manuales + automáticos) por ProductoCorralon."""
    proyecto_cerrado = proyecto.estado == "cerrado"

    if (
        proyecto_cerrado
        and not ignorar_snapshot
        and isinstance(proyecto.presupuesto_snapshot, dict)
        and "lista_materiales" in proyecto.presupuesto_snapshot
    ):
        return ListaMaterialesResponse.model_validate(
            proyecto.presupuesto_snapshot["lista_materiales"]
        )

    todos_items = _cargar_catalogo_completo(db)
    items_por_id: dict[uuid.UUID, ItemPresupuesto] = {it.id: it for it in todos_items}
    items_por_codigo: dict[str, ItemPresupuesto] = {it.codigo: it for it in todos_items}

    productos_bucket: dict[str, dict[str, Any]] = {}
    items_usados: list[ItemPresupuesto] = []

    def _acumular_item(
        item: ItemPresupuesto,
        cantidad_item: float,
        es_automatico: bool,
        componente_manual: Componente | None = None,
    ) -> None:
        if cantidad_item <= 0 or not item.insumos:
            return
        items_usados.append(item)
        rubro_nombre = item.rubro.nombre if item.rubro is not None else "Sin rubro"
        mats_manual = (
            {m.insumo_id: m for m in componente_manual.materiales}
            if componente_manual is not None
            else {}
        )

        for insumo in item.insumos:
            prod = insumo.producto
            key = (
                f"prod:{prod.id}"
                if prod is not None
                else f"raw:{insumo.tipo}:{insumo.descripcion.strip().lower()}:{insumo.unidad.strip().lower()}"
            )
            cant_tecnica = cantidad_item * float(insumo.rendimiento)
            if cant_tecnica <= 0:
                continue

            mat_snap = mats_manual.get(insumo.id)
            if (
                proyecto_cerrado
                and mat_snap is not None
                and mat_snap.precio_snapshot is not None
            ):
                precio_unit_calc = float(mat_snap.precio_snapshot)
            else:
                precio_unit_calc = _precio_vigente_insumo(insumo)

            if key not in productos_bucket:
                if prod is not None:
                    cant_pres = float(prod.cantidad_por_presentacion or 1.0)
                    precio_pres = round(precio_unit_calc * cant_pres, 2)
                    productos_bucket[key] = {
                        "producto_id": prod.id,
                        "codigo": prod.codigo,
                        "nombre": prod.nombre,
                        "categoria": prod.categoria,
                        "unidad_calculo": prod.unidad_calculo,
                        "presentacion_comercial": prod.presentacion_comercial,
                        "cantidad_por_presentacion": cant_pres,
                        "precio_presentacion": precio_pres,
                        "precio_unitario_calculo": round(precio_unit_calc, 4),
                        "proveedor": prod.proveedor,
                        "cantidad_tecnica_neta": 0.0,
                        "origenes": {},
                    }
                else:
                    productos_bucket[key] = {
                        "producto_id": None,
                        "codigo": None,
                        "nombre": insumo.descripcion,
                        "categoria": insumo.tipo,
                        "unidad_calculo": insumo.unidad,
                        "presentacion_comercial": insumo.unidad,
                        "cantidad_por_presentacion": 1.0,
                        "precio_presentacion": round(precio_unit_calc, 2),
                        "precio_unitario_calculo": round(precio_unit_calc, 4),
                        "proveedor": None,
                        "cantidad_tecnica_neta": 0.0,
                        "origenes": {},
                    }

            entry = productos_bucket[key]
            entry["cantidad_tecnica_neta"] += cant_tecnica

            origen_key = (rubro_nombre, item.codigo, item.descripcion, es_automatico)
            if origen_key not in entry["origenes"]:
                entry["origenes"][origen_key] = 0.0
            entry["origenes"][origen_key] += cant_tecnica

    for construccion in proyecto.construcciones:
        for comp in construccion.componentes:
            item = items_por_id.get(comp.item_id) if comp.item_id is not None else None
            if item is None:
                continue
            cantidad = comp.total_calculado
            if cantidad is None:
                cantidad = calcular_total_componente(
                    tipo=comp.tipo,
                    ancho=comp.ancho,
                    largo=comp.largo,
                    alto=comp.alto,
                    posicion_canvas=comp.posicion_canvas,
                    unidad_item=item.unidad,
                )
            _acumular_item(item, float(cantidad or 0.0), False, componente_manual=comp)

        for auto in construccion.componentes_automaticos:
            item = _resolver_item_automatico(auto, items_por_codigo, todos_items)
            if item is None:
                continue
            cantidad_val, _ = _cantidad_y_unidad_automatico(auto, item)
            _acumular_item(item, cantidad_val, True, componente_manual=None)

    materiales: list[ListaMaterialItemResponse] = []
    mano_de_obra: list[ListaMaterialItemResponse] = []
    equipos: list[ListaMaterialItemResponse] = []

    for entry in sorted(productos_bucket.values(), key=lambda x: (x["categoria"], x["nombre"])):
        cant_neta = round(entry["cantidad_tecnica_neta"], 4)
        cant_por_pres = float(entry["cantidad_por_presentacion"] or 1.0)
        categoria = (entry["categoria"] or "material").strip().lower()

        if categoria == "material":
            cant_comprar = float(math.ceil(cant_neta / cant_por_pres))
        else:
            cant_comprar = round(cant_neta / cant_por_pres, 2)

        subtotal_compra = round(cant_comprar * float(entry["precio_presentacion"]), 2)
        desglose_origen = [
            DesgloseOrigenMaterial(
                rubro=rub,
                item_codigo=cod,
                descripcion_item=desc,
                es_automatico=es_auto,
                cantidad_tecnica=round(cant, 4),
                unidad_calculo=entry["unidad_calculo"],
            )
            for (rub, cod, desc, es_auto), cant in sorted(
                entry["origenes"].items(), key=lambda kv: (kv[0][0], kv[0][1] or "", kv[0][2])
            )
        ]

        linea = ListaMaterialItemResponse(
            producto_id=entry["producto_id"],
            codigo=entry["codigo"],
            nombre=entry["nombre"],
            categoria=categoria,
            unidad_calculo=entry["unidad_calculo"],
            cantidad_tecnica_neta=cant_neta,
            presentacion_comercial=entry["presentacion_comercial"],
            cantidad_por_presentacion=cant_por_pres,
            cantidad_a_comprar=cant_comprar,
            precio_presentacion=round(float(entry["precio_presentacion"]), 2),
            precio_unitario_calculo=round(float(entry["precio_unitario_calculo"]), 4),
            subtotal_compra=subtotal_compra,
            proveedor=entry["proveedor"],
            desglose_origen=desglose_origen,
        )

        if categoria == "mano_de_obra":
            mano_de_obra.append(linea)
        elif categoria == "equipo":
            equipos.append(linea)
        else:
            materiales.append(linea)

    total_materiales = round(sum(m.subtotal_compra for m in materiales), 2)
    total_mo = round(sum(m.subtotal_compra for m in mano_de_obra), 2)
    total_equipos = round(sum(m.subtotal_compra for m in equipos), 2)
    total_general = round(total_materiales + total_mo + total_equipos, 2)

    return ListaMaterialesResponse(
        proyecto_id=proyecto.id,
        proyecto_nombre=proyecto.nombre,
        estado=proyecto.estado,
        fecha_precios=_obtener_fecha_precios(db, items_usados),
        materiales=materiales,
        mano_de_obra=mano_de_obra,
        equipos=equipos,
        total_materiales=total_materiales,
        total_mano_de_obra=total_mo,
        total_equipos=total_equipos,
        total_general_compra=total_general,
    )


def cerrar_proyecto_con_snapshot(
    db: Session,
    proyecto: Proyecto,
) -> CierreProyectoResponse:
    """Cierra el proyecto, congela ComponenteMaterial.precio_snapshot y guarda presupuesto_snapshot."""
    ya_cerrado = proyecto.estado == "cerrado"

    presupuesto = calcular_presupuesto_proyecto(
        db=db,
        proyecto=proyecto,
        sincronizar_materiales=not ya_cerrado,
        ignorar_snapshot=not ya_cerrado,
    )
    lista_materiales = calcular_lista_materiales_proyecto(
        db=db,
        proyecto=proyecto,
        ignorar_snapshot=not ya_cerrado,
    )
    db.flush()

    materiales_congelados = 0
    for construccion in proyecto.construcciones:
        for comp in construccion.componentes:
            db.refresh(comp, ["materiales"])
            for mat in comp.materiales:
                if mat.precio_snapshot is None and mat.insumo is not None:
                    mat.precio_snapshot = _precio_vigente_insumo(mat.insumo)
                materiales_congelados += 1

    proyecto.estado = "cerrado"
    if not ya_cerrado or not proyecto.presupuesto_snapshot:
        # Marcar estado="cerrado" y precio_congelado=True en el snapshot almacenado
        pres_dump = presupuesto.model_dump(mode="json")
        pres_dump["estado"] = "cerrado"
        for rub in pres_dump.get("rubros", []):
            for item in rub.get("items", []):
                for ins in item.get("insumos_despiece", []):
                    ins["precio_congelado"] = True
        lista_dump = lista_materiales.model_dump(mode="json")
        lista_dump["estado"] = "cerrado"
        proyecto.presupuesto_snapshot = {
            "presupuesto": pres_dump,
            "lista_materiales": lista_dump,
        }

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
