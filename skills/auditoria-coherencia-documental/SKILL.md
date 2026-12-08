---
name: auditoria-coherencia-documental
description: Usar al auditar coherencia numérica de un corpus documental.
version: 1.0.0
---

# Auditoría de coherencia de corpus documental

Cuando N documentos (planes, dosiers, informes) comparten cifras y deben ser coherentes entre sí y
con una fuente canónica. El entregable es un **veredicto** (COHERENTE / NO COHERENTE) + listado de
discrepancias con **ubicación y evidencia**. El auditor extrae, cruza y reporta: no edita contenido
y no compila PDFs (terreno de W18/W19).

## Cuándo usar

Usar al auditar coherencia numérica de un corpus documental.

## Roles y límites (regla de oro del auditor)

- **Escritor (W18)**: corrige `.md`. El corpus se edita en vivo — la auditoría es un objetivo
  móvil.
- **Compilador (W19)**: compila PDFs (Aurora) y refresca túnel.
- **Auditor (W20, tú)**: lee PDFs existentes y `.md`, cruza, reporta. **NO recompiles «para
  auditar»** — pisas la capa de estilo y tu PDF queda desfasado frente a correcciones en curso.
  Si necesitas uno fresco, pídeselo al compilador. **NO edites el contenido** — eso lo corrige
  quien escribe. Tu entregable: informe de discrepancias + veredicto + ubicación línea a línea.
- **Ciclo de corrección**: auditor reporta → escritor corrige → compilador recompila → auditor
  **reejecuta** hasta 0 fallos. Objetivo = COHERENTE con 0 fallos, no «mejor que antes».
- **Orden con guarda: escritor → compilador → servir → auditor.** El compilador NO compila la
  versión final ni refresca el túnel mientras el escritor siga editando: publicar un corpus a medio
  corregir hace que el auditor reporte fallos ya arreglados y que el lector vea una mezcla de cifras
  viejas y nuevas. El escritor avisa cuando el contenido está limpio; solo entonces se compila, se
  sirve y se reaudita. Si una comprobación posterior cambia una cifra, se recompila solo el volumen
  afectado. Quien coordina declara ese orden a los tres roles, no solo al auditor.

## Fuente canónica

Un `cifras_canonicas.json` (o equivalente) es la fuente de verdad: cada concepto → valor + unidad +
`ambito` (scope) + `escenario`. La auditoría cruza documentos contra la fuente canónica, no entre
sí. Si el JSON solo cubre parte del corpus, audita lo restante entre documentos y anota qué falta
para cobertura completa.

## Workflow

1. **Inventario**: extraer todas las cifras numéricas de cada `.md` (con `archivo:linea`) y del
   PDF compilado (pymupdf `get_text()`). Normalizar unidades (G€/M€, TWh/GWh, GW/MW,
   c€/kWh vs €/MWh, h/año, %). Guardar inventario en JSON para reejecución.
2. **Cruce contra canónico**: por cada concepto canónico, encontrar todas las apariciones en el
   corpus. Dos valores distintos para el mismo concepto → **FALLA** con ambas ubicaciones.
3. **Caza de retirados**: figuras deprecatadas (LCOE antiguo, CAPEX viejo…) no deben sobrevivir
   como cifras actuales. Pero un valor retirado dentro de una **nota de retractación** («el
   112,4… era incorrecto», «no 163 ni 107») es una mención histórica legítima: distinguir por
   contexto, no reportar retractaciones como fallos.
4. **Escenarios ≠ incoherencia**: el mismo concepto puede tener valores distintos en **escenarios
   declarados** (demanda 430 vs 480 TWh, nuclear 18/25/30 GW, LOLE por DR). **No es fallo** si
  cada valor está etiquetado con su escenario. **La configuración forma parte del escenario**: la
  misma comparación corrida con parámetros distintos (ancho de corredor, firmeza, factor de almacén,
  parque) es otro escenario; si el texto no declara la configuración, reportar como hallazgo (valor
  sin etiquetar), y si dos cifras de la misma comparación conviven sin nota que las reconcilie,
  escalarlo. FAIL solo cuando dos valores comparten concepto y escenario, o cuando un valor no tiene
  ni etiqueta de escenario ni de configuración.
5. **Aritmética**: sumas componentes = total; coste de propiedad = CAPEX + reposiciones + OPEX;
   factura = c€/kWh × consumo ÷ 12; autonomía = GWh ÷ GW = horas. Recalcular, no confiar. Ver
   `sistema-energetico` para trampas de unidades del dominio.
6. **Forma del PDF** (sobre PDF compilado, no markdown): índice impreso == outline, cero cadenas
   internas de proceso (ver `informes-md-a-pdf` para barrido de prohibidos sensibles a mayúsculas),
   cero marcadores de plantilla sin sustituir, cero secciones en inglés, cero párrafos duplicados.
7. **Túnel vs repo**: comparar cada PDF compilado contra su homólogo servido con `sha256sum`:
   `sha256sum <pdf-repo>` vs `sha256sum <pdf-servido>`. Si difieren → túnel obsoleto → el lector
   ve cifras viejas. mtime engaña; hash no. Mismatch = hallazgo alto.
8. **Informe**: veredicto (COHERENTE / NO COHERENTE) + **causas raíz agrupadas dinámicamente** de
   los hallazgos (no texto fijo, para que la reauditoría tras correcciones sea precisa) +
   hallazgos detallados con **ubicación y evidencia**. Ordenados por severidad.

## Trampas de falso positivo

- **Cruce canónico sin filtro de contexto**: no todos los €/MWh o G€ de un documento corresponden
  a conceptos canónicos — rutas de comparación (B, C), rangos, desgloses por componente también
  aparecen. Filtrar por concepto y unidad antes de reportar; los valores de comparación legítimos
  son INFO, no FAIL.
- **Barrido con IGNORECASE**: `TODO` casando con «todo»/«TODOS» en español, nombres de bot
  casando con verbos («leo» = yo leo). Ver `informes-md-a-pdf`. Usar `(?-i:...)` o sin
  IGNORECASE para marcadores y nombres propios; case-insensitive solo para frases de proceso.
- **Corpus vivo**: otro agente edita `.md` mientras auditas. Toma timestamps antes/después de la
  ejecución; un fallo que desaparece entre corridas es corrección en curso, no ruido. Reaudita
  solo cuando el compilador indique estabilidad.
- **Causas raíz dinámicas**: genera la sección de causas raíz a partir de los hallazgos reales
  (ubicaciones, conteos, valores canónicos), no con texto prose para una corrida específica —
  si no, se queda obsoleta en la reauditoría. Agrupar por concepto compartido (ej: 8 fallos de
  LCOE = una causa raíz, no 8).
- **Retractación ≠ fallo**: un valor retirado en nota de retractación es legítimo. Un valor
  retirado en el cuerpo del documento o resumen ejecutivo es fallo. Distinguir por contexto
  (buscar palabras como «retractación», «incorrecto», «no», «ya no» alrededor del valor).

## Entregable

`auditoria-coherencia.md` con veredicto, causas raíz (agrupadas), hallazgos detallados (concepto,
valores en conflicto, ubicación, qué cambiar), y «qué falta para cobertura completa». Script
reejecutable (`auditoria.py`) junto al informe. Sin push, sin commit.
