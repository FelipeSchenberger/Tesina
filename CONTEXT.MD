# Contexto del proyecto — Tesina Licenciatura en Sistemas de Información
 
## Quién soy
Soy estudiante del último año de la Licenciatura en Sistemas de Información en Concepción del Uruguay, Entre Ríos, Argentina. Estoy desarrollando mi tesina y necesito ayuda para continuar con el diseño e implementación del sistema.
 
---
 
## Qué estoy construyendo
Una **aplicación web para calcular cómputos métricos y presupuestos de construcción**, orientada a propietarios y pequeños constructores que no tienen acceso fácil a un profesional o herramienta formal. El sistema no reemplaza al arquitecto, lo complementa: cubre el momento previo en que el usuario necesita saber si una obra es viable económicamente antes de comprometerse.
 
---
 
## Problemática definida
En el contexto de la construcción residencial, tanto para refacciones como para obras nuevas, los propietarios y pequeños constructores carecen de herramientas digitales accesibles que les permitan obtener estimaciones confiables de cómputos métricos y presupuestos antes de iniciar una obra. El proceso actual depende del criterio informal de albañiles o contratistas, sin metodología estandarizada, o bien requiere contratar profesionales para tareas de estimación preliminar, lo cual representa una barrera económica y de acceso. Esto genera frecuentes desvíos entre el presupuesto inicial y el costo final, abandono de construcciones en curso y decisiones de inversión mal informadas.
 
---
 
## Funcionalidades definidas
 
### Usuarios y proyectos
- El sistema requiere registro obligatorio con cuenta
- Un proyecto puede tener múltiples construcciones (ej: casa + garaje + quincho)
- Los proyectos se pueden compartir con un link público sin que el receptor necesite cuenta (modo lectura)
- Los proyectos tienen estado: activo o cerrado
 
### Canvas y componentes
- El usuario arma su construcción en un **canvas con componentes predefinidos** (basado en React Flow)
- Componentes disponibles: paredes, piso, losa/techo, aberturas (puertas y ventanas), escaleras, baño/cocina (instalaciones), quincho/galpón, garage, pileta, cimientos
- Cada componente se crea con sus dimensiones (ancho, largo, alto según corresponda)
- Los materiales se eligen **en cada componente individualmente al crearlo**
- Los componentes son editables después de creados, desde el formulario o desde el canvas
- El canvas es de vista y organización; los datos que importan para el cálculo son los del formulario
 
### Componentes automáticos (el sistema los calcula solo)
- **Columnas**: una cada 3 metros de pared como máximo, siempre en esquinas y encuentros de muros
- **Vigas**: según los vanos de techo definidos
- **Cimientos**: según el perímetro total de muros
- El usuario ve estos componentes en el resumen pero no los carga manualmente
- Si un vano supera los 5 metros, el sistema avisa que puede requerir consulta profesional
 
### Precios y cálculos
- Los precios de materiales se actualizan automáticamente mientras el proyecto está activo
- Al exportar o cerrar el proyecto, los precios se congelan (snapshot) para preservar el presupuesto histórico
- El costo unitario de cada ítem se calcula como: costo directo × Factor K
- El Factor K incluye gastos generales, beneficio, gastos financieros e impositivos (valor de referencia: 1.54132)
- El sistema muestra siempre la fecha de última actualización de precios
- La actualización de precios se hace manualmente por el administrador usando las planillas del CAPSF, con un conector al índice del INDEC como complemento
 
### IA y asistente
- El sistema tiene un **asistente de IA conversacional** embebido
- El asistente puede responder dudas del usuario y **modificar datos del proyecto directamente**
- El asistente da consejos contextuales (ej: si una pared es muy larga sin columnas, avisa)
- El componente de IA también estima la mano de obra con un rango mínimo/máximo y margen de incertidumbre explícito, basado en índices UOCRA/INDEC
 
### Margen de imprevistos
- El sistema genera una **advertencia automática** sobre el margen de imprevistos
- No es un porcentaje fijo elegido por el usuario, sino una alerta del sistema
 
