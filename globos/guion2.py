# Guion v2 de "La casa que voló con globos": nada de documental. Historia de humor en "tú", intentos absurdos que
# fallan y escalan (estilo video de referencia 1), un susto, la revelación de que es real y final en bucle.
FRASES = [
    'Imagina: tu vecino amarra trescientos globos a su casa... y se va volando.',
    'Tú dices: yo también. Y compras un globo de fiesta.',
    'Lo amarras a la casa. Esperas... Nada.',
    'Claro: ese globo levanta doce gramos. Una galleta.',
    'Para levantarte solo a ti, necesitas seis mil globos. Seis mil.',
    'Y tu casa pesa más que tú... y que tu tío después de la cena de Navidad.',
    'Así que compras globos gigantes, más altos que tu puerta.',
    'Le pones cientos... y la casa ni se mueve.',
    'Entonces haces trampa: te armas una casita súper ligera, casi de juguete.',
    'Le amarras trescientos globos: un racimo alto como un edificio de diez pisos.',
    'Cortas la cuerda...',
    '¡y despegas!',
    'Tres mil metros de altura, con tu amigo adentro gritando.',
    'Una hora flotando sobre el desierto. Abajo, todos con la boca abierta.',
    'Pero allá arriba los globos se inflan solos... más, y más... hasta que, ¡pum!',
    'Y no es cuento: National Geographic lo hizo en dos mil once. Récord Guinness.',
    'Envíaselo al amigo que siempre dice que se va lejos... y nunca se va.',
    'Porque, imagina:',
]
ANCHORS = [('G0', ''), ('G1', 'tu dices yo'), ('G2', 'lo amarras a'), ('G3', 'claro ese globo'), ('G4', 'para levantarte solo'),
           ('G5', 'y tu casa'), ('G6', 'asi que compras'), ('G7', 'le pones cientos'), ('G8', 'entonces haces trampa'),
           ('G9', 'le amarras trescientos'), ('G10', 'cortas la cuerda'), ('G11', 'y despegas'), ('G12', 'tres mil metros'),
           ('G13', 'una hora flotando'), ('G14', 'pero alla arriba'), ('G15', 'y no es'), ('G16', 'enviaselo al amigo'),
           ('G17', 'porque imagina')]
PROMPT = 'globos de helio, National Geographic, récord Guinness, despegas'
