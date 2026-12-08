---
name: pdf-optimizacion
version: 1.0.0
author: Leo (Mastermind)
license: MIT
description: Usar al reducir un PDF para entrega por canales limitados.
tags: [pdf, optimizacion, entrega, movil]
related_skills: [informes-md-a-pdf]
---

# Optimización de PDF para entrega

Cuando un PDF existe pero es demasiado grande para el canal de entrega (adjunto de Conduit, email,
transferencia limitada). El objetivo: reducir tamaño sin perder legibilidad.

## Cuándo usar

- PDF > 2 MB y se va a enviar por adjunto de móvil o email con límite
- El usuario pide «versión ligera» o «versión móvil»
- La entrega por MEDIA falla y se necesita una vía alternativa

## Receta

1. **Extraer imágenes con pymupdf**:
   ```python
   import pymupdf
   doc = pymupdf.open("documento.pdf")
   for page_num in range(doc.page_count):
       page = doc[page_num]
       for img in page.get_images(full=True):
           xref = img[0]
           pix = pymupdf.Pixmap(doc, xref)
   ```

2. **Redimensionar con OpenCV**:
   ```python
   import cv2
   import numpy as np
   
   # Convertir a array
   img_data = np.frombuffer(pix.samples, dtype=np.uint8)
   img_array = img_data.reshape(pix.height, pix.width, 3)
   img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
   
   # Redimensionar a 100 DPI (suficiente para móvil)
   target_dpi = 100
   page_width_in = page.rect.width / 72
   target_px = int(page_width_in * target_dpi)
   
   if pix.width > target_px:
       scale = target_px / pix.width
       new_size = (int(pix.width * scale), int(pix.height * scale))
       img_array = cv2.resize(img_array, new_size, interpolation=cv2.INTER_AREA)
   ```

3. **Codificar como JPEG**:
   ```python
   _, jpeg_buffer = cv2.imencode('.jpg', img_array, [cv2.IMWRITE_JPEG_QUALITY, 65])
   jpeg_data = jpeg_buffer.tobytes()
   ```

4. **Reemplazar en el PDF** — **USAR `page.replace_image()`, NO `doc.update_stream()`**:
   ```python
   # ❌ ESTO NO FUNCIONA — deja cajas negras
   doc.update_stream(xref, jpeg_data)
   
   # ✅ ESTO SÍ FUNCIONA
   page.replace_image(xref, stream=jpeg_data)
   ```

5. **Guardar con optimización**:
   ```python
   doc.save("documento-movil.pdf", garbage=4, deflate=True, clean=True)
   doc.close()
   ```

6. **Verificar legibilidad**:
   - Renderizar 3-4 páginas representativas (una con mapa, una con tabla, una con gráfico)
   - Usar `vision_analyze` para confirmar que se lee bien
   - Si una figura queda ilegible, subir solo esa figura a mayor DPI

## Parámetros recomendados

| Objetivo | DPI | JPEG quality | Reducción típica |
|----------|-----|--------------|------------------|
| Móvil (Conduit, email) | 100 | 65 | 80-90% |
| Tablet | 120 | 70 | 70-80% |
| Desktop (ahorro) | 150 | 75 | 50-60% |

## Vía alternativa: túnel serveo (URL HTTPS temporal)

Cuando el adjunto no abre en el móvil y se necesita una URL ya. Sirve la carpeta en local y expónla:

```bash
# servidor local en la carpeta de los PDF
python3 -m http.server 8080 --bind 127.0.0.1 --directory <carpeta> &
# túnel público HTTPS
ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=15 -o ServerAliveCountMax=3 \
    -o ExitOnForwardFailure=yes -R 80:127.0.0.1:8080 serveo.net
```

La URL sale en la salida del ssh (`https://<hash>-<ip>.serveousercontent.com/`). **Verifica antes de
 dársela al usuario**: HTTP 200, `content-type: application/pdf` y sha256 igual al fichero local.
Sirve los originales y los `-movil` a la vez.

## Trampas

- **`doc.update_stream()` no actualiza los objetos de imagen correctamente**: el PDF se guarda pero
  las figuras se renderizan como cajas negras. Usar siempre `page.replace_image(xref, stream=...)`.

- **No rasterizar páginas enteras**: el texto debe seguir siendo vectorial. Solo comprimir las
  imágenes embebidas, no el contenido completo.

- **Verificar que las imágenes existen antes de comprimir**: algunas páginas pueden no tener imágenes
  (solo texto). Comprobar con `page.get_images(full=True)` antes de procesar.

- **El túnel de serveo expira en ~20 minutos** y cambia de URL al reposicionarlo: si se usa para
  entrega temporal, hay que avisar de que los enlaces anteriores caducan y dar los nuevos. Para una
  vía estable hace falta publicar (repo, GitHub Pages), y eso requiere OK del usuario.

- **No se borra un artefacto ya entregado al usuario**, aunque se consolide en otro documento: el
  enlace que ya tiene en su chat debe seguir resolviendo. Si se elimina, se regenera o se avisa.

## Entrega

- Nombrar con sufijo `-movil.pdf` o `-ligero.pdf` para distinguir del original
- **No sobrescribir ni borrar el original** — el usuario puede necesitar la versión completa
- Reportar: tamaño final, páginas, figuras, y resultado de verificación de legibilidad
- Si se usa túnel temporal, indicar que expira y ofrecer vía permanente
