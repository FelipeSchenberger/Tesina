// Tipos alineados con los schemas Pydantic declarados en backend/app/schemas/.
export type UUID = string;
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
}

export interface ProyectoUpdate {
  nombre?: string | null;
  ubicacion?: string | null;
  estado?: string | null;
}

export interface ProyectoListResponse {
  id: UUID;
  nombre: string;
  ubicacion: string | null;
  estado: string;
  updated_at: string;
  factor_k: FactorKResponse | null;
}

export interface ProyectoResponse extends ProyectoListResponse {
  usuario_id: UUID;
  share_token: string | null;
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
  ancho?: number | null;
  largo?: number | null;
  alto?: number | null;
  posicion_canvas?: PosicionCanvas | null;
}

export interface ComponenteUpdate {
  item_id?: UUID | null;
  tipo?: string | null;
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
  ancho: number | null;
  largo: number | null;
  alto: number | null;
  total_calculado: number | null;
  posicion_canvas: PosicionCanvas | null;
}

export interface FactorKResponse {
  id: UUID;
  proyecto_id: UUID;
  gastos_generales_pct: number;
  beneficio_pct: number;
  gastos_financieros_pct: number;
  gastos_impositivos_pct: number;
  factor_k_calculado: number | null;
  updated_at: string;
}

export interface FactorKUpdate {
  gastos_generales_pct?: number;
  beneficio_pct?: number;
  gastos_financieros_pct?: number;
  gastos_impositivos_pct?: number;
  factor_k_calculado?: number;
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
