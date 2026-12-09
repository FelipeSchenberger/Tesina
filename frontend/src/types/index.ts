// Tipos alineados con los schemas Pydantic declarados en backend/app/schemas/.
export type UUID = string;

export type ModalidadEjecucion = "autoconstruccion" | "contratista" | "empresa_constructora";
export type TipoUbicacion = "urbana_local" | "suburbana" | "foranea";
export type ModalidadFinanciamiento = "propietario_anticipo" | "certificacion_mensual" | "credito_bancario";
export type CondicionFiscal = "consumidor_final" | "monotributo" | "responsable_inscripto";
export type EstadoProyecto = "activo" | "cerrado";

export interface UsuarioCreate {
  nombre: string;
  email: string;
  password: string;
}

export interface UsuarioLogin {
  email: string;
  password: string;
}

export interface UsuarioResponse {
  id: UUID;
  nombre: string;
  email: string;
  created_at: string;
}

export interface UsuarioMeResponse {
  id: UUID;
  nombre: string;
  email: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface ProyectoCreate {
  nombre: string;
  ubicacion?: string | null;
  modalidad_ejecucion?: ModalidadEjecucion;
  tipo_ubicacion?: TipoUbicacion;
  modalidad_financiamiento?: ModalidadFinanciamiento;
  condicion_fiscal?: CondicionFiscal;
  plazo_meses_manual?: number | null;
}

export interface ProyectoUpdate {
  nombre?: string | null;
  ubicacion?: string | null;
  estado?: EstadoProyecto | null;
  modalidad_ejecucion?: ModalidadEjecucion | null;
  tipo_ubicacion?: TipoUbicacion | null;
  modalidad_financiamiento?: ModalidadFinanciamiento | null;
  condicion_fiscal?: CondicionFiscal | null;
  plazo_meses_manual?: number | null;
}

export interface ProyectoListResponse {
  id: UUID;
  nombre: string;
  ubicacion: string | null;
  estado: string;
  modalidad_ejecucion?: string;
  share_token?: string | null;
  updated_at: string;
  factor_k: FactorKResponse | null;
}

export interface ProyectoResponse extends ProyectoListResponse {
  usuario_id: UUID;
  share_token: string | null;
  modalidad_ejecucion: string;
  tipo_ubicacion: string;
  modalidad_financiamiento: string;
  condicion_fiscal: string;
  plazo_meses_manual: number | null;
  created_at: string;
}

export interface ConstruccionCreate {
  nombre: string;
  tipo?: string | null;
}

export interface ConstruccionUpdate {
  nombre?: string | null;
  tipo?: string | null;
}

export interface ConstruccionResponse {
  id: UUID;
  proyecto_id: UUID;
  nombre: string;
  tipo: string | null;
}

export type PosicionCanvas = Record<string, unknown>;

export interface ComponenteCreate {
  item_id?: UUID | null;
  tipo: string;
  sistema_constructivo?: string;
  ancho?: number | null;
  largo?: number | null;
  alto?: number | null;
  posicion_canvas?: PosicionCanvas | null;
}

export interface ComponenteUpdate {
  item_id?: UUID | null;
  tipo?: string | null;
  sistema_constructivo?: string | null;
  ancho?: number | null;
  largo?: number | null;
  alto?: number | null;
  posicion_canvas?: PosicionCanvas | null;
}

export interface ComponenteResponse extends ComponenteCreate {
  id: UUID;
  construccion_id: UUID;
  item_id: UUID | null;
  tipo: string;
  sistema_constructivo?: string;
  ancho: number | null;
  largo: number | null;
  alto: number | null;
  total_calculado: number | null;
  posicion_canvas: PosicionCanvas | null;
  created_at?: string;
}

export interface ParametrosObraFactorK {
  modalidad_ejecucion: ModalidadEjecucion;
  tipo_ubicacion: TipoUbicacion;
  modalidad_financiamiento: ModalidadFinanciamiento;
  condicion_fiscal: CondicionFiscal;
  plazo_meses_manual?: number | null;
}

export interface FactorKResponse {
  id: UUID;
  proyecto_id: UUID;
  cioc_porcentaje: number;
  ciop_porcentaje: number;
  contingencias_porcentaje: number;
  financiamiento_porcentaje: number;
  utilidad_porcentaje: number;
  impuestos_porcentaje: number;
  gastos_generales_pct: number;
  beneficio_pct: number;
  gastos_financieros_pct: number;
  gastos_impositivos_pct: number;
  factor_k_calculado: number;
  plazo_meses_calculado: number;
  es_automatico: boolean;
  desglose_justificacion: Record<string, unknown> | null;
  updated_at: string;
}

export interface FactorKUpdate {
  gastos_generales_pct?: number;
  beneficio_pct?: number;
  gastos_financieros_pct?: number;
  gastos_impositivos_pct?: number;
  cioc_porcentaje?: number;
  ciop_porcentaje?: number;
  contingencias_porcentaje?: number;
  financiamiento_porcentaje?: number;
  utilidad_porcentaje?: number;
  impuestos_porcentaje?: number;
}

export interface ItemPresupuestoResponse {
  id: UUID;
  rubro_id: UUID;
  codigo: string;
  descripcion: string;
  unidad: string;
  costo_unitario_referencia: number | null;
  fecha_precio: string | null;
  sistema_constructivo: string;
}

export interface RubroResponse {
  id: UUID;
  codigo: string;
  nombre: string;
  orden: number;
  porcentaje_referencia: number | null;
  items: ItemPresupuestoResponse[];
}

export interface ComponenteAutomaticoResponse {
  id: UUID;
  construccion_id: UUID;
  tipo: string;
  subtipo: string | null;
  cantidad: number;
  unidad: string;
  dimensiones: Record<string, unknown> | null;
  posicion_canvas: PosicionCanvas | null;
}

export type NivelAdvertencia = "alta" | "warning" | "info" | string;

export interface AdvertenciaResponse {
  id: UUID;
  proyecto_id: UUID;
  tipo: string;
  nivel: NivelAdvertencia;
  mensaje: string;
  created_at: string;
}

export interface ResumenEstructuraResponse {
  total_columnas: number;
  total_vigas: number;
  total_dinteles: number;
  total_cimientos: number;
  volumen_hormigon_m3: number;
  longitud_vigas_ml: number;
  longitud_cimientos_ml: number;
  componentes_manuales_actualizados: number;
}

export interface RecalculoEstructuraResponse {
  proyecto_id: UUID;
  construccion_id: UUID | null;
  componentes_automaticos: ComponenteAutomaticoResponse[];
  advertencias: AdvertenciaResponse[];
  resumen: ResumenEstructuraResponse;
}

export interface InsumoDespieceResponse {
  insumo_id: UUID;
  tipo: string;
  descripcion: string;
  unidad: string;
  rendimiento: number;
  cantidad_calculada: number;
  precio_unitario: number;
  subtotal: number;
  precio_congelado: boolean;
}

export type OrigenPrecio = "despiece_insumos" | "precio_base_item" | "sin_precio" | string;

export interface PresupuestoItemResponse {
  componente_id: UUID;
  construccion_id: UUID;
  es_automatico: boolean;
  tipo_componente: string;
  item_id: UUID | null;
  codigo_item: string | null;
  descripcion: string;
  unidad: string;
  cantidad: number;
  costo_unitario_directo: number;
  costo_directo: number;
  costo_final_con_k: number;
  origen_precio: OrigenPrecio;
  insumos_despiece: InsumoDespieceResponse[];
}

export interface PresupuestoRubroResponse {
  rubro_id: UUID | null;
  codigo: string;
  nombre: string;
  orden: number;
  subtotal_directo: number;
  subtotal_final: number;
  items: PresupuestoItemResponse[];
}

export interface DesgloseFactorKPresupuesto {
  factor_k_calculado: number;
  es_automatico: boolean;
  cioc_porcentaje: number;
  ciop_porcentaje: number;
  contingencias_porcentaje: number;
  financiamiento_porcentaje: number;
  utilidad_porcentaje: number;
  impuestos_porcentaje: number;
  gastos_generales_pct: number;
  gastos_financieros_pct: number;
  beneficio_pct: number;
  gastos_impositivos_pct: number;
  plazo_meses_calculado: number;
  desglose_justificacion: Record<string, unknown> | null;
}

export interface PresupuestoResponse {
  proyecto_id: UUID;
  proyecto_nombre: string;
  estado: string;
  costo_directo_total: number;
  factor_k_aplicado: number;
  costo_total_final: number;
  desglose_factor_k: DesgloseFactorKPresupuesto;
  fecha_precios: string;
  rubros: PresupuestoRubroResponse[];
  advertencias: AdvertenciaResponse[];
}

export interface CierreProyectoResponse {
  proyecto_id: UUID;
  estado: string;
  materiales_congelados: number;
  factor_k_snapshot: number;
  costo_directo_total: number;
  costo_total_final: number;
  fecha_cierre: string;
}
