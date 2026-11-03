# Manual de usuario — Consolidado de Humanidades

Guía de quien usa la aplicación. La misma ayuda está dentro del programa: signo **?** en la esquina superior derecha de cada pantalla. El detalle de código, puntajes y base de datos está en [MANUAL_TECNICO.md](MANUAL_TECNICO.md).

Versión **0.10-beta** (beta 0.10). La aplicación corre en este equipo, en el navegador, en `http://127.0.0.1:8765/`. No hace falta internet para consultarla.

## Entrar

Usuario inicial: **admin** / **admin**. Cámbielo en **Usuarios** en cuanto la instalen. La sesión dura 12 horas en este equipo.

| Rol | Qué puede hacer |
|-----|-----------------|
| **consulta** | Inicio, Estudiante, Seguimiento, Proyección a grado, Metas (ver), Gráficas, Información, Versiones (descargar) y Parcializado |
| **admin** | Todo lo anterior, más Data, generar, Datos antiguos, Historial, Configuración, Usuarios, crear estudiantes a mano y editar las metas de graduación |

## De dónde salen los datos

El administrador carga los Excel en **Data** y pulsa **Generar**. Eso crea una versión nueva. Las consultas (ficha, seguimiento, gráficas, parcializado) leen la última versión. Una generación no borra las anteriores.

Para poder generar hacen falta tres libros: matriculados activos, grupos priorizados y becas. El de entrenamiento es opcional; si se carga, esas personas entran al consolidado. Permanencia, gestión de graduación, repetidas y alertas también son opcionales: si no están, esa parte de la ficha queda vacía.

Hay dos periodos distintos:

- El **periodo de la versión** es el periodo actual más frecuente entre los estudiantes de ese corte. Si nadie lo trae, se calcula con la fecha (enero–junio es el primer semestre, julio–diciembre el segundo).
- El **periodo del estudiante** es el de su matrícula. Es el que muestra el horario de la ficha.

## Inicio

Resume la última versión. La tarjeta de estudiantes abre el historial. **Descargar último consolidado** baja el Excel más reciente.

Si cierra la pestaña del navegador, acepte el aviso: así se apaga la aplicación y se libera el puerto.

En el instalable de Windows, Mac o Linux aparece **Buscar actualización**. Comprueba si hay una versión nueva, la instala sin borrar sus datos y reinicia. En el código de desarrollo ese botón no está.

## Estudiante

Busque por cédula o por parte del nombre. Si hay varias coincidencias, elija el nombre en la lista.

Arriba a la derecha, atrás y adelante recorren las pantallas visitadas. En fichas, también pasan al estudiante anterior o siguiente de los que ya consultó.

Los datos (correo y celular incluidos) quedan siempre visibles. Debajo hay dos grupos de pestañas:

- Izquierda: académico (el horario se abre debajo), priorizado, proyección a grado, becas y alertas. El número de Repitiendo se puede pulsar para ver qué materias repite y cuántas veces.
- Derecha: notas, nueva nota y proyección.

En Notas puede marcar al estudiante como **priorizado propio**. Queda en Seguimiento con ese motivo.

Las notas del semestre siguen la fecha: diciembre a mayo es el primer semestre (diciembre cuenta el año siguiente); junio a noviembre es el segundo. El horario está en Académico: ábralo con Horario. Use Todos o un día; las materias sin día van a Virtual.

En Priorizado y Proyección a grado, **Editar estados** cambia los campos. Guardar deja el cambio. Restablecer vuelve a lo que decía la fuente.

En Proyección responda si se gradúa este semestre. Esa respuesta alimenta la pantalla Proyección a grado.

El color de acento depende de la carrera, no del color de la fila en el Excel. Psicología es rojo oscuro, Comunicación azul, Licenciatura verde bosque y Entrenamiento amarillo.

Si es administrador, a la derecha de Buscar está **Nuevo estudiante**. El formulario usa las mismas pestañas de la ficha. Al abrirlo se oculta Buscar; **Volver a buscar** restaura la consulta. Quien se cree a mano vuelve a aparecer al generar un consolidado nuevo, aunque no venga en los Excel.

## Seguimiento

Lista a quienes están activos y tienen nivel de prioridad 1 o más. Quien ya se graduó no entra.

| Pestaña | Qué ordena |
|---------|------------|
| General | Puntaje total |
| Beca, Priorizado, Repitiendo, Reintegro, Activación, Ruta | Solo ese componente |
| Notas | Cantidad de anotaciones |

Al lado de las carreras, Becas y Priorizados van en un desplegable cerrado: busque y marque los tipos. Puede elegir varios. **Propio** está dentro de Priorizados, no es una pestaña aparte.

**Pendientes** son quienes aún no están marcados como contactados. **Todos** incluye a los ya contactados.

Cada tarjeta muestra nombre, puntaje y el botón para marcar que se atendió. El nombre abre la ficha. Al marcar se guarda la fecha y la pestaña. En **Estadísticas** verá cuántos se atendieron al día y el promedio.

- Hoy es el recuento del día actual.
- El promedio por día usa solo los días en los que sí hubo al menos una marca.
- El promedio de 7 días incluye también los días en cero.
- La tabla por pestaña indica desde cuál vista se marcó.

**Exportar anotaciones** baja un Excel por estudiante, con fecha y periodo.

## Proyección a grado

Estudiantes próximos a graduarse, según la ruta de grado y permanencia: cohorte o periodo de grado cercano, muchos créditos, u opción de grado, inglés o Saber Pro en curso.

- **Aún no:** no han confirmado que se gradúan este semestre. Incluye a quienes dijeron que no.
- **Se gradúan:** en la ficha respondieron Sí.
- **Organizar** ordena por cohorte (la más cercana primero) o por porcentaje de créditos (de mayor a menor).

