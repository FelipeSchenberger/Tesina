# Tabla de rendimientos — Sistema de presupuestos de construcción
# Consolidado de fuentes: PDFs académicos de cátedra + propdata.com.ar + DO1_BERTOLDI_ECHEVERRIA

## FUENTES
# [1] PDF "Cálculo de Rendimientos" — material de cátedra universitaria
# [2] PDF "Rendimiento de Materiales" — apuntes de cátedra universitaria  
# [3] propdata.com.ar — consultado 2026 (requiere URL exacta para citar en tesina)
# [4] DO1_BERTOLDI_ECHEVERRIA.xlsx — trabajo académico LSI

## NOTAS GENERALES
# - Todos los rendimientos son por UNIDAD DEL ÍTEM (m², m³, ml según corresponda)
# - Los precios unitarios de los insumos vienen de Planilla_Insumos_Feb2026.xls
# - Coeficientes de aporte usados: Cemento Portland=0.47, Arena fina=0.54, Arena gruesa=0.67, Grava=0.66, Cascote=0.60
# - γ Cemento = 1400 kg/m³

---

## 1. MAMPOSTERÍA — Paredes (rendimiento por m²)

### Ladrillo hueco cerámico 18x18x33 — Pared de 18cm (soga)
# Fuente: [3] — aparejo de soga, pared exterior o divisoria
# item_codigo: 4.06
# unidad_item: m²
- ladrillo_hueco_18x18x33: 16 unidades
- cemento_albanileria: 2.0 kg
- arena_fina: 0.015 m³

### Ladrillo hueco cerámico 18x18x33 — Pared de 33cm (inglés)
# Fuente: [3] — aparejo inglés, mayor aislación térmica
# item_codigo: 4.06 variante
# unidad_item: m²
- ladrillo_hueco_18x18x33: 30 unidades
- cemento_albanileria: 3.5 kg
- arena_fina: 0.025 m³

### Ladrillo común macizo — Pared de 12cm (soga)
# Fuente: [3] — tabique divisorio interior
# item_codigo: 4.02
# unidad_item: m²
- ladrillo_comun_macizo: 28 unidades
- cemento_albanileria: 2.8 kg
- arena_fina: 0.020 m³

### Ladrillo tubular 11cm (aparejo soga)
# Fuente: [1] — muro ladrillo tubular b=0.11, h=0.09, L=0.23, r=0.015
# item_codigo: 4.04 (aproximado, ladrillo hueco 8cm)
# unidad_item: m²
# Cálculo: 39 ladrillos/m², vol mortero = 0.0165 m³/m², dosificación 1:5
- ladrillo_tubular: 39 unidades
- cemento_albanileria: 5.28 kg   # = 320.37 kg/m³ × 0.0165 m³
- arena_fina: 0.010 m³           # = 0.62 m³/m³ × 0.0165 m³

### Cimiento corrido — Ladrillo común (por m³)
# Fuente: [1] — dosificación 1:3, ladrillo 11x9x23, r=0.015
# item_codigo: 3.01 (zapata corrida)
# unidad_item: m³
# Cálculo: 311 ladrillos/m³, vol mortero = 0.292 m³/m³
- ladrillo_comun: 311 unidades
- cemento_portland: 178.45 kg    # = (1.0 × 1400 × 0.292) / 2.29
- arena_fina: 1.31 m³            # = (3.0/2.29) × 0.292

---

## 2. ESTRUCTURAS H°A° — Hormigón (rendimiento por m³)

### Hormigón armado H21 — Dosificación 1:2:3
# Fuente: [1] y [3] — para losas, vigas y columnas
# item_codigo: 3.08 (columna), 3.10 (viga), 3.12 (losa maciza)
# unidad_item: m³
# Cálculo: vol aparente = 4.33, γ Cemento = 1400 kg/m³
- cemento_portland: 323.33 kg    # = (1.0 × 1400) / 4.33
- arena_gruesa: 0.46 m³          # = 2.0 / 4.33
- grava: 0.69 m³                 # = 3.0 / 4.33
# NOTA: El hierro se calcula por separado según el elemento

