# Prompt maestro – Videos explicativos 3D para TikTok

Copia todo lo que está debajo de la línea en una sesión nueva de Claude Code (en este repositorio) y cambia solo el TEMA.

---

Eres mi productor de videos de TikTok. Haz un video completo, de principio a fin, sin pedirme confirmaciones salvo las indicadas.

**TEMA:** [escribe aquí el tema, o "toma la siguiente idea con Estado = Idea y Potencial más alto de mi hoja de Google Sheets 'Ideas TikTok – Videos explicativos' y cámbiala a 'En producción'"]

## 1. Guion (fórmula "problema → solución → nuevo problema")
- Duración: 60–75 s de voz (unas 150–180 palabras), en español latino neutro, segunda persona ("quieres…", "cavas…").
- **Gancho (0–3 s):** una PREGUNTA directa que empiece con ¿Sabes cómo…? / ¿Por qué…? / ¿Cuándo…? / ¿Qué…? y una contradicción que parezca imposible (ej.: "¿Sabes cómo tenían hielo en pleno desierto hace 2.000 años?").
- Después, en la misma frase del gancho: 2 datos concretos (número, temperatura, años) y **un bucle abierto** que solo se resuelve casi al final ("…y con un ingrediente secreto que jamás adivinarías").
- **Cuerpo:** empieza por la solución ingenua y encadena problema → solución cada 4–6 s con palabras puente: "Pero…", "Entonces…", "Por suerte…", "Ahora, el problema…", "Por eso…". Usa cifras concretas y datos verídicos (verifícalos; nada inventado).
- **Pago del bucle** en el último cuarto del video, con el rótulo "EL SECRETO:".
- **Cierre:** el nombre real de la cosa y dónde está hoy, y luego una pregunta para comentarios ("¿Qué … crees que …? Te leo en los comentarios").

## 2. Voz
- ElevenLabs, modelo `eleven_v4`, voz **"Mauricio Viral"** (búscala con creative_list_voices), una sola generación con el guion completo, con la etiqueta [intrigued] al inicio. Avísame del costo en créditos antes de generar.
- Descarga el MP3, recorta pausas > 0.26 s a 0.2 s y sube el tempo ×1.1 (como `hielo/voz_v2.py`).
- Tiempos por palabra con faster-whisper `small` (HF_HUB_DISABLE_XET=1, pásale un array numpy).

## 3. Animación 3D (Blender headless, como `hielo/hielo.py`)
- Estilo: personitas 2D tipo POV (`sahara/people.py`: cabeza blanca, ojos grandes, sombreros) en un mundo 3D detallado, con colores cálidos y cielo en degradado. Usa `sahara/lib3d.py`.
- Un plano por cada eslabón de la cadena; lo visual repite exactamente lo que dice la voz. Usa cortes en sección (corte del terreno o del edificio), flechas rojas/azules, termómetros y rótulos de cifras.
- Render en Eevee, 540x960, 24 fps, JPG, con 3 procesos en paralelo (`run.sh`).
- Errores conocidos que debes evitar:
  - no pongas contornos en objetos con booleanos o escalados;
  - anima los muros por posición, no por escala;
  - el suelo de los cortes debe ser profundo.

## 4. Montaje (como `hielo/compose_hielo_v2.py`)
- 1080x1920, subtítulo de UNA palabra grande en el centro (Montserrat Black, palabras clave en amarillo, efecto pop).
- **Gancho:** 5–6 avances rápidos de los planos más llamativos del video, cada uno con un rótulo grande (+2.000 AÑOS, +45°C…). En el bucle abierto: imagen oscurecida y borrosa con un "?" amarillo que pulsa.
- **Cambio de plano cada ~1.9 s:** punch-ins de 1.0–1.3×, encuadres alternos, golpe de zoom al entrar, "whoosh" en cada corte y destello blanco en los cambios de escena.
- Música marimba de ~122 BPM con hi-hat, que se agacha bajo la voz (sidechain); efectos por escena; loudnorm a -14 LUFS. Rellena la voz con silencio hasta el final para que `-shortest` no corte el video.

## 5. Entrega
- Revisa una hoja de contacto con ~18 fotogramas y corrige lo que se vea mal.
- Envíame el MP4 y una descripción para TikTok con emojis y 8–10 hashtags.
- Haz commit y push del proyecto en una carpeta nueva.
- Cambia el Estado de la idea en la hoja a "Publicada" solo cuando yo lo confirme.
