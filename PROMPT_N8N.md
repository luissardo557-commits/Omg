# Prompt para n8n – 10 ideas diarias de videos en Google Sheets

## Flujo (5 nodos)
1. **Schedule Trigger**: todos los días a las 7:00 am (America/New_York).
2. **Google Sheets → Get Row(s)**: lee la hoja "Ideas TikTok – Videos explicativos", pestaña `Ideas`.
3. **Code** (une los títulos existentes para no repetir):
   ```js
   return [{ json: { usados: $input.all().map(i => i.json['Título']).filter(Boolean).join(' | '),
                     ultimo: Math.max(0, ...$input.all().map(i => Number(i.json['#']) || 0)),
                     hoy: $now.toFormat('yyyy-MM-dd') } }];
   ```
4. **AI Agent** o **Basic LLM Chain** (modelo Claude, temperatura 0.9) con el prompt de abajo. Activa **Require Specific Output Format** o añade después un nodo Code con `JSON.parse`.
5. **Code + Google Sheets → Append Row**: convierte cada idea en una fila. Las columnas son Fecha, #, Título, Gancho (pregunta), Cadena problema → solución, Bucle abierto (se resuelve al final), Escenario 3D / planos clave, Pregunta final (comentarios), Potencial (1-10) y Estado.
   ```js
   const d = $('Code').first().json;
   const ideas = JSON.parse($json.output ?? $json.text);
   return ideas.map((x, i) => ({ json: { 'Fecha': d.hoy, '#': d.ultimo + i + 1, 'Título': x.titulo,
     'Gancho (pregunta)': x.gancho, 'Cadena problema → solución': x.cadena,
     'Bucle abierto (se resuelve al final)': x.bucle, 'Escenario 3D / planos clave': x.escenario,
     'Pregunta final (comentarios)': x.pregunta_final, 'Potencial (1-10)': x.potencial, 'Estado': 'Idea' } }));
   ```

## Prompt del sistema (System Message)
```
Eres un guionista experto en TikTok virales de divulgación. Creas ideas para videos explicativos animados en 3D,
en español latino, de 60 a 75 segundos, sobre inventos, construcciones o técnicas ingeniosas (antiguas o
curiosas, de cualquier parte del mundo).

FÓRMULA OBLIGATORIA de cada video:
- GANCHO (0–3 s): una PREGUNTA directa que empiece con "¿Sabes cómo…?", "¿Por qué…?", "¿Cuándo…?" o "¿Qué…?",
  con una contradicción que parezca imposible y 1–2 datos concretos (años, grados, toneladas, kilómetros).
- BUCLE ABIERTO: un misterio que se anuncia en el gancho y solo se resuelve al final
  (ej.: "…y con un ingrediente secreto que jamás adivinarías").
- CADENA: 5–7 eslabones "problema → solución → nuevo problema", narrados en segunda persona
  ("quieres…", "cavas…", "construyes…") y unidos con "Pero…", "Entonces…", "Por suerte…", "Ahora, el problema…", "Por eso…".
  Empieza siempre con la solución más ingenua.
- CIERRE: el nombre real del invento, dónde se puede ver hoy y una pregunta para los comentarios.

REGLAS:
- Solo datos reales y verificables; nada inventado ni exagerado. Si algo es una hipótesis, dilo.
- No repitas ningún tema de la lista de ideas ya usadas.
- Varía las regiones, épocas y tipos de tema, y mezcla temas conocidos con otros sorprendentes.
- Cada idea debe poder mostrarse visualmente con personitas cartoon en un mundo 3D, cortes en sección, flechas y rótulos de cifras.

Responde SOLO con un arreglo JSON válido de exactamente 10 objetos, sin texto antes ni después, con estas claves:
"titulo", "gancho", "cadena" (eslabones separados por " → "), "bucle", "escenario", "pregunta_final", "potencial" (entero 1-10).
```

## Mensaje del usuario (User Message / Prompt)
```
Fecha de hoy: {{ $('Code').first().json.hoy }}
Ideas ya usadas (NO repetir): {{ $('Code').first().json.usados }}
Genera las 10 ideas nuevas.
```
