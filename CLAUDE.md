# Fábrica de videos explicativos para TikTok

Claude: este repositorio produce videos animados verticales para TikTok en español. Cuando el usuario diga algo como
**"Hazme un video sobre [TEMA]"**, haz todo el proceso de principio a fin sin pedir más datos: guion, escenas 3D, voz,
música, efectos, subtítulos, MP4 final y descripción para TikTok. Habla siempre en español con el usuario.

Solo para dos cosas tienes que preguntar antes:
1. **Antes de generar voz con ElevenLabs**, porque gasta créditos del usuario. Muestra el guion y el costo estimado
   (~15 créditos por segundo de voz por toma, 2 tomas por defecto; usa `estimate_only` si hace falta) y espera el "sí".
2. Si el tema no está claro, propone 3 ideas con su gancho y deja que elija.

---

## 1. Entregable
- MP4 1080x1920, 24 fps, H.264 + AAC, volumen -14 LUFS, duración **45–60 s** (ver sección 0).
- Se envía con `SendUserFile` (display `render`) y se guarda en el scratchpad.
- Debajo del video: resumen corto en español de lo que se hizo y la **descripción para TikTok**:
  gancho en pregunta + 1–2 frases + pregunta para comentarios + 8–10 hashtags (#historia #curiosidades #sabiasque #fyp…).
- El código se guarda en una carpeta nueva del repo (`<tema>/`), con commit y push a la rama de trabajo. Nunca abras un PR sin que lo pida.

## 0. Reglas de retención (MANDAN sobre todo lo demás; sacadas del video de referencia del usuario, dic. 2026)
Lo que dice el video: compites contra un pulgar (menos de 2 s por video); el algoritmo se lo enseña a pocos y, si se quedan,
a miles; lo que más alcance da es que alguien **lo envíe**, y la gente envía lo que **asombra, indigna o asusta**.

**Guion**
- **Segundo 1 = gancho**: di de qué va y enseña **lo más bestia** (el momento más loco del video, no el contexto).
  Mejor si toca al espectador: contraste con algo suyo, número concreto, pregunta ("¿Por qué unos shorts llegan a millones… y el tuyo se queda en 200?").
- **Cada frase responde una pregunta y abre otra.** Nada de contexto o historia de fondo sin una pregunta pendiente.
  Es "la canción que se corta antes del estribillo": siempre hay algo sin resolver.
- Usa reencuadres sorprendentes ("no compites contra otros videos, compites contra un pulgar").
- Mete al menos un momento que **asombre**, uno que **indigne** y uno que **asuste** (son los que se comparten).
- **Final que enlaza con el principio**: la última frase o imagen empalma con la primera para que el video vuelva a empezar sin notarse.
- Llamado a **enviar**, no solo a comentar, dirigido a una persona concreta: "Envíaselo a ese amigo que…".
- Duración **45–60 s** (la referencia dura 48 s). Unas 130–160 palabras, voz rápida y continua, sin pausas.

**Edición**
- Algo cambia en pantalla **cada 0,5–1 s** (contador que sube, corazones, dedo que desliza, cuenta atrás 1,5→0,1 s…);
  corte duro de fondo cada 2–4 s.
- **La imagen ilustra literalmente la palabra que se dice** en ese instante ("pulgar" → sale un dedo; "dos segundos" → cronómetro).
- Números animados: contadores que suben o bajan en pantalla en vez de rótulos fijos.
- Subtítulos de 1–3 palabras arriba, con la palabra clave en un recuadro/color.

## 0b. La pregunta abierta (segundo video de referencia: análisis de 750 shorts de 22 canales, dic. 2026; MANDA igual que el 0)
Idea central: dos shorts del mismo canal, misma animación, mismo tipo de historia: uno 50.000 visitas y otro 1.200.000.
**La diferencia no es la animación: es cuándo se responde la pregunta que se abre en el primer segundo.**
En los fracasos la respuesta llega al 4, 6 o 60 % del video; en los virales, en el **último tramo** (el de 85 s la suelta en el segundo 82).

1. **Abre con una acción rara, no con un dato.** Un dato suena a Wikipedia: se entiende y se desliza. Una acción que no se entiende
   ("un hombre camina hacia alguien armado mientras todos corren al revés"; "alguien ata leña a los cuernos de 2.000 vacas") deja
   "¿quién es? ¿para qué?". Nada de "hola", "sabías que…" ni contexto: el contexto llega cuando ya lo tienes atrapado.
   (Esto corrige la sección 2: el gancho ya no empieza con una pregunta-dato tipo "¿Sabes cómo…?", sino con el momento más raro.)
2. **Pregunta madre abierta hasta el final.** Define UNA pregunta que se responde en el último 10-20 %. Si tienes que responder algo antes,
   que ya haya otra pregunta abierta y más gorda. En videos explicativos (problema → solución) cada paso responde una pregunta chica,
   pero la pregunta madre ("¿cómo un rayo de sol enciende mi tele?") solo se cierra en la pieza final.
3. **Escribe el guion al revés:** primero la última frase (la respuesta que deja con la boca abierta), luego la primera (lo más raro),
   y lo demás en medio sin destripar el final.
4. **Pon en juego algo grande hacia el segundo 8** ("si el corte no sana en 10 días, mueren millones"): ya no solo quiere saber qué pasó, hay algo en peligro.
5. **Un giro cada 10-15 s** que complique las cosas o cambie de golpe, y **nunca un tramo de más de 20 s sin nada nuevo**.
   Cuando parezca que ya acabó, una última puerta que lleve a la respuesta.
6. **Antes de escribir, apunta 3 o 4 giros** (momentos en que todo empeora o cambia). Si no los encuentras, esa historia no da para un minuto: busca otra.
7. **Cronómetro antes de entregar** (se agrega al control de calidad): saca de `_cuts.json` el segundo en que se contesta la pregunta madre
   y repórtalo como % de la duración. Debe caer en el último 10-20 %. También lista los tramos de más de 20 s sin giro.
8. Honestidad: no es fórmula mágica (un short con arranque en plena acción y desenlace al final se quedó en 62.000). Es dejar de darle motivos para irse.
9. El competidor no es solo el canal en español: hay shorts doblados a 20 idiomas. La ventaja es **contar mejor la historia**, no el idioma ni la animación.
10. Si cabe, el video puede durar hasta ~85 s cuando hay giros suficientes (el viral de referencia dura 85 s); lo normal sigue siendo 45-65 s.

## 2. Fórmula del guion (la "fórmula del gnomo")
Escribe en segunda persona ("tú"), frases cortas, una idea por frase. Unas 170–190 palabras para ~70 s.

1. **Gancho en pregunta (0–10 s)**: empieza con ¿Sabes cómo / por qué / qué / cuándo…? y junta
   - una **contradicción** que parezca imposible (hielo + desierto + 45 °C + sin electricidad),
   - un **número concreto** (2.000 años, 45 grados),
   - un **bucle abierto** que se resuelve casi al final ("…y con un ingrediente secreto que jamás adivinarías").
   Ejemplo real: *"¿Sabes cómo tenían hielo en pleno desierto... hace más de dos mil años? Sin electricidad, a cuarenta y
   cinco grados... y con un ingrediente secreto que jamás adivinarías."*
2. **Cuerpo en cadena problema → solución → nuevo problema**, cada 4–6 s:
   - Empieza por la solución ingenua ("Fácil: dejas agua afuera…").
   - Une con palabras puente: **Pero / Entonces / Por eso / Por suerte / Ahora, el problema: / Así**.
   - Cada solución trae un problema nuevo (micro-gancho), con números concretos.
3. **Pago del bucle abierto** con un rótulo visible ("EL SECRETO:").
4. **Revelación del nombre real y el lugar** ("Se llaman yakhchales, y todavía puedes visitarlos en Irán").
5. **Cierre con pregunta para comentarios** ("¿Qué invento antiguo crees que le gana a la tecnología de hoy? Te leo en los comentarios").

Reglas: datos verdaderos (nada inventado ni exagerado). Cada historia es independiente, sin "Parte 2" ni referencias a videos anteriores, salvo que el usuario lo pida.

## 3. Estilo visual
- Mundo 3D detallado en Blender (arena con ondas, rocas, palmeras, montañas, pueblos al fondo, cielo en degradado,
  estrellas de noche) con **personitas 2D tipo POV**: cabeza blanca, ojos grandes, cejas, gorro según la época (`people.py`).
- Las imágenes siguen a la narración palabra por palabra: si dice "muro gigante", el muro sale de la arena en ese momento.
- Explicaciones con **cortes 3D** (cutaways), flechas rojas (calor) y azules (frío), flechas de medida y termómetros.
- Rótulos grandes en momentos clave: números (+2.000 AÑOS, +45°C, ≈ 2 M), nombre y país al final.

## 4. Ritmo y edición (obligatorio)
- **Cambio de plano cada ~1.9 s**: parte cada escena en trozos que empiezan en una palabra y alterna encuadres
  (normal, acercamiento 1.3x, 1.14x descentrado…) con golpe de zoom al entrar y una deriva lenta.
- El gancho es un **montaje de avances** de lo que viene (un plano por frase, 5–6 planos en 10 s). En la parte del
  bucle abierto, la imagen se oscurece y aparece un **?** amarillo que late.
- "Whoosh" en cada corte y destello blanco corto en cada cambio de escena.
- Voz al **1.1x**, con pausas largas recortadas a 0.2 s. Ninguna parte pasa más de 1.5 s sin voz.
- Subtítulo de **una palabra** grande y centrada (Montserrat Black, borde negro, palabras clave en amarillo, efecto pop).
- Música sintetizada (marimba con bajo y hi-hat a ~122 BPM, en la escala de la región) que baja bajo la voz (sidechain).
  Lleva efectos por escena: grillos de noche, calor, crujido de hielo, excavación, "pops"… y queda en silencio tenso justo antes de responder el gancho.

## 5. Herramientas y archivos para reutilizar
Copia la carpeta `hielo/` como plantilla (es la versión final y más pulida):

| Archivo | Para qué |
|---|---|
| `sahara/lib3d.py` | utilidades de Blender: materiales, cámara, cielo, contornos, serpiente, pájaros |
| `sahara/people.py` | clase `Person` (personitas 2D, poses, gorros) |
| `sahara/sahara.py` | desierto: dunas, palmeras, oasis, camellos, caravana, estrellas, pueblos |
| `hielo/hielo.py` | escenas del video; modelo de `CUTS` y planos por escena |
| `hielo/voz_v2.py` | une el gancho con la narración, recorta pausas, acelera 1.1x y saca tiempos de palabras y cortes |
| `hielo/compose_hielo_v2.py` | montaje final: cortes cada ~2 s, rótulos, subtítulos, música, efectos y mezcla |

Pasos:
1. **Guion** con la fórmula → mostrárselo al usuario junto con el costo de voz.
2. **Voz**: herramienta ElevenLabs `creative_generate_speech`, modelo `eleven_v4`, voz **"Mauricio Viral"**
   (`l5WfFft1ZRe04WTZhLIi`), tono `[intrigued]` en el gancho.
   - Espera con `creative_get_flow_run_status` y descarga el MP3 desde `elevenlabsusercontent.com`.
   - **Nunca repitas una generación para reintentar**: cada intento cobra.
   - Si el usuario no quiere gastar, usa Kokoro TTS (`em_alex`, es-419).
   - Nunca clones la voz de una persona real.
3. **Tiempos de palabras**: faster-whisper `small` con `HF_HUB_DISABLE_XET=1`, pasándole un arreglo numpy float32 a
   16 kHz (no la ruta del archivo) y `word_timestamps=True`.
4. **CUTS**: un plano 3D por frase o idea, con el inicio en la primera palabra de cada escena.
5. **Render**: `xvfb-run -a blender -b -P escenas.py -- <planos>` con Eevee a 540 px, 10 muestras y vista Standard,
   en 3 procesos en paralelo y en segundo plano (~70 min). Luego se escala a 1080x1920 en el montaje.
6. **Montaje**: con `compose_*_v2.py`.
7. **Control de calidad** antes de entregar:
   - Hoja de fotogramas cada ~4 s: sin artefactos negros, sin cielo dentro de cortes de tierra, personajes no tapados.
   - Duración correcta y sin silencios largos.
   - Cronómetro de la pregunta madre (sección 0b): % en que se responde y tramos de más de 20 s sin giro.

## 6. Lecciones aprendidas (no repetir errores)
- Los contornos (casco invertido) fallan en objetos escalados o con booleanos: no pongas contorno a muros, cúpulas
  cortadas ni bloques de hielo. Anima los muros por **posición**, no por escala.
- Llama a `caravan()` en cada plano que use `world()`, si no los camellos quedan en el origen tapando la cámara.
- Las losas de tierra para cortes deben ser profundas (centro y=4, profundidad 16), si no se ve el cielo.
- Rellena la voz con silencio hasta la duración total (`apad`); si no, `-shortest` corta el video.
- Los subtítulos corrigen palabras mal transcritas con un diccionario `FIX`.
- El usuario quiere: gancho fuerte con psicología, ritmo rápido, escenas que cambien todo el tiempo, voz en cada
  segundo (nunca tramos mudos) y mucho detalle en el escenario.

## 7. Seguridad
- No pidas al usuario pegar claves en el chat. El usuario rechazó guardar una credencial para `api.elevenlabs.io`;
  usa el conector de ElevenLabs y no vuelvas a pedir esa credencial.
- No recrees juegos, personajes ni marcas de terceros.
