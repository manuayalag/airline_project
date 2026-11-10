# Disrupción climática de Southwest en MCI: Informe de Investigación

*ID-701 Airline Project · preparado el 2026-10-19 · basado en: `AIRLINE PROJECT KEYNOTE(1).pdf`, `Southwest MCI Daily Operating Schedule.docx`, `Southwest_MCI_Disruption_Recovery_Dataset.xlsx`, `Soutwest flights - tiers.xlsx`, `Transportation hotels.xlsx`, más investigación externa (fuentes al final).*

*Nota: los términos técnicos aparecen en español con el término en inglés entre paréntesis la primera vez, porque en clase y en la presentación se usan en inglés. Al final hay un glosario.*

---

## 0. La tarea en un párrafo

Un sistema de tormentas severas va a golpear el Aeropuerto Internacional de Kansas City (MCI) el miércoles 7 de octubre de 2026. La confianza del pronóstico sube de 50% a 70% a 90%, mientras la ventana de impacto prevista se mantiene en 11:00–19:00. Luego el evento escala: Programa de Demora en Tierra (Ground Delay Program) a las 11:15, Parada en Tierra (Ground Stop) a las 12:20, y a las 18:00 una extensión "catastrófica" de 12–36 horas. El entregable final (keynote p.19) es **diseñar un Sistema de Operaciones con IA Agéntica (Agentic AI Operations System) que habría ayudado al COO y a los equipos operativos a manejar este evento**. Las primeras láminas del keynote describen el ciclo del agente de Claude Code (reunir contexto → llamar herramientas → verificar → repetir). Se espera que el diseño siga ese patrón: agentes que perciben, recomiendan y actúan continuamente, con humanos responsables donde importa.

> **La idea central del ejercicio:** *"Ya no tenemos un problema de clima. Tenemos un problema de sistema aéreo."* Cada acción (cancelar, retener, desviar, reposicionar) resuelve una restricción y crea otra en otra parte de la red. El tiempo es la variable más importante: **cada hora que esperas elimina opciones.**

---

## 1. Operaciones aeroportuarias y de aerolínea: lo que hay que entender

### 1.1 Cómo opera realmente una aerolínea durante un día
- **Rotaciones de aeronaves (aircraft rotations / "line of flying").** Un avión vuela 4–6 tramos al día. En los datos, A01 vuela MCI→MCO→BWI→DAL→HOU. **Cancelar un tramo deja varado toda la cadena posterior de ese avión**, a menos que canceles un *viaje redondo* o cubras el hueco con otro avión. Por eso el docx insiste en la columna "Aircraft's next destination" (próximo destino del avión).
- **Las tripulaciones se programan por separado del avión.** Una tripulación no se queda con el avión todo el día (el docx insinúa que es una variable que se "revela después"). Una tripulación puede estar legal mientras su avión está dañado, o al revés. La recuperación debe arreglar avión, tripulación y pasajeros **al mismo tiempo**. Este triple acoplamiento fue lo que hizo tan grave el colapso de Southwest en diciembre de 2022.
- **Southwest es punto a punto (point-to-point), no hub-and-spoke**, aunque aquí MCI se comporta como un mini-hub (2,206 pasajeros en conexión en los datos). En una red punto a punto no hay "bancos" de vuelos que reiniciar, así que una falla local se filtra a muchas ciudades a la vez.
- **Control operacional (14 CFR Part 121):** el **despachador (dispatcher) y el capitán comparten la responsabilidad legal** de liberar cada vuelo. Una IA puede recomendar, pero **no puede** liberar un vuelo legalmente.

### 1.2 Gestión de tráfico de la FAA (fuera del control de Southwest)
| Herramienta | Qué hace | Palanca de la aerolínea |
|---|---|---|
| **Programa de Demora en Tierra (GDP)** | Los vuelos *hacia* MCI sí despegan, pero con horas de salida asignadas (EDCT). La demora se absorbe en tierra, en el origen. | Intercambiar y sustituir "slots" entre tus propios vuelos (vía FAA Collaborative Decision Making), cancelar para liberar slots a vuelos de mayor valor |
| **Parada en Tierra (Ground Stop, GS)** | Ningún vuelo despega hacia MCI. Los que ya están en el aire deben esperar en patrón de espera, continuar o desviarse. | Decidir qué vuelos en el aire se desvían y a dónde; qué vuelos de origen cancelar o retener |
| **Reroutes / Airspace Flow Programs** | Desvían vuelos alrededor del clima | Planificación de combustible, tiempos de bloque más largos, impacto en horas de servicio de la tripulación |

### 1.3 Restricciones del aeropuerto (el problema de "nada se mueve", keynote p.8)
- **Cierres de rampa por rayos.** **No hay un estándar universal**: cada aeropuerto fija el suyo. La práctica común por niveles: dejar de cargar combustible a ~5 millas, dejar de usar audífonos/headsets a ~3 millas, despejar la rampa a ≤2 millas, y luego esperar **15 min sin rayos** para reanudar. Cada rayo nuevo reinicia el reloj. **Implicación:** puedes tener tripulaciones legales, aviones con combustible y pasajeros abordados, y aun así nada se mueve. Además, los aviones que esperan en las puertas empiezan a correr el reloj de la **regla de demora en pista (tarmac delay)**.
- **Datos de MCI.** La nueva terminal única abrió el **28 de febrero de 2023**, con ~40 puertas ampliables a 50. Southwest es la aerolínea más grande en MCI (~45–50% de participación en 2023). *Las "113 de 118 puertas Apex" del keynote son datos de la simulación.*
- **Granizo y tornado.** Los aviones estacionados en MCI durante granizo necesitan **inspecciones de daños antes de volar**. La capacidad de mantenimiento se vuelve entonces el cuello de botella de la mañana siguiente. Una alerta de tornado implica **refugio en el lugar (shelter-in-place)** en la terminal con miles de personas, incluidos pasajeros en silla de ruedas y menores no acompañados (UMs).

