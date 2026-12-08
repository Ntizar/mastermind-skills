---
name: reglas-karpathy
description: "Usar al escribir o editar código: 4 reglas anti-slop."
version: 2.0.0
license: MIT
tags: [codigo, calidad, disciplina, anti-slop]
metadata:
  hermes:
    tags: [codigo, calidad, disciplina, anti-slop]
    related_skills: [edicion-verificada-de-codigo, analisis-impacto-cambios]
    origin: andrej-karpathy-skills (multica-ai)
---

# Reglas Karpathy

Guías de comportamiento para reducir los errores típicos de un agente LLM al programar: cuatro reglas duras de disciplina. No son un método de arquitectura ni sustituyen a los tests: el sesgo es precaución antes que velocidad, y en tareas triviales manda el juicio. Funcionan si produces menos cambios innecesarios en diffs, menos reescrituras por sobre-ingeniería y preguntas de aclaración ANTES de implementar, no después de fallar.

## Cuándo usar

- "Voy a añadir esto, ¿por dónde empiezo?" — antes de escribir código nuevo.
- "El diff me ha crecido y no era lo que pedí."
- "No tengo claro qué quieres exactamente" o hay dos lecturas posibles del encargo.
- "Esto se puede hacer más simple" / el código empieza a tener ramas que nunca se usan.
- "Arregla el bug", "añade validación", "refactoriza X" — encargos sin criterio de éxito.

No usar para: tareas triviales donde ya está claro qué hay que hacer; en esas, usa juicio.

## Resumen

- Cuatro reglas, en este orden: piensa antes de codificar, simplicidad primero, cambios quirúrgicos, ejecución guiada por objetivos.
- Ninguna regla autoriza funcionalidades no pedidas, abstracciones de un solo uso, "flexibilidad" ni manejo de errores para escenarios imposibles.
- El test que resume la regla 3: cada línea cambiada debe trazarse directamente a la petición del usuario.
- Criterio de éxito fuerte = iteras solo. Criterio débil ("que funcione") = aclaraciones constantes.
- Supuestos explícitos y preguntas ANTES de implementar; nunca después de fallar.

## Procedimiento

1. **Piensa antes de codificar.** No asumas. No escondas confusión. Saca a la luz los tradeoffs.
   - Enuncia explícitamente tus supuestos. Si dudas, pregunta.
   - Si hay varias interpretaciones posibles, preséntalas todas: no elijas una en silencio.
   - Si existe un enfoque más simple, dilo. Empuja atrás cuando esté justificado.
   - Si algo no está claro, PARA. Nombra qué te confunde y pregunta.
   Hecho cuando: la petición está reformulada con sus supuestos a la vista y, si había ambigüedad, la pregunta está hecha antes de tocar código.

2. **Simplicidad primero.** El código mínimo que resuelve el problema. Nada especulativo.
   - Nada de funcionalidades no pedidas.
   - Nada de abstracciones para código de un solo uso.
   - Nada de "flexibilidad" o configurabilidad no solicitada.
   - Nada de manejo de errores para escenarios imposibles.
   - Si escribiste 200 líneas y podían ser 50, reescríbelo.
   Pregunta de control: "¿Un ingeniero senior diría que esto está sobre-complicado?" Si sí, simplifica.
   Hecho cuando: la pregunta de control se responde "no" y no queda ninguna rama para un escenario imposible.

3. **Cambios quirúrgicos.** Toca solo lo que debes. Limpia solo tu propio desorden.
   Al editar código existente:
   - No "mejores" código, comentarios ni formato adyacentes.
   - No refactorices lo que no está roto.
   - Iguala el estilo existente, aunque lo harías distinto.
   - ¿Código muerto no relacionado? Menciónalo; NO lo borres.
   Cuando tus cambios creen huérfanos:
   - Elimina imports/variables/funciones que TUS cambios dejaron sin uso.
   - No elimines código muerto preexistente salvo que te lo pidan.
   Hecho cuando: cada línea del diff se traza a la petición del usuario (el test de la regla).

4. **Ejecución guiada por objetivos.** Define criterios de éxito. Itera hasta verificar.
   Convierte tareas en objetivos verificables:
   - "Añade validación" → "escribe tests de inputs inválidos y hazlos pasar".
   - "Arregla el bug" → "escribe un test que lo reproduzca y hazlo pasar".
   - "Refactoriza X" → "tests en verde antes y después".

   Para tareas multi-paso, enuncia un plan breve:

```
1. [paso] → verificar: [chequeo]
2. [paso] → verificar: [chequeo]
```

   Los criterios fuertes permiten iterar de forma autónoma. Los débiles ("que funcione") exigen aclaraciones constantes.
   Hecho cuando: cada paso del plan tiene su chequeo y ese chequeo se ha ejecutado de verdad.

## Pitfalls

- El sesgo es precaución antes que velocidad, pero en tareas triviales hay que usar juicio: convertir la regla 1 en un interrogatorio por un `rename` es el fallo opuesto.
- Preguntar después de fallar no es la regla 1. Si la aclaración llega con el código ya escrito, se ha incumplido.
- "Ya que estoy aquí" no es un cambio quirúrgico: mejorar código, comentarios o formato adyacentes. Se detecta en cuanto una línea del diff no se traza a la petición.
- Reescribir por sobre-ingeniería: si el diff crece más allá de lo pedido y la pregunta de control da "sí", el trabajo se tira y se reescribe, no se parchea.
- Declarar la verificación sin ejecutarla no es verificación. El criterio existe cuando se ha corrido y se ha visto el resultado.
- Un criterio débil ("que funcione") no es un fallo del agente sino del encargo: obliga a aclaraciones constantes, así que se reformula antes de empezar.

## Verificación

- Test de la regla 3: recorre el diff línea a línea; toda línea sin traza directa a la petición del usuario se quita.
- Regla 2: la pregunta de control "¿Un ingeniero senior diría que esto está sobre-complicado?" respondida "no". Si escribiste 200 líneas y podían ser 50, se reescribe.
- Regla 4: tests en verde antes y después del refactor; para el bug, un test que falla antes y pasa después.
- En Hermes: usa `terminal` para ejecutar la verificación real, no la declares sin ejecutarla.
- Resultado esperado del conjunto: menos cambios innecesarios en diffs, menos reescrituras por sobre-ingeniería y preguntas de aclaración ANTES de implementar.
