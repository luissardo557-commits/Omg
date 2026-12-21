# Guion de "Cómo funciona un panel solar": versión propia del video de referencia del usuario (dic. 2026), con la
# técnica problema → solución: cada solución agrega una pieza y el sistema solar se va armando en pantalla.
FRASES = [
    'Un rayo de sol cae en tu techo... y un segundo después, enciende tu tele.',
    'Y ojo: en hora y media, el sol manda a la Tierra más energía de la que el mundo entero gasta en un año.',
    'Vamos a armarlo pieza por pieza. Primer problema: la luz no es electricidad.',
    'Solución: una celda de silicio, un material que reacciona con la luz.',
    'La luz choca con el silicio y empuja electrones. Y electrones en movimiento... son electricidad.',
    'Pero una celda sola da medio voltio. Ni para cargar tu celular.',
    'Entonces juntas unas sesenta celdas... y eso ya es un panel solar.',
    'Y llenas el techo de paneles, mirando al sol.',
    'Nuevo problema: los paneles dan corriente continua, y tu casa usa corriente alterna.',
    'Solución: un inversor, que la convierte en electricidad lista para tu casa.',
    'De ahí pasa al tablero, y se reparte: luces, refri, tele, aire acondicionado.',
    'Otro problema: al mediodía produces más de lo que gastas.',
    'En muchos lugares, el sobrante se va a la red, un medidor lo cuenta... y tu factura baja.',
    'Último problema: de noche no hay sol.',
    'Solución: una batería que guardó energía en el día. Y si no tienes, usas la red como cualquier casa.',
    'Sin ruido, sin piezas que se muevan... y dura unos veinticinco años.',
    'Envíaselo a ese amigo que deja todas las luces prendidas.',
    'Porque todo empieza así:',
]
ANCHORS = [('P0', ''), ('P1', 'y ojo en'), ('P2', 'vamos a armarlo'), ('P3', 'solucion una celda'), ('P4', 'la luz choca'),
           ('P5', 'pero una celda'), ('P6', 'entonces juntas unas'), ('P7', 'y llenas el'), ('P8', 'nuevo problema los'),
           ('P9', 'solucion un inversor'), ('P10', 'de ahi pasa'), ('P11', 'otro problema al'), ('P12', 'en muchos lugares'),
           ('P13', 'ultimo problema de'), ('P14', 'solucion una bateria'), ('P15', 'sin ruido sin'), ('P16', 'enviaselo a ese'),
           ('P17', 'porque todo empieza')]
PROMPT = 'panel solar, silicio, electrones, voltio, inversor, corriente continua, corriente alterna, refri'