### 1.4 Reglas que se vuelven restricciones duras
| Regla | Restricción | Por qué importa aquí |
|---|---|---|
| **Descanso de pilotos: FAR Part 117** | ≥10 h de descanso antes de servicio, con ≥8 h de oportunidad de sueño; los límites del período de servicio de vuelo dependen de la hora de presentación y del número de tramos; ≥30 h libres en cualquier ventana de 168 h | Las tripulaciones "se vencen" (time out) durante las esperas; las tripulaciones demoradas no pueden volar la primera ola de mañana |
| **Descanso de sobrecargos: 14 CFR 121.467 (regla final 2022)** | 10 horas consecutivas de descanso, **sin reducción permitida** | Igual que pilotos: los sobrecargos suelen ser la restricción que manda (15 tripulaciones tienen <4 h de servicio restante) |
| **Demora en pista (tarmac delay)** | Opción de desembarcar a las 3 h (doméstico) / 4 h (internacional); comida y agua a las 2 h | Paradas en tierra con aviones abordados en puerta o en aeropuertos de desvío |
| **Reembolsos automáticos del DOT (vigentes desde 28-oct-2024; núcleo escrito en la ley FAA Reauthorization Act 2024)** | Reembolso si se cancela, o si la demora es ≥3 h doméstico / ≥6 h internacional, y el pasajero rechaza la reubicación; 7 días hábiles para pagar | Costo en efectivo de cada cancelación; define la decisión "reubicar vs. reembolsar" |
| **Clima = incontrolable** | Los compromisos de servicio al cliente del DOT (comidas, hoteles) apuntan a disrupciones *controlables*. Hoteles por clima son política de la empresa y buena voluntad, no obligación legal. *(Nota: la propuesta separada de compensación por demoras fue retirada en nov-2025.)* | El gasto en hoteles es una **decisión de negocio**, por eso el COO pregunta si reservar ya |
| **Internacional (CUN)** | Responsabilidad bajo el Convenio de Montreal; se necesita **CBP** (aduanas) para procesar llegadas, así que un vuelo internacional desviado no puede ir a un aeropuerto sin aduanas | Vuelo F06/A06 a CUN, 435 pasajeros internacionales en los datos |

---

## 2. Lo que dicen realmente los datos (análisis de los archivos entregados)

### 2.1 Cifras principales (Recovery Dataset)
| Métrica | Valor | Y entonces qué |
|---|---|---|
| Salidas / pasajeros reservados | 67 vuelos / **9,017 pax** (85.5% de ocupación sobre 10,541 asientos) | Poca capacidad libre para reubicar |
| Pasajeros en conexión | **2,206** | Necesitan reruteo a nivel de red, no solo reubicación en MCI |
| Menores no acompañados | **69** | Grupo de tolerancia cero: la custodia debe ser continua |
| Solicitudes de silla de ruedas / servicio | **291** | Restricciones para refugio, desembarque y transporte a hoteles |
| Pasajeros internacionales | **435** | Restricciones de CBP y documentación |
| Habitaciones de hotel necesarias (est.) vs. disponibles | **1,335 vs. 207 → faltan 1,128** | Los hoteles son la primera pared dura |
| Pax **sin** asiento en vuelos posteriores del mismo día | **7,096** | La reubicación no alcanza. Se requiere el día siguiente y secciones extra |
| Vuelos en la ventana de tormenta 11:00–19:00 | **33 vuelos · 4,503 pax · 1,107 en conexión · 38 UMs · 724 habitaciones** | La población central expuesta |
| Tripulaciones con riesgo de legalidad ALTO | **13** (C05, C07, C26, C27, C31, C36, C41, C45, C46, C57, C60, C64, C67) | Se vencerán con cualquier demora |
| Tripulaciones que necesitan hotel si se cancela | **18 tripulaciones ≈ 108 personas** | Solo las habitaciones de tripulación consumen **~la mitad** de las 207 disponibles |
| Aviones con mantenimiento crítico | **12** (plazos del 10/06 16:00 → 10/07 07:00) | Si quedan atrapados en MCI quedan sin poder volar. Primero enviarlos a mantenimiento |
| Tripulaciones de reserva | 5 pares de pilotos + 7 equipos de sobrecargos, **todos ubicados en MCI** | Reservas en la estación cerrada son el lugar equivocado |

### 2.2 Vuelos de riesgo combinado en la ventana de tormenta
Estos vuelos acumulan varios problemas a la vez. Deben decidirse primero, ya sea para protegerlos o consolidarlos temprano:
- **F25 MCO (P1)**: avión con mantenimiento crítico (plazo 10/06 21:45) en un vuelo P1
- **F26 HOU (P2)**: tripulación de riesgo ALTO, 125 pax sin cobertura posterior, 3 UMs
- **F36 PHX (P4)**: inspección pendiente, tripulación de riesgo ALTO, 127 sin cobertura. **Fuerte candidato a consolidación**
- **F41 LAS (P4)**: avión con mantenimiento crítico y tripulación de riesgo ALTO. **Fuerte candidato a cancelar/consolidar** (LAS tiene capacidad posterior "Buena", 180 asientos)
- **F43 MCO (P3)**: 143 sin cobertura, 16 pax internacionales, 43 habitaciones
- **F50 PHX (P2)**: avión con mantenimiento crítico, 148 sin cobertura, 58 habitaciones
- **F37 ATL / F38 MDW / F39 DEN**: aviones con mantenimiento crítico que vencen pocas horas después de la tormenta

