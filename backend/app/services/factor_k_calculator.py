"""Motor analítico y automático del Factor K (factor de sobrecosto)."""

import math
from typing import Any

from sqlalchemy.orm import Session

from app.models import (
    CondicionFiscalEnum,
    FactorKProyecto,
    ModalidadEjecucionEnum,
    ModalidadFinanciamientoEnum,
    Proyecto,
    TipoUbicacionEnum,
)


class FactorKCalculatorService:
    """Infiere los porcentajes del Factor K a partir del contexto y la obra."""

    HORAS_MENSUALES_UOCRA = 176.0

    @classmethod
    def recalcular_desde_proyecto(
        cls,
        db: Session,
        proyecto: Proyecto,
        horas_hombre_totales: float = 0.0,
    ) -> FactorKProyecto:
        """Obtiene superficie, construcciones y alertas desde las relaciones ORM."""
        superficie_m2 = 0.0
        tiene_pileta_o_excavacion = False
        cantidad_construcciones = max(1, len(proyecto.construcciones))

        for construccion in proyecto.construcciones:
            if construccion.tipo in {"pileta", "subsuelo"}:
                tiene_pileta_o_excavacion = True
            for componente in construccion.componentes:
                if componente.tipo in {"piso", "losa", "contrapiso"}:
                    if componente.ancho is not None and componente.largo is not None:
                        superficie_m2 += float(componente.ancho) * float(componente.largo)
                    elif componente.total_calculado is not None:
                        superficie_m2 += float(componente.total_calculado)

        return cls.recalcular_factor_k(
            db=db,
            proyecto=proyecto,
            superficie_total_m2=superficie_m2,
            horas_hombre_totales=horas_hombre_totales,
            cantidad_advertencias_estructurales=len(proyecto.advertencias),
            tiene_piscina_o_subsuelo=tiene_pileta_o_excavacion,
            cantidad_construcciones=cantidad_construcciones,
        )

    @classmethod
    def recalcular_factor_k(
        cls,
        db: Session,
        proyecto: Proyecto,
        superficie_total_m2: float = 0.0,
        horas_hombre_totales: float = 0.0,
        cantidad_advertencias_estructurales: int = 0,
        tiene_piscina_o_subsuelo: bool = False,
        cantidad_construcciones: int = 1,
    ) -> FactorKProyecto:
        """Calcula los porcentajes y guarda el desglose en la sesión actual."""
        if superficie_total_m2 < 0 or horas_hombre_totales < 0:
            raise ValueError("La superficie y las horas-hombre no pueden ser negativas.")
        if cantidad_advertencias_estructurales < 0 or cantidad_construcciones < 1:
            raise ValueError("Las cantidades de alertas y construcciones no son válidas.")

        factor_k = proyecto.factor_k
        if factor_k is None:
            factor_k = FactorKProyecto(proyecto=proyecto, es_automatico=True)
            db.add(factor_k)
            db.flush()

        if not factor_k.es_automatico:
            cls._sincronizar_y_calcular(factor_k)
            db.flush()
            return factor_k

        justificacion: dict[str, Any] = {}

        # Plazo: cálculo por HH cuando existen; si no, estimación por superficie.
        if proyecto.plazo_meses_manual is not None:
            plazo_meses = proyecto.plazo_meses_manual
            justificacion["plazo"] = f"Plazo fijado manualmente: {plazo_meses} meses."
        elif horas_hombre_totales > 0:
            cuadrilla = 4.0 if superficie_total_m2 >= 80.0 else 3.0
            plazo_meses = max(
                1,
                math.ceil(
                    horas_hombre_totales / (cls.HORAS_MENSUALES_UOCRA * cuadrilla)
                ),
            )
            justificacion["plazo"] = (
                f"{plazo_meses} meses estimados según {horas_hombre_totales:.1f} HH "
                f"(cuadrilla tipo de {int(cuadrilla)} operarios, 176 hs/mes)."
            )
        elif superficie_total_m2 > 0:
            plazo_meses = max(1, math.ceil(superficie_total_m2 / 18.0))
            justificacion["plazo"] = (
                f"{plazo_meses} meses estimados preliminarmente "
                f"para {superficie_total_m2:.1f} m²."
            )
        else:
            plazo_meses = 4
            justificacion["plazo"] = (
                "4 meses: plazo preliminar base sin superficie ni horas-hombre cargadas."
            )

        modalidad = proyecto.modalidad_ejecucion
        if modalidad == ModalidadEjecucionEnum.AUTOCONSTRUCCION.value:
            cioc = 0.0
            ciop = 4.5
            utilidad = 0.0
            justificacion["cioc"] = "0.00%: administración propia, sin oficina central."
            justificacion["utilidad"] = "0.00%: sin beneficio empresarial en autoconstrucción."
        elif modalidad == ModalidadEjecucionEnum.CONTRATISTA.value:
            cioc = 2.0
            ciop = 5.5
            utilidad = 10.0
            justificacion["cioc"] = "2.00%: estructura administrativa mínima de contratista."
            justificacion["utilidad"] = "10.00%: beneficio previsto para el ejecutor."
        else:
            cioc = 5.0
            ciop = 7.5
            utilidad = 12.0 if cantidad_construcciones > 2 else 10.0
            justificacion["cioc"] = "5.00%: prorrateo de oficina central de empresa constructora."
            justificacion["utilidad"] = (
                f"{utilidad:.2f}%: beneficio previsto para el ejecutor."
            )

        ajustes_ciop: list[str] = []
        if proyecto.tipo_ubicacion == TipoUbicacionEnum.SUBURBANA.value:
            ciop += 1.0
            ajustes_ciop.append("+1.00% por ubicación suburbana (fletes y acarreos)")
        elif proyecto.tipo_ubicacion == TipoUbicacionEnum.FORANEA.value:
            ciop += 2.5
            ajustes_ciop.append("+2.50% por ubicación foránea (viáticos y logística)")
        if 0 < superficie_total_m2 < 60:
            ciop += 1.0
            ajustes_ciop.append("+1.00% por superficie menor a 60 m²")
        ajuste_texto = f" ({'; '.join(ajustes_ciop)})." if ajustes_ciop else "."
        justificacion["ciop"] = (
            f"{ciop:.2f}% por obrador, servicios temporales, seguridad e higiene "
            f"y conducción{ajuste_texto}"
        )

        contingencias = 1.0
        ajustes_contingencias = ["1.00% base técnica"]
        if cantidad_advertencias_estructurales > 0:
            contingencias += 0.5
            ajustes_contingencias.append(
                f"+0.50% por {cantidad_advertencias_estructurales} alerta(s) técnica(s)"
            )
        if tiene_piscina_o_subsuelo or cantidad_construcciones > 1:
            contingencias += 0.5
            ajustes_contingencias.append("+0.50% por construcción múltiple o excavación")
        if plazo_meses > 6:
            contingencias += 0.5
            ajustes_contingencias.append("+0.50% por plazo superior a 6 meses")
        contingencias = min(contingencias, 3.0)
        justificacion["contingencias"] = (
            f"{contingencias:.2f}% ({'; '.join(ajustes_contingencias)})."
        )

        financiamiento_modalidad = proyecto.modalidad_financiamiento
        if financiamiento_modalidad == ModalidadFinanciamientoEnum.PROPIETARIO_ANTICIPO.value:
            financiamiento = 0.0
            justificacion["financiamiento"] = (
                "0.00%: fondos propios con anticipo y acopio."
            )
        elif financiamiento_modalidad == ModalidadFinanciamientoEnum.CERTIFICACION_MENSUAL.value:
            financiamiento = 1.5 if plazo_meses > 6 else 1.0
            justificacion["financiamiento"] = (
                f"{financiamiento:.2f}%: desfasaje entre pago de jornales y "
                "cobro de certificados."
            )
        else:
            financiamiento = 3.5
            justificacion["financiamiento"] = "3.50%: financiación externa o crédito bancario."

        condicion_fiscal = proyecto.condicion_fiscal
        if condicion_fiscal == CondicionFiscalEnum.CONSUMIDOR_FINAL.value:
            impuestos = 0.0
            justificacion["impuestos"] = (
                "0.00%: se considera que el IVA está incluido en precios minoristas."
            )
        elif condicion_fiscal == CondicionFiscalEnum.MONOTRIBUTO.value:
            impuestos = 3.5
            justificacion["impuestos"] = (
                "3.50%: estimación de Ingresos Brutos y tasa municipal."
            )
        else:
            impuestos = 18.23
            justificacion["impuestos"] = (
                "18.23%: estimación integral de carga tributaria para Responsable Inscripto."
            )

        factor_k.cioc_porcentaje = cioc
        factor_k.ciop_porcentaje = ciop
        factor_k.contingencias_porcentaje = contingencias
        factor_k.financiamiento_porcentaje = financiamiento
        factor_k.utilidad_porcentaje = utilidad
        factor_k.impuestos_porcentaje = impuestos
        factor_k.plazo_meses_calculado = plazo_meses
        factor_k.desglose_justificacion = justificacion
        cls._sincronizar_y_calcular(factor_k)
        db.flush()
        return factor_k

    @staticmethod
    def _sincronizar_y_calcular(factor_k: FactorKProyecto) -> None:
        """Sincroniza los campos porcentuales históricos y calcula K encadenado."""
        gastos_generales = (factor_k.cioc_porcentaje + factor_k.ciop_porcentaje) / 100.0
        gastos_financieros = (
            factor_k.contingencias_porcentaje + factor_k.financiamiento_porcentaje
        ) / 100.0
        beneficio = factor_k.utilidad_porcentaje / 100.0
        impuestos = factor_k.impuestos_porcentaje / 100.0

        factor_k.gastos_generales_pct = round(gastos_generales, 5)
        factor_k.gastos_financieros_pct = round(gastos_financieros, 5)
        factor_k.beneficio_pct = round(beneficio, 5)
        factor_k.gastos_impositivos_pct = round(impuestos, 5)
        factor_k.factor_k_calculado = round(
            (1 + gastos_generales)
            * (1 + gastos_financieros)
            * (1 + beneficio)
            * (1 + impuestos),
            5,
        )
