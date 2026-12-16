# Guion de "La guerra de los emús" (Australia, 1932). Reglas 0 y 0b de CLAUDE.md: acción rara en el segundo 1,
# lo que está en juego hacia el segundo 8, pregunta madre ("¿quién ganó?") abierta hasta el último tramo,
# un giro cada ~10 s, final que enlaza con el principio y llamado a enviar.
FRASES = [
    'Un ejército entero sale a pelear... contra unos pájaros. Y los lleva con ametralladoras.',
    'Australia, mil novecientos treinta y dos. Veinte mil emús, altos casi como una persona, se comen todo el trigo del pueblo.',
    'Los granjeros eran veteranos de guerra... y le piden ayuda al ejército.',
    'El plan: dos soldados, dos ametralladoras y diez mil balas. ¿Quién ganó esta guerra? Te lo digo al final.',
    'Primer día: los emús ven a los soldados... y se dividen en grupitos. Imposible apuntarle a todos.',
    'Segundo día: una ametralladora arriba de un camión. Pero el camión no los alcanza... y el camino lo sacude tanto que nadie atina.',
    'Y los emús aguantan balas como nada. Aun heridos, siguen corriendo.',
    'Hasta que las armas se atascan. Pasan los días... y los emús, ahí, comiéndose el trigo.',
    'Los periódicos se burlan. Y el mayor lo admite: una división con la resistencia de estos pájaros enfrentaría a cualquier ejército del mundo.',
    'El ejército se retira. El gobierno lo intenta otra vez... y otra vez falla.',
    'El mayor dijo que cayeron novecientos ochenta y seis emús. Otros cuentan trescientos. Casi diez balas por cada uno.',
    'Y los emús seguían ahí. Ganaron los pájaros.',
    'Los periódicos del mundo lo llamaron la Guerra de los Emús. Después, el gobierno prefirió pagar recompensas a cazadores... en vez de mandar soldados.',
    'Envíaselo a ese amigo que jura que él sí le ganaría a un pájaro.',
    'Porque, imagina:',
]
ANCHORS = [('E0', ''), ('E1', 'australia mil'), ('E2', 'los granjeros'), ('E3', 'el plan'), ('E4', 'primer dia'), ('E5', 'segundo dia'),
           ('E6', 'y los emus aguantan'), ('E7', 'hasta que'), ('E8', 'los periodicos se'), ('E9', 'el ejercito se'), ('E10', 'el mayor dijo'),
           ('E11', 'y los emus seguian'), ('E12', 'los periodicos del'), ('E13', 'enviaselo a'), ('E14', 'porque imagina')]
PROMPT = 'emús, Australia, ametralladoras, Guerra de los Emús, veteranos'