### 2.3 Problemas de calidad de datos (importante, y probablemente intencional)
Los archivos **se contradicen entre sí**, que es el problema de la "fuente única de verdad" (single source of truth) que pregunta el keynote en p.11:
- **Tipos de avión distintos: 37 de 67** entre el docx y el xlsx (p. ej., A01 es un 737-800 en el docx y un MAX 8 en el xlsx).
- **Prioridades distintas: 53 de 67.** El docx tiene 23 P1 y el xlsx 7. El P1 del vuelo #1 en el docx es P3 en el xlsx.
- **Los conteos de pasajeros difieren en cada vuelo**: 9,888 (docx) vs. 9,017 (xlsx) vs. "~7,400" y "8,215" en las láminas.
- **Las horas de salida difieren** (06:05 vs. 06:00, etc.).
- **Fechas.** El xlsx dice que la fecha de simulación es 6 de oct, pero la tormenta llega el 7. Varios plazos de mantenimiento (A02 10/06 16:00) ya pasaron en el Día 2.
- **Prioridad de avión vs. de vuelo.** El xlsx tiene *ambas*, "Operational Priority" (vuelo) y "Recovery Priority" (avión), y a menudo no coinciden. Es realista: un vuelo P4 puede ir en un avión P1.
- **Doble conteo de asientos posteriores.** Sumar "Seats on Later Flights" por vuelo da 1,921, pero la pestaña por destino muestra 1,239. Varios vuelos al mismo destino compiten por los *mismos* asientos posteriores.
- **Tarifas de hotel en conflicto.** La pestaña Hotel Inventory muestra tarifas de disrupción de $109–159, mientras el archivo de Transportation lista $110–275 por categoría.
- **Clases de cabina.** El archivo de Transportation asigna hoteles según "Primera/Business". **Southwest no tiene primera ni business.** Desde el 27 de enero de 2026 vende las tarifas **Basic / Choice / Choice Preferred / Choice Extra**, con asientos asignados y de espacio extra. Conviene mapear las categorías de hotel a **tarifa y nivel de Rapid Rewards**.
- **Escenario A31.** La lámina dice que la tripulación tiene 4:20 de servicio restante; el xlsx dice que el servicio restante de sobrecargos de C31 es 3.3 h con riesgo ALTO.

> **Recomendación:** Tratar la reconciliación como el **Paso 1 de tu solución**. Construye una tabla canónica a nivel de vuelo, marca cada conflicto y declara qué fuente gana y por qué. Eso es literalmente el trabajo de la capa de datos del sistema.

### 2.4 Lo que *falta* en los datos (hay que suponerlo o pedirlo)
- **El itinerario de llegadas** (67 arribos): para saber qué aviones y tripulaciones vienen *hacia* la tormenta
- **Pairings de tripulación** (qué vuelos opera cada tripulación después)
- **Asientos por vuelo** (se pueden derivar: 737-700 = 143, 737-800 / MAX 8 = 175)
- Volumen de equipaje, asignación de puertas, roles del personal de tierra, inventario de combustible
- Bases y capacidad de mantenimiento en cada estación
- Costos: costo por cancelación, por desvío, por noche de hotel de tripulación, exposición a reembolsos, ingreso por vuelo
- Itinerario del día siguiente (jueves): necesario para juzgar la "preparación de la mañana siguiente"

---

## 3. Variables que necesitamos conocer

Agrupadas por dominio. **Negrita** = variable que cambia continuamente y debe monitorearse en vivo.

| Dominio | Variables | Fuente en el dataset |
|---|---|---|
| **Clima** | **Probabilidad del pronóstico, ventana de impacto, ubicación y distancia de celdas, distancia de rayos, viento y ráfagas, granizo, avisos/alertas de tornado**, confianza del pronóstico, posibles ventanas de reapertura entre olas | Solo láminas |
| **ATC / FAA** | **Estado de GDP/GS, tasa de llegadas del aeropuerto, EDCTs, hora esperada de fin del GS**, reroutes, aceptación de aeropuertos de desvío | Solo láminas |
| **Aeropuerto (MCI)** | **Rampa abierta/cerrada (reloj de rayos)**, puertas disponibles, estado de pistas, capacidad de la terminal, concesiones, energía/TI, personal de TSA, disponibilidad de CBP | Láminas (puertas 113/118) |
| **Aeronave** | ID, tipo, asientos, **ubicación actual**, % de combustible, **plazo y estado de mantenimiento**, próximos tramos 1–4, prioridad de recuperación, posición nocturna, exposición a granizo | Pestaña Aircraft |
| **Tripulación** | Base, **ubicación actual, servicio restante de pilotos y sobrecargos**, descanso mínimo, riesgo de legalidad, plan de deadhead, necesidad de hotel, pairing | Pestaña Crew |
| **Tripulaciones de reserva** | Tipo, ubicación, hora disponible, horas de servicio, estado, restricciones (internacional, nocturno, calificado DEN) | Pestaña Reserve Crews |
| **Pasajeros** | Reservados, en conexión, **UMs, silla de ruedas/médicos, internacionales**, familias, nivel de lealtad/tarifa, destino final, **estado de reubicación** | Pestaña Passenger Recovery |
| **Capacidad de recuperación** | **Asientos libres en vuelos posteriores por destino**, próxima salida, alternativas de conexión, calificación de capacidad | Pestaña Later Flight Capacity |
| **Hoteles y transporte** | **Habitaciones disponibles**, tarifa, distancia, shuttle, capacidad del bus por viaje, último check-in, preferencia tripulación/pax; vans (4×16 + 4×8 asientos), tarifas de renta ($400 / $325 por hora), Uber XL ($70 por viaje) | Hotel Inventory y archivo Transportation |
| **Red** | Rutas por región y nivel, frecuencia (Tier 1: 5–7 al día), estaciones alternas (DEN, DAL, MDW, BWI, STL) y aeropuertos de desvío (STL, OMA, DSM, ICT, TUL) y su personal, puertas, mantenimiento, hoteles, conectividad | Archivo Tiers, lámina p.14 |
| **Financieras** | Exposición a reembolsos, costo de hoteles, horas extra, costo de desvíos, ingresos en riesgo, costo de una falsa alarma | *Faltan* |
| **Comunicaciones** | **Qué se le dijo a quién y cuándo**, desinformación en circulación, alcance de los canales de notificación | Lámina p.11 |
| **Tiempo** | **Tiempo hasta el impacto, fechas límite de decisión (el último momento en que una opción sigue disponible)**, relojes de servicio, relojes de pista, último check-in de hotel (22:00–24:00), plazos de mantenimiento | En todo |

