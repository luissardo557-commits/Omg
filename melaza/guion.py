# Guion de "La ola de melaza de Boston" (15 de enero de 1919). Estilo del video de referencia 1: "tú", humor absurdo,
# cadena problema → solución → problema, momentos que asombran / indignan / asustan, final en bucle y llamado a enviar.
FRASES = [
    'Una ola de jarabe más alta que una casa... corre por tu calle a cincuenta kilómetros por hora.',
    'Y no es una película: pasó en Boston, en mil novecientos diecinueve.',
    'Junto al puerto había un tanque gigante, con ocho millones de litros de melaza.',
    'Pero el tanque goteaba. Por todos lados.',
    '¿Y qué hizo la empresa? ¿Arreglarlo? No. Lo pintó de café... para que no se notaran las fugas.',
    'Los vecinos hasta llenaban cubetas con la melaza que chorreaba, y se la llevaban a su casa.',
    'Entonces llega un día raro de enero: después de días de frío helado, de pronto hace calor.',
    'Y el tanque... revienta.',
    'Los remaches salen disparados como balas.',
    'Y la ola se lleva todo: carretas, casas, hasta los rieles del tren.',
    'Lo peor: la melaza es pegajosa. Si te atrapa, mientras más te mueves... más te hundes.',
    'Murieron veintiuna personas, y hubo ciento cincuenta heridos.',
    'Limpiar tomó semanas, y el agua del puerto quedó café por meses.',
    'Y dicen que en los días de calor, el barrio olió a dulce durante años.',
    'Envíaselo a ese amigo que le echa demasiado jarabe a los panqueques.',
    'Porque, imagina:',
]
ANCHORS = [('M0', ''), ('M1', 'y no es'), ('M2', 'junto al puerto'), ('M3', 'pero el tanque'), ('M4', 'y que hizo'),
           ('M5', 'los vecinos hasta'), ('M6', 'entonces llega un'), ('M7', 'y el tanque'), ('M8', 'los remaches salen'),
           ('M9', 'y la ola'), ('M10', 'lo peor la'), ('M11', 'murieron veintiuna personas'), ('M12', 'limpiar tomo semanas'),
           ('M13', 'y dicen que'), ('M14', 'enviaselo a ese'), ('M15', 'porque imagina')]
PROMPT = 'melaza, Boston, remaches, panqueques, jarabe'
