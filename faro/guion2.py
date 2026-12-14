# Guion v2 de "El faro sobre rieles" con las reglas de retención (CLAUDE.md §0):
# lo más bestia en el segundo 1, cada frase responde y abre una pregunta, asombra/indigna/asusta, envío y bucle.
FRASES = [
    'Movieron un faro de cuatro mil ochocientas toneladas... untándole jabón.',
    '¿Por qué? Porque el mar se lo estaba tragando.',
    'Y bajo esas olas hay cientos de barcos hundidos: el Cementerio del Atlántico.',
    'Sin el faro, ¿quién avisa a los barcos?',
    'Ya pasó una vez: en mil novecientos treinta y cinco el agua llegó tan cerca que lo apagaron y lo abandonaron.',
    'Volvió a brillar en mil novecientos cincuenta... pero el mar regresó.',
    '¿Y por qué no moverlo? Porque es de ladrillo. Lo empujas y se parte.',
    'Y unos vecinos hasta fueron a juicio para que no lo tocaran.',
    'Entonces, ¿cómo lo levantas sin romperlo?',
    'Lo cortas de su base, le metes vigas de acero,',
    'y cien gatos hidráulicos lo suben al mismo tiempo.',
    '¿Y cómo arrastras cuatro mil ochocientas toneladas?',
    'Con rieles... y jabón.',
    'Primer día: diez pies.',
    'Día veintitrés: casi un kilómetro. De pie.',
    'Es el faro de Cape Hatteras, el faro de ladrillo más alto de Estados Unidos.',
    'Envíaselo a ese amigo que dice que todo es imposible.',
    'Porque una vez...',
]
# escena -> primeras palabras normalizadas
ANCHORS = [('S0', ''), ('S1', 'por que porque'), ('S2', 'y bajo esas'), ('S3', 'sin el faro'), ('S4', 'ya paso una'),
           ('S5', 'volvio a brillar'), ('S6', 'y por que no'), ('S7', 'y unos vecinos'), ('S8', 'entonces como'),
           ('S9', 'lo cortas de'), ('S10', 'y cien gatos'), ('S11', 'y como arrastras'), ('S12', 'con rieles'),
           ('S13', 'primer dia'), ('S14', 'dia veintitres'), ('S15', 'es el faro'), ('S16', 'enviaselo a ese'), ('S17', 'porque una vez')]
PROMPT = 'faro de Cape Hatteras, Cementerio del Atlántico, gatos hidráulicos, jabón'