---

## 4. Partes interesadas (stakeholders; el cliente no cuenta)

### Internas (Southwest)
| Parte interesada | Rol en este evento | Qué necesita / qué controla |
|---|---|---|
| **COO** | Tomador de decisiones final y responsable | Opciones y consecuencias, rápido |
| **Network Operations Control (NOC)**, incl. el "Network Disruption Pod" de Southwest posterior a 2022 | Dirige la recuperación de toda la red | Una imagen integrada |
| **Despacho (Dispatch)** | Liberación legal de vuelos (compartida con el capitán), combustible, planeación de desvíos | Clima, ATC, combustible, alternos |
| **Programación y seguimiento de tripulaciones (Crew Scheduling / Tracking)** | Legalidad, reasignaciones, reservas, deadheads, hoteles de tripulación | Relojes de servicio en vivo, pairings |
| **Pilotos (sindicato: SWAPA) y sobrecargos (sindicato: TWU Local 556)** | Vuelan el plan; reporte de fatiga; reglas del contrato | Asignaciones tempranas y precisas; hoteles |
| **Mantenimiento e Ingeniería / Control de Mantenimiento** | Plazos, inspecciones (granizo), decisiones de avión fuera de servicio | Dónde estará cada avión |
| **Operaciones de la estación MCI** (rampa, puerta, agentes de servicio al cliente) | Ejecuta todo en tierra; faltas de personal cuando terminan los turnos | Prioridades claras, relevo de personal |
| **Operaciones de tierra / Equipaje** | El equipaje sigue a los pax (o no) | Decisiones de reubicación a tiempo |
| **Comunicación con clientes / Redes sociales / Comunicación corporativa** | Fuente única de verdad; combatir la desinformación | Mensajes aprobados y consistentes |
| **Relaciones con clientes / Reembolsos** | Cumplimiento de reembolsos del DOT, vouchers | Listas de cancelaciones |
| **Planeación de red / Gestión de ingresos** | Exenciones de viaje, secciones extra, itinerario de mañana | Plan de recuperación |
| **Meteorología (interna)** | Interpretar pronósticos para operaciones | Feeds de pronóstico |
| **Seguridad, Legal/Regulatorio, Finanzas, RR.HH./Relaciones laborales, TI** | Barandillas, cumplimiento, costo, reglas laborales, disponibilidad de sistemas | Rastro de auditoría, datos de costo |

### Externas (fuera del control de Southwest, keynote p.8)
- **FAA**: Centro de Comando del Sistema ATC (nacional), Kansas City Center (ZKC), Torre/TRACON de MCI. Son dueños de las decisiones de GDP/GS.
- **National Weather Service / Aviation Weather Center / Storm Prediction Center**
- **Departamento de Aviación de Kansas City** (operaciones del aeropuerto MCI): política de rayos en rampa, puertas, inspección de pistas, bomberos y rescate (ARFF), Centro de Operaciones de Emergencia del aeropuerto
- **TSA** (personal de los filtros de seguridad) y **CBP** (llegadas internacionales, CUN)
- **Proveedor de combustible, manejadores de tierra contratados, catering, concesiones**
- **Hoteles y empresas de transporte terrestre** (buses, vans, Uber)
- **Aeropuertos de desvío y alternos** (STL, OMA, DSM, ICT, TUL) y otras estaciones de Southwest (DEN, DAL, MDW, BWI)
- **Otras aerolíneas**: compiten por los mismos hoteles, puertas y slots de ATC, y son una posible opción de reubicación (Southwest tiene interline limitado)
- **Manejo de emergencias de la ciudad/condado, policía, medios**
- **US DOT** (aplicación de protección al consumidor) y **FAA** (supervisión de seguridad)

---

## 5. Alcance del problema

**Declaración del problema (borrador):**
> Para un evento climático severo, pronosticable pero incierto, en MCI (Día 1 18:00 → Día 3 recuperación), decidir **cuándo y cómo** reducir, proteger y reposicionar la operación de Southwest en MCI. La seguridad y la legalidad nunca se comprometen, la red puede operar la mañana siguiente, y se minimizan el daño a pasajeros y el costo total. Las decisiones se toman lo bastante temprano para conservar opciones.

| Dentro del alcance | Fuera del alcance (solo entradas o restricciones) |
|---|---|
| Vuelos de Southwest que tocan MCI (67 salidas y 67 llegadas) **y sus rotaciones posteriores** | Operaciones de otras aerolíneas |
| Decisiones: **Hold / Delay / Cancel / Divert / Consolidate / Reposition** (retener / demorar / cancelar / desviar / consolidar / reposicionar), reasignación de tripulaciones, despliegue de reservas | Decisiones de ATC de la FAA (nosotros *respondemos* al GDP/GS) |
| Reubicación de pasajeros, hoteles, transporte terrestre, pasajeros con necesidades especiales | Decisiones de infraestructura del aeropuerto (cierre de rampa, inspección de pistas) |
| Comunicaciones a empleados y clientes | Planeación de itinerarios a largo plazo, precios |
| Preparación para la **primera ola de mañana** | El trabajo físico de mantenimiento (programamos *dónde/cuándo*, no cómo) |
| El diseño del sistema de IA: agentes, datos, derechos de decisión, supervisión humana | Cambios al contrato laboral |

**Horizonte de tiempo:** T-16 h (Día 1 18:00) → impacto (Día 2 11:00–19:00) → extensión catastrófica (+12–36 h) → regreso al itinerario normal.

