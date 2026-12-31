from datetime import date, datetime
import enum
import uuid
from typing import Any

from sqlalchemy import Boolean, Float, Integer, String, Text, ForeignKey, DateTime, Date, JSON
from sqlalchemy.dialects.postgresql import UUID as pgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class ModalidadEjecucionEnum(str, enum.Enum):
    AUTOCONSTRUCCION = "autoconstruccion"
    CONTRATISTA = "contratista"
    EMPRESA_CONSTRUCTORA = "empresa_constructora"


class TipoUbicacionEnum(str, enum.Enum):
    URBANA_LOCAL = "urbana_local"
    SUBURBANA = "suburbana"
    FORANEA = "foranea"


class ModalidadFinanciamientoEnum(str, enum.Enum):
    PROPIETARIO_ANTICIPO = "propietario_anticipo"
    CERTIFICACION_MENSUAL = "certificacion_mensual"
    CREDITO_BANCARIO = "credito_bancario"


class CondicionFiscalEnum(str, enum.Enum):
    CONSUMIDOR_FINAL = "consumidor_final"
    MONOTRIBUTO = "monotributo"
    RESPONSABLE_INSCRIPTO = "responsable_inscripto"


class Rubro(Base):
    __tablename__ = "rubro"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    codigo: Mapped[str] = mapped_column(String(50))
    nombre: Mapped[str] = mapped_column(String(255))
    orden: Mapped[int] = mapped_column(Integer)
    porcentaje_referencia: Mapped[float | None] = mapped_column(Float, nullable=True)

    items: Mapped[list["ItemPresupuesto"]] = relationship(
        "ItemPresupuesto", back_populates="rubro", cascade="all, delete-orphan"
    )


class ItemPresupuesto(Base):
    __tablename__ = "item_presupuesto"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rubro_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("rubro.id"), index=True)
    codigo: Mapped[str] = mapped_column(String(50))
    descripcion: Mapped[str] = mapped_column(Text)
    unidad: Mapped[str] = mapped_column(String(50))
    costo_unitario_referencia: Mapped[float | None] = mapped_column(Float, nullable=True)
    fecha_precio: Mapped[date | None] = mapped_column(Date, nullable=True)
    sistema_constructivo: Mapped[str] = mapped_column(String(100), default="mamposteria")

    rubro: Mapped["Rubro"] = relationship("Rubro", back_populates="items")
    insumos: Mapped[list["InsumoItem"]] = relationship(
        "InsumoItem", back_populates="item", cascade="all, delete-orphan"
    )
    componentes: Mapped[list["Componente"]] = relationship("Componente", back_populates="item")


class ProductoCorralon(Base):
    __tablename__ = "producto_corralon"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    codigo: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(255))
    categoria: Mapped[str] = mapped_column(String(50), default="material")  # material, mano_de_obra, equipo
    unidad_calculo: Mapped[str] = mapped_column(String(50))  # kg, m3, u, m, l, h, m2
    presentacion_comercial: Mapped[str] = mapped_column(String(100))  # Bolsa 25 kg, Barra 12 m, Unidad, m3
    cantidad_por_presentacion: Mapped[float] = mapped_column(Float, default=1.0)
    precio_presentacion: Mapped[float] = mapped_column(Float, default=0.0)
    proveedor: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fecha_actualizacion: Mapped[date | None] = mapped_column(
        Date, nullable=True, server_default=func.current_date()
    )

    insumos_item: Mapped[list["InsumoItem"]] = relationship(
        "InsumoItem", back_populates="producto"
    )

    @property
    def precio_unitario_calculo(self) -> float:
        if self.cantidad_por_presentacion and self.cantidad_por_presentacion > 0:
            return round(float(self.precio_presentacion) / float(self.cantidad_por_presentacion), 6)
        return 0.0


class InsumoItem(Base):
    __tablename__ = "insumo_item"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("item_presupuesto.id"), index=True)
    producto_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("producto_corralon.id"), index=True, nullable=True
    )
    tipo: Mapped[str] = mapped_column(String(50))  # material, mano_de_obra, equipo
    descripcion: Mapped[str] = mapped_column(Text)
    unidad: Mapped[str] = mapped_column(String(50))
    rendimiento: Mapped[float] = mapped_column(Float)
    precio_unitario: Mapped[float] = mapped_column(Float)

    item: Mapped["ItemPresupuesto"] = relationship("ItemPresupuesto", back_populates="insumos")
    producto: Mapped["ProductoCorralon | None"] = relationship(
        "ProductoCorralon", back_populates="insumos_item"
    )
    componentes_material: Mapped[list["ComponenteMaterial"]] = relationship(
        "ComponenteMaterial", back_populates="insumo", cascade="all, delete-orphan"
    )


class ManoDeObra(Base):
    __tablename__ = "mano_de_obra"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    categoria: Mapped[str] = mapped_column(String(100))
    precio_hora: Mapped[float] = mapped_column(Float)
    fecha_actualizacion: Mapped[date | None] = mapped_column(Date, nullable=True, server_default=func.current_date())


class Usuario(Base):
    __tablename__ = "usuario"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    proyectos: Mapped[list["Proyecto"]] = relationship(
        "Proyecto", back_populates="usuario", cascade="all, delete-orphan"
    )