### Exportación
- Exporta en **PDF y Excel**
- El Excel tiene 4 hojas:
  1. Resumen del proyecto (totales por rubro y porcentaje de incidencia)
  2. Cómputo detallado (ítems con unidad, cantidad calculada, costo unitario, subtotal)
  3. Materiales (lista con cantidades y precios a la fecha del snapshot)
  4. Advertencias (margen de imprevistos, ítems fuera de rango, fecha de precios usada)
 
---
 
## Stack tecnológico definido
- **Frontend**: React + TypeScript, con React Flow para el canvas
- **Backend**: Python con FastAPI
- **Base de datos**: PostgreSQL
- **IA/ML**: Scikit-learn dentro del backend Python para estimación de mano de obra; API de modelo de lenguaje para el asistente conversacional
- **Exportación**: openpyxl para Excel, WeasyPrint para PDF
 
---
 
## Modelo de base de datos completo
 
### Tablas principales
- **USUARIO**: id, nombre, email, password_hash, created_at
- **PROYECTO**: id, usuario_id, nombre, ubicacion, estado, share_token, created_at, updated_at
- **CONSTRUCCION**: id, proyecto_id, nombre, tipo
- **COMPONENTE**: id, construccion_id, item_id, tipo, ancho, largo, alto, total_calculado, posicion_canvas (json)
- **COMPONENTE_AUTOMATICO**: id, construccion_id, tipo, cantidad, dimensiones (json)
 
### Ítems y cálculos
- **RUBRO**: id, codigo, nombre, orden, porcentaje_referencia
- **ITEM_PRESUPUESTO**: id, rubro_id, codigo, descripcion, unidad
- **ANALISIS_PRECIO**: id, item_id, costo_directo, factor_k, costo_unitario_final
- **INSUMO_ANALISIS**: id, analisis_id, tipo (material/mano_de_obra/equipo), descripcion, unidad, rendimiento, precio_unitario, precio_parcial
- **MANO_DE_OBRA**: id, categoria, precio_hora, fecha_actualizacion
- **FACTOR_K**: id, descripcion, porcentaje, formula, vigencia
 
### Salidas
- **EXPORTACION**: id, proyecto_id, tipo, precios_snapshot (json), factor_k_snapshot, fecha
- **ADVERTENCIA**: id, proyecto_id, tipo, mensaje, created_at
- **COMPONENTE_MATERIAL**: id, componente_id, material_id, cantidad_calculada, precio_snapshot
 
---
 
## Fuentes de datos disponibles
Tengo planillas oficiales del CAPSF (Colegio de Arquitectos de la Provincia de Santa Fe) de febrero 2026:
- **Planilla_Insumos**: lista de materiales con precio unitario por kg/m²
- **Planilla_Presupuesto_online**: ítems de obra con descripción, unidad, costo unitario por rubro
- **Planilla_Rubros**: presupuesto de vivienda duplex 100m² con porcentajes de incidencia por rubro
- **DO1_BERTOLDI_ECHEVERRIA**: trabajo académico con hojas de Lista de Tareas, Cómputo (ancho×largo×alto por ítem), Análisis de Precios (materiales+mano de obra+rendimientos), Factor K, Gastos Generales y Método Crítico
 
---
 
## Orden de desarrollo definido
1. Base de datos y API mínima (crear tablas, endpoints básicos: usuario, proyecto, componente)
2. Lógica de cálculo (reglas de cómputo en Python: dimensiones → ítems → cantidades)
3. Frontend básico (React conectado a la API, formularios simples)
4. Canvas y exportación (React Flow + openpyxl/WeasyPrint)
5. IA y asistente (última etapa)
 
---
 
## Limitaciones definidas del sistema
- El sistema asume que el usuario cuenta con un diseño previo o criterio básico sobre la obra
- El alcance es estimación de cómputos y costos, no asesoramiento estructural ni diseño arquitectónico
- Válido para construcción residencial simple de una o dos plantas con mampostería tradicional o steel frame
- No aplica para estructuras de hormigón armado complejo, edificios, suelos blandos o zonas sísmicas
 
---
 
## Próximo paso pendiente
Arrancar con la **estructura de carpetas del proyecto y el primer endpoint de FastAPI**, incluyendo la conexión a PostgreSQL y el modelo de base de datos implementado con SQLAlchemy.