**Fases de decisión** (cada una tiene opciones distintas, así que el sistema debe saber en cuál está):
1. **Pre-evento (T-16 h → T-2 h):** cancelaciones proactivas, exenciones de viaje, reposicionar aviones y tripulaciones, reservar hoteles, mover aviones con mantenimiento crítico
2. **Inicio (T-2 h → GS):** retener en origen vs. continuar, manejo de slots del GDP, últimas salidas de MCI
3. **Parada en tierra:** decisiones de aviones en el aire (hold, continuar o desviar: el caso A31), cuidado de pax, regla de pista
4. **Catastrófica (sin hub mañana):** operar la red *alrededor* de MCI; alojamiento masivo; relevo de empleados
5. **Recuperación:** secuenciar la reapertura (tripulaciones legales, aviones inspeccionados), secciones extra, reunión de equipaje, reembolsos

---

## 6. Procesos y software que ya existen (no reinventar)

**Procesos de la industria**
- **Centro de Control de Operaciones de la aerolínea (OCC/NOC)** con manuales de operaciones irregulares (IROPS) y estrategias de "pre-cancelación": cancelar el día anterior es práctica estándar para que tripulaciones y aviones queden en el lugar correcto
- **Exenciones / avisos de viaje (travel waivers)**: cambios gratuitos emitidos antes de las tormentas para que los pasajeros se reubiquen solos. Es barato y reduce la aglomeración en el aeropuerto
- **FAA Collaborative Decision Making (CDM)**: aerolíneas y FAA comparten datos; las aerolíneas intercambian slots dentro de un GDP. Estado público en nasstatus.faa.gov
- **Centro de Operaciones de Emergencia del aeropuerto / Sistema de Comando de Incidentes (ICS)**: estructura estándar de manejo de emergencias en EE. UU.
- **Airport-CDM (A-CDM)**: hitos compartidos de rotación entre aeropuerto, aerolíneas y manejadores de tierra

**Categorías de software** (existen vendedores reales en cada una; verifica los productos actuales antes de citar):
| Categoría | Ejemplos para investigar |
|---|---|
| Control de operaciones / de movimientos | Lufthansa Systems NetLine/Ops, CAE (antes Sabre AirCentre), Jeppesen (Boeing), IBS |
| Seguimiento y recuperación de tripulaciones | Jeppesen Crew Tracking, CAE crew, SkySolver de GE (asociado con los problemas de tripulación de Southwest en 2022; verificar) |
| Optimizadores de recuperación de aviones/itinerario | Amadeus Schedule Recovery, académicos: AIRS (2025), DTU DESCARTES |
| Reubicación de pasajeros | Amadeus Altéa (plataforma de reservas de Southwest), herramientas de reubicación de Sabre |
| Reserva de hoteles y transporte para pasajeros afectados | Plataformas especializadas en hoteles para pasajeros afectados (distressed passengers) |
| Clima y rayos | NWS/Storm Prediction Center, herramientas de clima de la FAA, redes comerciales de detección de rayos |
| Apoyo a decisiones en IROPS | stratosX X360, Flightscape, otros |

**Brecha conocida de la industria (vale la pena decirla en tu presentación):** los vendedores resuelven *piezas* (pax, aviones o tripulaciones), y **la recuperación de tripulaciones es lo más difícil** por las reglas de servicio y descanso. Las aplicaciones de operaciones y las herramientas de recuperación históricamente están aisladas y son difíciles de integrar. **Una capa de orquestación agéntica a través de esos silos es justamente la oportunidad.**

**Lecciones específicas de Southwest (dic. 2022)**
- ~16,700–16,900 cancelaciones, >2 millones de pasajeros afectados. **Multa récord del DOT de $140 M** (dic. 2023).
- Causa raíz: la tormenta lo inició, pero **el software de programación de tripulaciones se saturó con el volumen de cambios**, lo que obligó a reasignaciones manuales por teléfono. Southwest se recuperó días después que otras aerolíneas.
- Respuesta: compromiso tecnológico de **$1.3 mil millones** en 2023, herramientas de recuperación de tripulaciones mejoradas, un **"Network Disruption Pod"**, fusión de planeación de red con control de operaciones, tableros en tiempo real y AWS como socio en la nube.
- **Lección para tu diseño:** *el propio sistema no debe convertirse en el punto de falla bajo carga máxima.* Incluye escalabilidad, degradación controlada y un respaldo manual.

---

## 7. Casos extremos y cómo manejarlos