class Proyecto(Base):
    __tablename__ = "proyecto"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("usuario.id"), index=True)
    nombre: Mapped[str] = mapped_column(String(255))
    ubicacion: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estado: Mapped[str] = mapped_column(String(50), default="activo")
    share_token: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    modalidad_ejecucion: Mapped[str] = mapped_column(String(50), default="autoconstruccion")
    tipo_ubicacion: Mapped[str] = mapped_column(String(50), default="urbana_local")
    modalidad_financiamiento: Mapped[str] = mapped_column(String(50), default="propietario_anticipo")
    condicion_fiscal: Mapped[str] = mapped_column(String(50), default="consumidor_final")
    plazo_meses_manual: Mapped[int | None] = mapped_column(Integer, nullable=True)
    presupuesto_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    usuario: Mapped["Usuario"] = relationship("Usuario", back_populates="proyectos")
    factor_k: Mapped["FactorKProyecto"] = relationship(
        "FactorKProyecto", back_populates="proyecto", uselist=False, cascade="all, delete-orphan"
    )
    construcciones: Mapped[list["Construccion"]] = relationship(
        "Construccion", back_populates="proyecto", cascade="all, delete-orphan"
    )
    exportaciones: Mapped[list["Exportacion"]] = relationship(
        "Exportacion", back_populates="proyecto", cascade="all, delete-orphan"
    )
    advertencias: Mapped[list["Advertencia"]] = relationship(
        "Advertencia", back_populates="proyecto", cascade="all, delete-orphan"
    )

class FactorKProyecto(Base):
    __tablename__ = "factor_k_proyecto"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    proyecto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("proyecto.id"), unique=True, index=True)
    cioc_porcentaje: Mapped[float] = mapped_column(Float, default=0.0)
    ciop_porcentaje: Mapped[float] = mapped_column(Float, default=4.5)
    contingencias_porcentaje: Mapped[float] = mapped_column(Float, default=1.0)
    financiamiento_porcentaje: Mapped[float] = mapped_column(Float, default=0.0)
    utilidad_porcentaje: Mapped[float] = mapped_column(Float, default=0.0)
    impuestos_porcentaje: Mapped[float] = mapped_column(Float, default=0.0)
    gastos_generales_pct: Mapped[float] = mapped_column(Float, default=0.045)
    beneficio_pct: Mapped[float] = mapped_column(Float, default=0.0)
    gastos_financieros_pct: Mapped[float] = mapped_column(Float, default=0.01)
    gastos_impositivos_pct: Mapped[float] = mapped_column(Float, default=0.0)
    factor_k_calculado: Mapped[float] = mapped_column(Float, default=1.05545)
    plazo_meses_calculado: Mapped[int] = mapped_column(Integer, default=4)
    es_automatico: Mapped[bool] = mapped_column(Boolean, default=True)
    desglose_justificacion: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    proyecto: Mapped["Proyecto"] = relationship("Proyecto", back_populates="factor_k")


class Construccion(Base):
    __tablename__ = "construccion"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    proyecto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("proyecto.id"), index=True)
    nombre: Mapped[str] = mapped_column(String(255))
    tipo: Mapped[str] = mapped_column(String(100)) # vivienda, garaje, quincho, etc.

    proyecto: Mapped["Proyecto"] = relationship("Proyecto", back_populates="construcciones")
    componentes: Mapped[list["Componente"]] = relationship(
        "Componente", back_populates="construccion", cascade="all, delete-orphan"
    )
    componentes_automaticos: Mapped[list["ComponenteAutomatico"]] = relationship(
        "ComponenteAutomatico", back_populates="construccion", cascade="all, delete-orphan"
    )


class Componente(Base):
    __tablename__ = "componente"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    construccion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("construccion.id"), index=True)
    item_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("item_presupuesto.id"), index=True, nullable=True)
    tipo: Mapped[str] = mapped_column(String(100))
    sistema_constructivo: Mapped[str] = mapped_column(String(100), default="mamposteria")
    ancho: Mapped[float | None] = mapped_column(Float, nullable=True)
    largo: Mapped[float | None] = mapped_column(Float, nullable=True)
    alto: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_calculado: Mapped[float | None] = mapped_column(Float, nullable=True)
    posicion_canvas: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    construccion: Mapped["Construccion"] = relationship("Construccion", back_populates="componentes")
    item: Mapped["ItemPresupuesto"] = relationship("ItemPresupuesto", back_populates="componentes")
    materiales: Mapped[list["ComponenteMaterial"]] = relationship(
        "ComponenteMaterial", back_populates="componente", cascade="all, delete-orphan"
    )


class ComponenteAutomatico(Base):
    __tablename__ = "componente_automatico"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    construccion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("construccion.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(100)) # columna, viga, cimiento
    cantidad: Mapped[float] = mapped_column(Float, default=1.0)
    dimensiones: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    construccion: Mapped["Construccion"] = relationship("Construccion", back_populates="componentes_automaticos")


class ComponenteMaterial(Base):
    __tablename__ = "componente_material"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    componente_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("componente.id"), index=True)
    insumo_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("insumo_item.id"), index=True)
    cantidad_calculada: Mapped[float] = mapped_column(Float)
    precio_snapshot: Mapped[float | None] = mapped_column(Float, nullable=True)

    componente: Mapped["Componente"] = relationship("Componente", back_populates="materiales")
    insumo: Mapped["InsumoItem"] = relationship("InsumoItem", back_populates="componentes_material")


class Exportacion(Base):
    __tablename__ = "exportacion"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    proyecto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("proyecto.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(50)) # pdf, excel
    precios_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    factor_k_snapshot: Mapped[float | None] = mapped_column(Float, nullable=True)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    proyecto: Mapped["Proyecto"] = relationship("Proyecto", back_populates="exportaciones")


class Advertencia(Base):
    __tablename__ = "advertencia"

    id: Mapped[uuid.UUID] = mapped_column(pgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    proyecto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("proyecto.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(100)) # imprevistos, vano_largo, fuera_de_rango
    mensaje: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    proyecto: Mapped["Proyecto"] = relationship("Proyecto", back_populates="advertencias")
