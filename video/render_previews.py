"""
Renderiza stills de referencia (sin IA, 100% código) para aprobar el estilo
visual antes de animar el video completo.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from src import scenes, characters as ch

W, H = 1080, 1920
OUT = os.path.join(os.path.dirname(__file__), "previews")
os.makedirs(OUT, exist_ok=True)


def save(img, name):
    path = os.path.join(OUT, name)
    img.convert("RGB").save(path, quality=92)
    print("OK ->", path)


def render_scene_still(bg_func, bg_kwargs, char_func, char_kwargs, name, second_char=None, second_kwargs=None):
    bg = bg_func(W, H, **bg_kwargs)
    char_func(bg, **char_kwargs)
    if second_char:
        second_char(bg, **second_kwargs)
    save(bg, name)


if __name__ == "__main__":
    # 1) Marvin solo, nostálgico, mirando hacia la mesa (escena 2)
    render_scene_still(
        scenes.render_apartment_background, dict(warmth=0.0),
        ch.draw_marvin,
        dict(cx=int(W * 0.37), cy=int(H * 0.62), scale=int(H * 0.17),
             expression="neutral_nostalgic", pose="sentado"),
        "01_marvin_nostalgico_apartamento.jpg",
    )

    # 2) Primer plano: la mentira, sonrisa fingida con ojos llorosos (escena 7)
    render_scene_still(
        scenes.render_apartment_background, dict(warmth=0.0, window_glow=0.3),
        ch.draw_marvin,
        dict(cx=int(W * 0.5), cy=int(H * 0.48), scale=int(H * 0.30),
             expression="forced_smile", pose="telefono_oreja"),
        "02_marvin_sonrisa_fingida_closeup.jpg",
    )

    # 3) Marvin llorando en silencio tras colgar (escena 8)
    render_scene_still(
        scenes.render_apartment_background, dict(warmth=0.0, window_glow=0.2),
        ch.draw_marvin,
        dict(cx=int(W * 0.5), cy=int(H * 0.50), scale=int(H * 0.28),
             expression="crying_silent", pose="sentado", head_tilt=0.4),
        "03_marvin_llorando_silencio.jpg",
    )

    # 4) Mamá feliz en la cocina de Honduras, durante la videollamada (escena 6)
    render_scene_still(
        scenes.render_honduras_table_background, dict(),
        ch.draw_mama,
        dict(cx=int(W * 0.5), cy=int(H * 0.55), scale=int(H * 0.26),
             expression="happy_bright", pose="cocina"),
        "04_mama_feliz_cocina_honduras.jpg",
    )

    # 5) Mamá, consuelo final cálido (escena 11)
    render_scene_still(
        scenes.render_honduras_table_background, dict(),
        ch.draw_mama,
        dict(cx=int(W * 0.5), cy=int(H * 0.55), scale=int(H * 0.26),
             expression="firm_loving", pose="de_pie"),
        "05_mama_consuelo_final.jpg",
    )

    # 6) Cierre: Marvin con esperanza, mirando las luces (escena 12)
    render_scene_still(
        scenes.render_apartment_background, dict(warmth=0.55, window_glow=0.8),
        ch.draw_marvin,
        dict(cx=int(W * 0.60), cy=int(H * 0.58), scale=int(H * 0.19),
             expression="relieved_hope", pose="de_pie"),
        "06_marvin_cierre_esperanza.jpg",
    )

    print("\nTodas las referencias generadas en:", OUT)