| Caso extremo | Por qué es difícil | Principio de manejo |
|---|---|---|
| **La tormenta falla o llega tarde** (falsa alarma) | Las cancelaciones proactivas parecen un desperdicio; molestia del cliente | Decidir con **valor esperado** (probabilidad × impacto), registrar el razonamiento al momento de decidir; preferir primero acciones **reversibles** (exenciones, *reservas provisionales* de hotel, posicionamiento de tripulaciones) |
| **Varias olas de tormenta** (reabre y vuelve a cerrar) | Reiniciar un banco solo para dejarlo varado otra vez | No volver a llenar MCI en huecos cortos salvo que la siguiente ventana esté confirmada; mantener aviones en estaciones fuertes |
| **Cierre catastrófico de 24–36 h** | "Mañana no hay hub" | Operar la red **alrededor** de MCI: cancelar tramos que tocan MCI, enlazar rotaciones directas (p. ej., DEN↔DAL), llevar pasajeros en bus a STL/OMA, reconstruir el itinerario de mañana sin MCI |
| **Avión en el aire durante el GS** (A31: 158 pax, 42 en conexión, 3 en silla de ruedas, ~55 min de combustible, tripulación ~4 h) | El combustible y los relojes de servicio corren a la vez | Desviar al aeropuerto que **mejor proteja a pax y red dentro del límite de combustible**, no solo el más cercano: una estación de Southwest con personal, puertas, conectividad y hoteles (p. ej., STL) es mejor que un campo pequeño. Decidir **antes** del límite de combustible. El despachador y el capitán son dueños de la decisión |
| **Vuelo internacional desviado (CUN)** | Necesita CBP | Desviar solo a aeropuertos con capacidad de aduanas |
| **Inventario de hoteles agotado** (faltan >1,100) | Tripulaciones y pax compiten | **Habitaciones para tripulación primero** (sin descanso legal no hay vuelos mañana), luego UMs/familias/médicos, luego el resto; ampliar al radio de 15 millas, otras ciudades en bus, catres y cuidado en terminal como último recurso |
| **Menores no acompañados pasando la noche** | Problema legal y de deber de cuidado | Tolerancia cero: escolta nombrado, contacto con tutor, nunca dejarlos en la terminal; marcarlos en el sistema a T-16 h |
| **Pasajeros en silla de ruedas / médicos durante refugio por tornado** | Movilidad, medicación | Lista preidentificada, personal asignado, coordinación con emergencias médicas del aeropuerto |
| **Daño por granizo a aviones en MCI** | La flota de la mañana siguiente queda sin poder volar hasta inspección | Sacar los aviones antes de la tormenta cuando sea posible; preubicar equipos de inspección |
| **Avión con mantenimiento crítico atrapado** | Los plazos vencen (12 aviones) | Enviarlos a estaciones de mantenimiento *antes* de la tormenta, aun a costa de un vuelo |
| **Vencimiento masivo de tripulaciones / tripulaciones varadas fuera de su base** | La primera ola de mañana colapsa | Proteger ventanas de descanso, desplegar reservas a *estaciones remotas*, no a la estación cerrada |
| **Empleados no pueden llegar al aeropuerto, terminan turnos** | La capacidad de la estación colapsa | Plan de relevo de personal, habitaciones para el personal, pedir personal prestado a estaciones cercanas |
| **Desinformación ("el aeropuerto va a cerrar")** | Los pax inundan o abandonan el aeropuerto | Una fuente de verdad, corrección rápida, los mismos hechos a empleados *antes o junto con* los clientes |
| **Caída o sobrecarga de TI** (lección 2022) | Las herramientas de recuperación fallan en el pico | Procedimientos en modo degradado, respaldo manual, sistemas probados bajo carga |
| **Disrupción simultánea en otro lugar** (p. ej., tormentas en DEN) | Las estaciones alternas dejan de ser seguras | El sistema debe reordenar los alternos continuamente |
| **Se acerca el límite de demora en pista** | Regla federal, multas grandes | Alertas automáticas a las 2 h (comida/agua) y antes de los límites de 3 h / 4 h |

---

## 8. Cómo se ve el éxito

### Para la operación (el evento)
| Dimensión | Ejemplo de KPI y meta (pon tus propios números) |
|---|---|
| **Seguridad** | Cero incidentes de seguridad; **cero** violaciones de legalidad de tripulación; cero violaciones de la regla de pista |
| **Deber de cuidado** | **100%** de UMs supervisados y reunidos; 100% de pax en silla de ruedas/médicos asistidos; 0 pax vulnerables sin ubicar durante la noche |
| **Preparación de mañana** | % de salidas de la primera ola del jueves con avión **y** tripulación legal en posición antes de las 05:00 |
| **Velocidad de recuperación** | Horas desde que despeja la tormenta hasta ≥95% del itinerario completado |
| **Resultado para pasajeros** | % de pax reubicados en 24 h; demora promedio al destino final; % que se reubicó solo con la exención |
| **Costo** | Costo total de la disrupción (hoteles, reembolsos, horas extra, desvíos) vs. un escenario base/reactivo |
| **Comunicación** | Tiempo desde la decisión hasta la notificación a clientes y empleados (meta en minutos); cero mensajes contradictorios |
| **Salud de la red** | Número de ciudades afectadas aguas abajo; aviones y tripulaciones fuera de posición al final del día |

### Para el sistema de IA
- **Conciencia situacional:** una imagen única, viva y reconciliada, no 5 archivos en conflicto
- **Latencia de decisión:** minutos, no horas, desde un evento nuevo (p. ej., se emite el GS) hasta opciones ordenadas con sus consecuencias
- **Calidad de las recomendaciones:** % de recomendaciones aceptadas por humanos, y los resultados de las aceptadas vs. las rechazadas
- **Preservación de opciones:** el sistema avisa las fechas límite de decisión ("después de las 14:30 ya no puedes reposicionar A50 a mantenimiento")
- **Confianza y responsabilidad:** cada recomendación explica *por qué*; rastro de auditoría completo; los humanos pueden anularla
- **Resiliencia:** sigue funcionando con 10× el volumen de cambios (la lección de 2022)

---

## 9. Respuestas preliminares a las preguntas del COO del Día 1 18:00 (punto de partida)

| Pregunta | Inclinación | Razonamiento |
|---|---|---|
| ¿Operar normal el miércoles por la mañana? | **Sí, antes de ~10:00** | Los vuelos previos a la tormenta (14 antes de las 9:00) sacan aviones *de* MCI, que es justo lo que queremos |
| ¿Cancelar vuelos selectos de forma proactiva? | **Sí, selectivamente** | Consolidar vuelos P3/P4 dentro de 11:00–19:00 hacia destinos con capacidad posterior "Buena" (DEN, DAL, MDW, LAS, BWI, PHX), especialmente F36, F41, F39. Cancelar **viajes redondos** para mantener intactas las rotaciones |
| ¿Mover aviones fuera de MCI esta noche? | **Algunos** | Los 11 aviones que pernoctan se necesitan para la ola de la mañana, así que se quedan. Mover los de mantenimiento crítico a estaciones de mantenimiento; no traer aviones *de vuelta* a MCI durante la ventana |
| ¿Traer tripulaciones de reserva extra a MCI? | **No, posicionarlas en estaciones remotas** | Las 12 reservas ya están en MCI. Los aviones quedarán retenidos en DEN/DAL/MDW/BWI, y *ahí* se necesitarán las tripulaciones |
| ¿Reservar hoteles ahora a mayor costo? | **Sí para tripulación, reserva provisional para pax** | 207 habitaciones vs. 1,335 necesarias; solo las tripulaciones necesitan ~108. Reservar temprano es un seguro barato; se libera si la tormenta falla |
| ¿Empezar a notificar a los pasajeros? | **Sí: emitir una exención de viaje esta noche** | La autoreubicación es la capacidad de recuperación más barata; reduce el número de personas en el aeropuerto mañana |
| ¿Proteger distinto lo internacional (CUN)? | **Sí** | No hay otro vuelo a CUN hoy, restricciones de CBP, exposición al Convenio de Montreal |
| ¿Posicionar aviones en DEN/DAL/MDW/BWI en lugar de MCI? | **Sí, para los aviones que de otro modo llegarían a MCI entre 11:00–19:00** | Las estaciones grandes tienen puertas, mantenimiento, tripulaciones y conectividad |

