# Guion de "El lago que mató un pueblo" (Lago Nyos, Camerún, 21-ago-1986). Reglas de retención de CLAUDE.md §0.
FRASES = [
    'Un lago mató a mil setecientas personas en una sola noche... y nadie se ahogó.',
    '¿Cómo? Te vas a dormir en tu pueblo, en Camerún. Todo tranquilo.',
    'Pero el lago de al lado esconde algo en el fondo: toneladas de gas.',
    'Es dióxido de carbono. El mismo gas de los refrescos.',
    'O sea, el lago es una lata de refresco gigante... y esa noche, algo la agitó.',
    'El veintiuno de agosto de mil novecientos ochenta y seis, el lago explota.',
    'Sale una nube a casi cien kilómetros por hora.',
    'Y como pesa más que el aire, no sube: baja por el valle... directo a los pueblos.',
    'No la ves venir. Te quita el aire mientras duermes.',
    'Mueren mil setecientas cuarenta y seis personas y tres mil quinientos animales.',
    'Y en la mañana, el lago azul amanece rojo.',
    '¿Qué la agitó? Hasta hoy nadie lo sabe con certeza.',
    'Por eso le metieron tubos que sacan el gas poco a poco, como cuando abres un refresco despacito.',
    'Pero hay otro lago con el mismo gas, el Kivu, muchísimo más grande... y con unos dos millones de personas alrededor.',
    'Envíaselo a ese amigo que agita los refrescos antes de abrirlos.',
    'Porque una noche...',
]
ANCHORS = [('L0', ''), ('L1', 'como te vas'), ('L2', 'pero el lago'), ('L3', 'es dioxido'), ('L4', 'o sea el'),
           ('L5', 'el veintiuno de'), ('L6', 'sale una nube'), ('L7', 'y como pesa'), ('L8', 'no la ves'),
           ('L9', 'mueren mil'), ('L10', 'y en la'), ('L11', 'que la agito'), ('L12', 'por eso le'),
           ('L13', 'pero hay otro'), ('L14', 'enviaselo a ese'), ('L15', 'porque una noche')]
PROMPT = 'Lago Nyos, Camerún, dióxido de carbono, lago Kivu'