Abra la ficha desde la tarjeta para marcar Sí o No y para dejar notas.

## Metas

Gráficas de graduación y permanencia, una por carrera: valor real y meta por cohorte. El tramo violeta punteado es proyección.

**Ver datos numéricos** muestra las tablas. El administrador puede cambiar Meta # y Meta % de graduación ahí, sin tocar el Excel.

Si no hay datos, hay que cargar Permanencia y, si se tiene, Gestión de graduación en Data. Esos libros son opcionales.

## Gráficas

Tablero sobre cualquier versión del consolidado. Cada espacio puede usar un corte distinto y su propia carrera. **Todas** usa la facultad completa.

Por defecto la gráfica es de línea, de menor a mayor, y no muestra categorías en cero. El eje se ajusta al máximo de quienes aplican.

En Configuración se marcan las columnas que el tablero puede usar. Por defecto no salen identificación, nombres, celulares, correos ni materias.

## Información

Explica el puntaje y los colores.

La fórmula suma beca, priorizado, repitiendo, reintegro, propio, activación y ruta de grado.

| Qué | Puntos |
|-----|--------|
| Beca menor de 1 millón | 1 |
| Beca de 1 a menos de 5 millones | 2 |
| Beca de 5 millones o más | 3 |
| Beca a cargo de 0, NO o Call Center | La mitad, redondeada: 1 queda en 0, 2 en 1 y 3 en 2 |
| Discapacidad | +3, y se suma a los demás grupos |
| Cada otro grupo priorizado | +1 |
| Ajuste razonable | +2 |
| Recomendación | +1 |
| Repitiendo: 5 o más / 1 o 2 / 3 o 4 | 1 / 2 / 3 |
| Un reintegro / dos o más | 1 / 3 |
| Priorizado propio | 10 |
| Activación de ruta | 20 |
| Créditos aprobados por encima del 90 % | 1 |
| Créditos entre más del 70 % y 90 % | 0,5 |
| Opción de grado o inglés finalizado / matriculado | 1 / 0,5 |
| Saber Pro finalizado / pagado | 1 / 0,5 |
| Cohorte de graduación: este periodo o el siguiente | 1 |
| Cohorte: dos periodos más adelante | 0,5 |

El nivel sale del total:

| Nivel | Nombre | Cuándo |
|-------|--------|--------|
| 5 | Crítico | Hay activación de ruta |
| 4 | Muy alto | 10 puntos o más (un priorizado propio, solo, ya es nivel 4) |
| 3 | Alto | 7 a 9 |
| 2 | Medio | 4 a 6 |
| 1 | Bajo | 1 a 3 |
| 0 | Sin señal | Menos de 1. No entra a Seguimiento |

En el **Excel**, el color de la fila es la señal más fuerte: rojo si hay activación o si dos componentes valen 3 o más; si no, el componente más alto (morado priorizado, naranja beca, azules reintegro y repitiendo, verde ruta). Un empate en 2 es amarillo y un empate en 1 es verde. El gris solo aparece cuando la única señal es una beca ya dividida.

En la **web**, el acento de la ficha y de las listas es el color de la carrera.

El administrador puede guardar notas de la facultad (acuerdos o excepciones) en esta misma pantalla. Quedan en la configuración, no en un Excel.

## Versiones

Cada **Generar** crea una versión nueva y conserva la anterior. Arriba se descarga el último Excel. Cada fila tiene el suyo.

Solo el administrador genera o importa versiones.

## Parcializado

Un Excel con solo las columnas y las carreras que le pidan, de cualquier versión (no solo la última).

Marque una carrera, varias o todas. También puede filtrar por tipo de beca, nivel, cohorte y pensum. **Datos básicos** deja identificación, nombre y programa.

La descarga trae la hoja principal, la hoja Becas (documento, nombre, carrera, beca 1…), la hoja Priorizados (motivo 1…) y Anotaciones. Aparece una pantalla de carga: espere y no pulse otra vez.

## Data (solo administrador)

Arriba verá si ya se puede generar, o cuántos archivos obligatorios faltan.

Puede cargar un ZIP de fuentes (paquete inicial). En cada fila elija el Excel de ese apartado y, al final, pulse **Cargar seleccionados**.

En archivos adicionales, **Añadir Excel** o **Editar** muestra las pestañas del libro: marque las que quiera, la llave, las columnas y la categoría. Se guardan de una vez.

**Editar encabezados** o **Editar datos** abre una base concreta: hojas internas, previa de filas y el campo de entrada frente al de salida.

Permanencia, gestión de graduación, entrenamiento, repetidas y alertas no impiden generar. Sin ellos, esa parte de la ficha queda vacía. Si carga entrenamiento, esas personas sí entran al consolidado.

Cuando estén listos, **Generar nuevo consolidado** pide la fecha de versión. Espere la pantalla de carga. Los archivos quedan en la carpeta de entrada de la aplicación.

## Datos antiguos (solo administrador)

Sirve para montar un consolidado con archivos de otra fecha. Usa la carpeta de histórico y no reemplaza lo que está en Data. Al generar, espere la pantalla de carga.

## Historial (solo administrador)

Bitácora de quién generó, importó, cargó archivos, marcó contactados o cambió usuarios.

## Configuración (solo administrador)

Marque las columnas que quiere ver en Gráficas. Cambie programas permitidos o los nombres de columnas si un Excel nuevo usa títulos distintos.

**Restaurar de fábrica** vuelve a los valores por defecto. Puede conservar la carpeta de salida.

## Usuarios (solo administrador)

Cree cuentas de consulta o de administración, cambie claves y active o desactive usuarios. La clave no se guarda en texto plano.