---

## 10. Hacia el Sistema de Operaciones con IA Agéntica (semillas de diseño)

### Agentes candidatos
| Agente | Monitorea continuamente | Recomienda / hace |
|---|---|---|
| **Orquestador ("Ops Brain")** | Todos los agentes, fase del evento, fechas límite de decisión | Construye conjuntos de opciones integrados; dirige decisiones al humano correcto; da seguimiento a las consecuencias |
| **Centinela de Clima y ATC** | Feeds del NWS, distancia de rayos, GDP/GS/EDCTs de la FAA | Convierte pronósticos en probabilidad × impacto por hora; avisa de cambios de fase |
| **Recuperación de Red y Aviones** | Posiciones de aviones, rotaciones, plazos de mantenimiento | Opciones de cancelar/consolidar/reposicionar/desviar con impacto posterior |
| **Legalidad y Recuperación de Tripulaciones** | Relojes de servicio, descanso, pairings, reservas | Predice vencimientos; propone reasignaciones y ubicación de reservas |
| **Mantenimiento** | Plazos, exposición a granizo, capacidad de inspección | Dirige aviones críticos; programa inspecciones |
| **Reubicación de Pasajeros** | Reservas, asientos libres, banderas de necesidades especiales | Reubica automáticamente en opciones protegidas; prioriza UM, médicos e internacionales |
| **Hoteles y Transporte Terrestre** | Inventario de habitaciones, tarifas, shuttles, vans | Retiene o reserva habitaciones (tripulación primero), planea ciclos de transporte |
| **Comunicaciones (Fuente Única de Verdad)** | Decisiones, redes sociales, registro de mensajes | Redacta mensajes consistentes a empleados y clientes; señala desinformación |
| **Cumplimiento y Auditoría** | Relojes de pista, obligaciones de reembolso, registros de decisiones | Avisa plazos regulatorios; registra el fundamento |

### Matriz de derechos de decisión (keynote p.18–20)
| La IA puede ejecutar automáticamente (bajo riesgo, reversible) | La IA recomienda, el humano aprueba | Solo humano (responsable) |
|---|---|---|
| Reconciliación de datos y alertas | Cancelaciones y consolidaciones proactivas | Liberación del vuelo (despachador y capitán) |
| Avisos de relojes de servicio y de pista | Reasignación de tripulaciones y despliegue de reservas | Decisión final de desvío |
| **Reservas provisionales** de hotel dentro de un presupuesto preaprobado | Desvíos (opciones ordenadas) | Llamadas de refugio en el lugar / seguridad |
| Reubicar pax en asientos **ya abiertos** de vuelos no afectados | Compromisos de hotel por encima del presupuesto | Cancelación a gran escala del hub (modo catastrófico) |
| Redactar mensajes; enviar actualizaciones de estado *ya aprobadas* | Declaraciones públicas | Excepciones laborales/contractuales |
| Verificar elegibilidad de exenciones de viaje | Secciones extra / reconstrucción del itinerario | Todo lo que tenga consecuencias de seguridad, regulatorias o financieras grandes |

### Principios de diseño a conservar
1. **Una capa de datos reconciliada**: los archivos se contradicen, así que el primer trabajo del sistema es la verdad.
2. **Consciente del tiempo**: cada opción caduca; mostrar al COO *cuándo* desaparece cada opción.
3. **Consciente de las consecuencias**: nunca recomendar una acción sin sus efectos posteriores (aviones, tripulación, pax, costo, mañana).
4. **Primero lo reversible**: preferir acciones que se puedan deshacer mientras la incertidumbre es alta.
5. **Humano en el ciclo según el nivel de riesgo**, con explicaciones y rastro de auditoría.
6. **Construido para carga máxima y falla**: la falla de Southwest en 2022 fue una falla de *sistema*.
7. **Simular antes de actuar**: usar este mismo dataset como escenario de prueba (un gemelo digital).

---

## 11. Próximos pasos sugeridos para el equipo
1. **Reconciliar los datasets** en una tabla maestra (vuelo + avión + tripulación + pax) y documentar cada conflicto y supuesto.
2. **Preguntar al instructor** por las piezas faltantes: itinerario de llegadas, pairings de tripulación, itinerario del jueves, cifras de costo.
3. Construir la **línea de tiempo de decisiones por fase** (secciones 5 y 9) y una **recomendación vuelo por vuelo** (proteger / demorar / consolidar / cancelar / reposicionar) con justificación.
4. Resolver **A31** explícitamente como ejemplo trabajado de una decisión con múltiples restricciones.
5. Dibujar la **arquitectura de agentes** y la **matriz de derechos de decisión** (sección 10) y mapear cada agente a los datos que necesita.
6. Definir **KPIs de éxito** con números meta y comparar un escenario *reactivo* vs. uno *proactivo / asistido por IA*.

---

## Glosario inglés → español

