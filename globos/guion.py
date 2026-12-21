# Guion de "La casa que voló con globos" (experimento real, 2011). Estilo del video de referencia 1:
# acción absurda en "tú" desde el segundo 0, humor, paso a paso con el concepto real, final en bucle y llamado a enviar.
FRASES = [
    'Agarras trescientos globos gigantes, los amarras a tu casa... y la levantas del suelo.',
    'Y no es broma: alguien lo hizo de verdad.',
    'Pero empecemos por lo fácil: un globo de fiesta.',
    'Lo llenas de helio y sube. ¿Por qué? Porque el helio pesa casi siete veces menos que el aire.',
    'Entonces el aire lo empuja hacia arriba, como una pelota que sueltas debajo del agua. Eso se llama flotabilidad.',
    'Ahora, el problema: un globo de fiesta levanta unos doce gramos. O sea... una galleta.',
    'Para levantarte a ti, de setenta kilos, necesitas casi seis mil globos.',
    'Y tu casa pesa muchísimo más que tú... y que tu tío después de la cena de Navidad.',
    'Así que necesitas globos más grandes. Mucho más grandes.',
    'Usas globos meteorológicos: cada uno mide dos metros y medio, más alto que tu puerta.',
    'Pero aunque le pongas cientos, una casa normal no sube. Es demasiado pesada.',
    'Entonces haces trampa: construyes una casita súper ligera, de casi cinco metros por lado.',
    'Le amarras trescientos globos, y el racimo queda alto como un edificio de diez pisos.',
    'Sueltas las cuerdas...',
    'y tu casa despega.',
    'Sube a tres mil metros, con dos personas adentro.',
    'Y flota casi una hora sobre el desierto de California.',
    'Pero ojo: allá arriba el aire es más delgado, y los globos se inflan más, y más... hasta que pueden reventar.',
    'Lo hizo National Geographic en dos mil once, y es el récord Guinness del objeto más grande levantado con globos de helio.',
    'Envíaselo a ese amigo que siempre dice que se quiere ir lejos de todo.',
    'Fácil:',
]
ANCHORS = [('G0', ''), ('G1', 'y no es'), ('G2', 'pero empecemos'), ('G3', 'lo llenas de'), ('G4', 'entonces el aire'),
           ('G5', 'ahora el problema'), ('G6', 'para levantarte'), ('G7', 'y tu casa pesa'), ('G8', 'asi que necesitas'),
           ('G9', 'usas globos'), ('G10', 'pero aunque'), ('G11', 'entonces haces'), ('G12', 'le amarras'),
           ('G13', 'sueltas las'), ('G14', 'y tu casa despega'), ('G15', 'sube a tres'), ('G16', 'y flota casi'),
           ('G17', 'pero ojo'), ('G18', 'lo hizo national'), ('G19', 'enviaselo a ese'), ('G20', 'facil')]
PROMPT = 'globos de helio, flotabilidad, globos meteorológicos, National Geographic, récord Guinness'