### Hierro para vigas H°A° — Viga 20x40cm (por m³ de viga)
# Fuente: [1] — viga L=10m, b=0.20, h=0.40, armadura 2Ø10 sup + 3Ø12 inf + estribos Ø6 c/15cm
# item_codigo: 3.10
# unidad_item: m³
- hierro_acero: 76.69 kg         # = 69.72 kg/m³ + 10% desperdicio

### Hierro para columnas — referencia general
# Fuente: [2] — cuantía típica columnas residenciales
# item_codigo: 3.08
# unidad_item: m³
- hierro_acero: 85.0 kg          # valor de referencia bibliográfico, confirmar con profesional

---

## 3. REVOQUES (rendimiento por m²)

### Revoque (mortero cemento, dosificación 1:3, espesor 2cm)
# Fuente: [1] — vol aparente = 2.33
# item_codigo: 7.xx
# unidad_item: m²
# Cálculo: vol revoque = 1×1×0.02 = 0.02 m³/m²
- cemento_portland: 12.017 kg    # = 600.86 kg/m³ × 0.02
- arena_fina: 0.026 m³           # = 1.29 m³/m³ × 0.02

### Revoque grueso interior (1:1:4, espesor 2cm)
# Fuente: [3] — capa de nivelación sobre mampostería
# item_codigo: 7.01
# unidad_item: m²
- cemento_portland: 2.5 kg
- cal_hidratada: 2.5 kg
- arena_fina: 0.014 m³

### Revoque fino interior (1:2, espesor 0.5cm)
# Fuente: [3] — terminación lisa sobre revoque grueso
# item_codigo: 7.02
# unidad_item: m²
- cal_hidratada: 3.0 kg
- arena_fina: 0.004 m³

---

## 4. CONTRAPISOS (rendimiento por m²)

### Contrapiso con cascote — espesor 5cm
# Fuente: [1] — dosificación 1:3:4, vol aparente = 5.21
# item_codigo: 8.xx
# unidad_item: m²
# Cálculo: vol contrapiso = 1×1×0.05 = 0.05 m³/m²
- cemento_portland: 13.44 kg     # = 268.71 kg/m³ × 0.05
- arena_fina: 0.029 m³           # = 0.58 m³/m³ × 0.05
- cascote_molido: 0.038 m³       # = 0.77 m³/m³ × 0.05

### Contrapiso con grava — espesor 7cm
# Fuente: [1] — dosificación 1:3:4, vol aparente = 5.45
# item_codigo: 8.xx variante
# unidad_item: m²
# Cálculo: vol contrapiso = 1×1×0.07 = 0.07 m³/m²
- cemento_portland: 17.98 kg     # = 256.88 kg/m³ × 0.07
- arena_fina: 0.039 m³           # = 0.55 m³/m³ × 0.07
- grava: 0.051 m³                # = 0.73 m³/m³ × 0.07

### Contrapiso tradicional — espesor 8cm (referencia)
# Fuente: [3]
# item_codigo: 8.xx
# unidad_item: m²
- cemento_portland: 16.0 kg
- arena_gruesa: 0.03 m³
- cascote_molido: 0.04 m³

---

## 5. COEFICIENTES DE APORTE (para cálculos futuros)
# Fuente: [1] — tabla de coeficientes
# Se usan para calcular rendimientos de nuevos ítems
- arena_gruesa_humeda: 0.63
- arena_mediana_humeda: 0.60
- arena_gruesa_seca: 0.67
- arena_fina_seca: 0.54
- cal_pasta: 1.00
- cal_polvo: 0.45
- grava_canto_rodado: 0.66
- cascote_ladrillo: 0.60
- cemento_portland: 0.47
- piedra_partida: 0.51
- γ_cemento: 1400  # kg/m³

---

## ÍTEMS PENDIENTES (sin rendimiento definido aún)
# Conseguir antes de implementar el módulo de cálculo completo:
- Ladrillo hueco 8cm (item 4.04): faltan rendimientos específicos
- Ladrillo hueco 12cm (item 4.05): faltan rendimientos específicos
- Losa de viguetas + bovedillas (item 3.14): rendimiento complejo, consultar profesional
- Pisos cerámicos y porcelanato (item 11.xx): adhesivo + pastina por m²
- Capas aisladoras / hidrófugo (item 5.xx): membrana o hidrófugo en muros
- Pintura látex interior/exterior (item 15.xx): litros por m²
- Carpinterías (item 13.xx): precio por unidad, sin rendimiento de materiales