| Inglés | Español |
|---|---|
| Aircraft rotation / line of flying | Rotación de aeronave (la cadena de tramos que vuela un avión en un día) |
| Crew pairing | Secuencia de vuelos asignada a una tripulación |
| Deadhead | Tripulación que viaja como pasajera para posicionarse en otro lugar |
| Duty time / duty hours remaining | Horas de servicio / horas de servicio restantes |
| Time out | Quedar sin horas legales de servicio |
| Reserve crew | Tripulación de reserva |
| Dispatcher | Despachador de vuelos |
| Flight release | Liberación (autorización legal) del vuelo |
| Ground Delay Program (GDP) | Programa de demora en tierra |
| Ground Stop (GS) | Parada en tierra (ningún vuelo despega hacia ese aeropuerto) |
| EDCT | Hora de salida controlada asignada por la FAA |
| Slot | Espacio/horario asignado de salida o llegada |
| Hold (aire) / Hold (origen) | Esperar en patrón de espera / retener en el aeropuerto de origen |
| Divert | Desviar a otro aeropuerto |
| Consolidate | Consolidar (juntar dos vuelos en uno) |
| Reposition | Reposicionar (mover un avión o tripulación sin pasajeros) |
| Ramp | Rampa (zona de estacionamiento y servicio de aviones) |
| Tarmac delay | Demora en pista con el avión dentro y sin poder desembarcar |
| Shelter-in-place | Refugio en el lugar (quedarse dentro de la terminal por seguridad) |
| Connecting passengers | Pasajeros en conexión |
| Unaccompanied minor (UM) | Menor no acompañado |
| Wheelchair / service request | Solicitud de silla de ruedas / asistencia |
| Reaccommodation / rebooking | Reubicación / reprogramación de pasajeros |
| Travel waiver | Exención de viaje (cambio gratis para los pasajeros) |
| IROPS (irregular operations) | Operaciones irregulares (disrupciones) |
| NOC / OCC | Centro de control de operaciones de la aerolínea |
| Hub / point-to-point | Hub (centro de conexiones) / red punto a punto |
| Station | Estación (aeropuerto donde la aerolínea tiene operación propia) |
| Stakeholder | Parte interesada |
| Single source of truth | Fuente única de verdad |
| Human-in-the-loop | Humano en el ciclo (una persona aprueba o supervisa) |
| Audit trail | Rastro de auditoría |
| Agentic AI | IA agéntica (agentes que perciben, deciden y actúan) |
| Orchestrator | Orquestador (agente que coordina a los demás) |
| Digital twin | Gemelo digital (réplica simulada del sistema) |
| Load factor | Factor de ocupación |
| Pax | Pasajeros |
| COO | Director de Operaciones |
| CBP | Aduanas y Protección Fronteriza de EE. UU. |
| TSA | Administración de Seguridad en el Transporte (filtros de seguridad) |
| ATC | Control de tráfico aéreo |
| FAA / DOT | Administración Federal de Aviación / Departamento de Transporte de EE. UU. |
| Rapid Rewards | Programa de lealtad de Southwest |

---

## Fuentes
- Multa de $140 M del DOT a Southwest: [NerdWallet](https://www.nerdwallet.com/article/travel/southwest-faces-140-million-penalty-for-2022-holiday-meltdown), [WFAE/NPR](https://www.wfae.org/business/2023-12-18/southwest-will-pay-a-140-million-fine-for-its-meltdown-during-the-2022-holidays)
- Inversiones de Southwest tras el colapso: [CIO Dive](https://www.ciodive.com/news/Southwest-tech-crisis-report-remediation-plans/646823/), [AviationPros](https://www.aviationpros.com/ground-support-worldwide/airlines/news/53028377/southwest-airlines-details-plan-to-prevent-another-winter-meltdown), [Travel Market Report](https://travelmarketreport.com/news/articles/southwest-hopes-to-avoid-another-meltdown-with-upgrades-to-equipment-and-staffing)
- Reembolsos automáticos del DOT: [Frommer's](https://www.frommers.com/blogs/passportable/new-airline-refund-rules-just-went-into-effect-what-you-re-owed-for-canceled-flights/), [The Points Guy](https://thepointsguy.com/news/flight-refund-rules-dot), [DWU Consulting](https://dwuconsulting.com/dwu-ai/dot-consumer-protection-rulemaking)
- Regla de demora en pista: [Regla final del DOT](https://www.transportation.gov/sites/dot.gov/files/2021-01/Tarmac%20Delay%20Final%20Rule.pdf)
- Descanso de pilotos (Part 117): [Extracto ALPA 117.25](https://alpamobile-docs.alpa.org/FTDT/regulatory-extracts/part-117-25-rest-period.html), [FAQ FAR117](https://far117understanding.com/faq-frequently-asked-questions-concerning-far-117/faq-rest-requirements/)
- Descanso de sobrecargos (121.467): [Federal Register 2022](https://www.govinfo.gov/content/pkg/FR-2022-10-12/html/2022-21963.htm)
- GDP vs. Ground Stop: [AeroCorner](https://aerocorner.com/blog/atc-ground-stops-flow-control/), [FlightQueue](https://flightqueue.com/glossary/ground-delay-program)
- Procedimientos de rayos en rampa: [AviationPros](https://www.aviationpros.com/ground-support-worldwide/ground-handling/ground-handlers-service-providers/article/10960146/know-when-to-leave-the-ramp-before-lightning-strikes), [Encuesta AMS de aeropuertos de EE. UU.](https://ams.confex.com/ams/95Annual/webprogram/Paper265940.html)
- Terminal de MCI y participación de Southwest: [Aviation Week](https://ngtest.aviationweek.com/air-transport/airports-networks/kansas-city-internationals-new-15b-terminal-opens), [Business Traveller](https://www.businesstraveller.com/news/southwest-airlines-increases-presence-in-kansas-city/)
- Tarifas y asientos asignados de Southwest 2026: [Relaciones con inversionistas de Southwest](https://investors.southwest.com/news-events/press-releases/detail/1885/choose-what-you-prefer-new-fare-bundles-extra-legroom-seats-assigned-seating-and-st-thomas-usvi-now-on-sale)
- Panorama del software de gestión de disrupciones: [Whitepaper de Amadeus](https://amadeus.com/documents/en/blog/pdf/2016/09/airline-disruption-management-whitepaper-2016.pdf), [Wipro](https://WWW.WIPRO.COM/content/dam/nexus/en/industries/travel-transportation-and-hospitality/offerings/from-chaos-to-harmony-the-future-of-airline-disruption-management.pdf), [AIRS arXiv 2025](https://arxiv.org/html/2510.26831v1)
