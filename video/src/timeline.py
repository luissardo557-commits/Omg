"""Guion de tiempos: qué escena y qué subtítulo corresponde a cada segundo."""
from . import scene_renders as sr

FPS = 20
TOTAL_DURATION = 120.0  # 2:00

# Cada escena se dimensiona para caber el audio de ElevenLabs (archivo en
# video/audio/sceneNN.mp3) más un pequeño margen de respiración. La escena 9
# (mensaje de texto) no tiene narración, solo lectura visual.
SCENES = [
    dict(id=1, t0=0.0, t1=15.0, fn=sr.scene_01,
         subs=["Esta Navidad, mientras su familia celebraba",
               "reunida en Honduras... él estaba completamente",
               "solo en Estados Unidos.",
               "Y cuando su mamá le preguntó si estaba acompañado...",
               "tuvo que mentirle para no romperle el corazón."],
         speaker="NARRADOR", audio="scene01_hook.mp3"),
    dict(id=2, t0=15.0, t1=25.5, fn=sr.scene_02,
         subs=["Se llama Marvin. Tiene 24 años.",
               "Dejó Honduras hace ocho meses",
               "buscando un futuro mejor para él…",
               "y para los que dejó atrás."],
         speaker="NARRADOR", audio="scene02.mp3"),
    dict(id=3, t0=25.5, t1=35.5, fn=sr.scene_03,
         subs=["Afuera, las calles brillan de colores.",
               "Familias completas caminan abrigadas, riendo.",
               "Adentro, solo el sonido del reloj."],
         speaker="NARRADOR", audio="scene03.mp3"),
    dict(id=4, t0=35.5, t1=41.0, fn=sr.scene_04,
         subs=["Y por un instante, cierra los ojos…",
               "y vuelve a estar ahí."],
         speaker="NARRADOR", audio="scene04.mp3"),
    dict(id=5, t0=41.0, t1=47.5, fn=sr.scene_05,
         subs=["Marvin abre los ojos. Toma el teléfono.",
               "Marca el número que más extraña."],
         speaker="NARRADOR", audio="scene05.mp3"),
    dict(id=6, t0=47.5, t1=63.0, fn=sr.scene_06,
         subs=["¡Hijo! ¡Feliz Navidad!",
               "Aquí estamos todos, preparando la cena…",
               "tus hermanos preguntan por vos.",
               "¿Y vos, mi amor, cómo vas a pasarla?",
               "¿Estás acompañado? ¿Vas a cenar con alguien?"],
         speaker="MAMÁ", audio="scene06.mp3"),
    dict(id=7, t0=63.0, t1=71.0, fn=sr.scene_07,
         subs=["Sí, mamá… aquí también estamos celebrando.",
               "Voy a cenar con unos amigos.",
               "No te preocupés por mí, estoy muy bien."],
         speaker="MARVIN", audio="scene07.mp3"),
    dict(id=8, t0=71.0, t1=75.5, fn=sr.scene_08,
         subs=["La llamada termina.", "Y con ella, la máscara."],
         speaker="NARRADOR", audio="scene08.mp3"),
    dict(id=9, t0=75.5, t1=82.5, fn=sr.scene_09,
         subs=["Hermano, te extrañamos mucho.",
               "Guardamos tu lugar. Te queremos."],
         speaker="MENSAJE", audio=None),
    dict(id=10, t0=82.5, t1=90.0, fn=sr.scene_10,
         subs=["Mamá… no estoy con amigos.",
               "Estoy solito.",
               "Hoy me hizo mucha falta estar allá con ustedes."],
         speaker="MARVIN", audio="scene10.mp3"),
    dict(id=11, t0=90.0, t1=99.0, fn=sr.scene_11,
         subs=["Hijo… aunque estés lejos,",
               "nunca olvidés que tenés una familia que te ama,",
               "y que siempre te está esperando."],
         speaker="MAMÁ", audio="scene11.mp3"),
    dict(id=12, t0=99.0, t1=120.0, fn=sr.scene_12,
         subs=["A todos los migrantes lejos de casa esta Navidad:",
               "detrás de cada sonrisa puede haber una lágrima.",
               "Detrás de cada sacrificio, existe un sueño.",
               "Y detrás de cada llamada, hay una familia que los espera.",
               "Feliz Navidad, migrante."],
         speaker="NARRADOR", audio="scene12.mp3"),
]

TITLE_TEXT = "La Navidad de muchos inmigrantes"
TITLE_END = 18.0


def scene_at(t):
    for s in SCENES:
        if s["t0"] <= t < s["t1"]:
            return s
    return SCENES[-1]


def current_sub(scene, t_norm):
    subs = scene.get("subs") or []
    if not subs:
        return None
    idx = min(len(subs) - 1, int(t_norm * len(subs)))
    return subs[idx]


def render_frame_at(t):
    s = scene_at(t)
    t_norm = (t - s["t0"]) / (s["t1"] - s["t0"])
    t_norm = max(0.0, min(1.0, t_norm))
    frame = s["fn"](t_norm, t)
    return frame, s, t_norm
