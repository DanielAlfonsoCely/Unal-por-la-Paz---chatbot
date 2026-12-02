# Bitácora del proyecto

Registro de lo que se ha hecho, en orden. Cada vez que se haga un commit con algo nuevo, se agrega aquí una entrada corta: qué se hizo, con qué script y qué decisión salió.

---

## Septiembre 2026 — Reporte de objetos del repositorio

- La Dirección Nacional de Bibliotecas entregó el **reporte de objetos de DSpace** (corte 10 jun 2026): ~36.800 documentos del repositorio institucional con metadatos (título, autor, fechas, tipo, Dewey, resumen, etc.). Está en `fuentes/`.
- Primer análisis con años 2011–2021 (`01_analisis_reporte/filtro_fechas.py`): 21.486 documentos en ese rango. Salida: `estadisticas_2011_2021.*`.
  - El script lee `reporte.pkl`, una copia del reporte en formato pandas. Si no está, se regenera con `pd.read_excel("Reporte de Objetos Dspace 10 jun 2026.xlsx").to_pickle("reporte.pkl")`.
- Se usa el campo **Fecha del documento** (no la fecha de carga al repositorio).

## Octubre 2026 — Filtro por Dewey

- `02_filtro_dewey/filtro_dewey.py` filtra por clasificación Dewey sin tocar el reporte original:
  - Descarta centenas 0, 1, 2, 4 y 8; 3xx pasa salvo 332 y 395; 5xx/6xx solo los de la lista; algunos códigos condicionales solo pasan acompañados.
  - Basta con que un código del documento pase. Se quitan tipos que no son texto (audio, imágenes, partituras…).
  - Rescate por palabras fuertes en título/resumen (reforma agraria, restitución, baldío, campesino, despojo, PDET, Ley 1448…).
- Resultado con 2011–2021: 21.486 → **8.837 candidatos**. Sin filtro de años (`--sin-anios`): **16.132**.
- `armar_excel_filtrados.py` arma el Excel de los candidatos para la coordinación (Resumen, Gráficas, Documentos, Cómo se filtró) y `quitar_descartados_excel.py` le quita a las gráficas los códigos Dewey descartados.
- `coocurrencia_dewey.py` ayudó a decidir las reglas condicionales (qué códigos van solos y con cuáles se acompañan).

## Octubre 2026 — Peso de los archivos

- `03_medicion_pesos/medir_pesos_total.py` consultó la API del repositorio (handle → bundles → ORIGINAL → bitstreams) para los 8.837: **52,1 GB** (44 GB en PDF). Ningún archivo se descargó; solo se midió.

## Octubre 2026 — Prueba de capacidad local (Comisión de la Verdad)

- Prueba en la torre (RX 9060 XT 16 GB): Dify + Ollama con 23 libros del Informe Final de la Comisión de la Verdad (`04_prueba_local_comision_verdad/pdfs_comision_verdad/`).
- Configuración: gemma4:12b con think apagado (proxy propio), embeddings bge-m3, búsqueda vectorial, Top K 6, chunks de 2048 con overlap 256.
- Concurrencia: con 5 preguntas a la vez ~30 s de mediana; con 10 pasa de 1 min. Sirvió como prueba de que un modelo local es viable, no como prototipo.
- Scripts: `proxy_nothink.py` (proxy que apaga el think de gemma4) y `prueba_concurrencia_ollama.py` / `prueba_concurrencia_dify.py` (N usuarios a la vez, directo a Ollama o pasando por Dify).

## Octubre–noviembre 2026 — Cruce con las bases legado

- `05_cruce_natalia/cruce_natalia.py` cruzó los documentos de las bases legado contra los candidatos del repositorio. Resultado entregado en `entregables/cruce_excel_repo_unal_2excels_propios.xlsx`.

## Noviembre 2026 — Clasificación con IA

- Muestra de 300 documentos para medir la IA (`06_clasificacion_ia/muestra_clasificacion.py`): grupos AJUSTE (100) y EVALUACIÓN (200), semilla 2026. La coordinación la clasificó a mano (`fuentes/Muestra_clasificacion_Natalia.xlsx`).
- `prompt_clasificacion.py` (prompt v1-2026-11-15) + `clasificar_ia.py` (Ollama, salida estructurada, reanuda desde `.jsonl`) + `evaluar.py` (compara contra la muestra; métrica: "¿llega a revisión?").
- Clases: INCLUIR, POSIBLE (ante la duda), EXCLUIR; REVISAR = sin resumen o con menos de 100 caracteres (no pasa por el modelo).
- Criterio: lo social alrededor de la tierra (reforma agraria); no tiene que estar ligado a paz o conflicto.
- Modelo final: **gemma4:31b-it-qat** en el Nodo 10 (RTX 3090), sin think, `--paralelo 2 --num-ctx 8192`.
  - EVALUACIÓN: 14 de 15 positivos detectados; 12 de 185 de más a revisión.
- Corrida total (17–18 nov, 11 h 38 min): **INCLUIR 1.026 · POSIBLE 1.072 · EXCLUIR 13.330 · REVISAR 704**. Salida: `datos/total_g31.xlsx`.
- Decisiones: se dejan los INCLUIR con dimensión agraria "secundaria" (dan variedad al corpus); no se hace pasada por título de los REVISAR.

## Noviembre 2026 — Prototipo en Dify

- `07_prototipo_dify/armar_excel_revision.py`: Excel de revisión para la coordinación (Resumen, Cómo leer, 2011-2021, Otros años, REVISAR). Entregado en `entregables/`.
- `07_prototipo_dify/armar_db.py`: DB tentativa = los **575 INCLUIR de 2011–2021** con todas las columnas del reporte, reordenadas y renombradas, ID = número del handle.
- Plan del prototipo: gemma4:31b en dos apps de Dify sobre la misma base (una respuesta concisa y otra analítica), para que el equipo pruebe estilo de respuesta, citas y qué hace cuando no sabe. La comparación de modelos la hace el equipo técnico.
- Siguiente: script para bajar los PDFs del repositorio y subirlos a Dify por API (los PDFs viven solo en el Nodo 10).

## 19 nov 2026 — Orden del repositorio

- Se ordenó la carpeta por etapas y se empezó a usar git solo para código y documentación (`.gitignore` ignora Excels, CSV, PDFs y carpetas de datos). Los datos se sincronizan entre equipos con Syncthing.

## 20 nov 2026 — Descarga de PDFs y acceso desde la torre

- Acceso SSH desde la torre Windows al Nodo 10 (Tailscale + llave `dani_ssh_torre`, alias `nodo10`).
- `07_prototipo_dify/armar_manifiesto.py`: cruza la DB de los 575 INCLUIR con `03_medicion_pesos/datos/pesos_archivos.csv` (que ya trae URL de descarga, tamaño y md5) y arma `datos/manifiesto_descarga.csv`: 598 archivos de 568 ítems, ~2,57 GB. Nombre destino "Título (año).pdf"; varios PDF por ítem → " - parte N"; choques entre ítems → " [unal-ID]".
- Quedan fuera 7 ítems: 4 restringidos (401 en la medición del 5-oct: 77684, 77719, 77889, 80285), 2 solo EPUB (77814, 81737) y 1 sin archivo (79199). Se incluyen 2 con extensión rara (53991, 79948); se confirman por la cabecera `%PDF`.
- `07_prototipo_dify/descargar_pdfs.py` (corre en el Nodo 10, dentro de tmux): descarga a `.part`, verifica `%PDF`, tamaño y md5, y recién ahí renombra. Reanudable; registra fallos en `resultados_descarga.csv`. Opciones `--prueba`, `--limite`, `--hilos`.
- Decisión: los PDFs viven solo en el Nodo 10, fuera de lo que se sincroniza (`.stignore` del Nodo 10).

## 21 nov 2026 — Dify en el Nodo 10, base de conocimiento y primeras pruebas

- Dify 1.16.1 en el Nodo 10 (`~/dify`), conectado a Ollama (gemma4:31b-it-qat y bge-m3) con `host.docker.internal` (override `extra_hosts` para `api` y `plugin_daemon`; Ollama escucha en `0.0.0.0`). Plugin de Ollama instalado desde archivo `.difypkg` (el Marketplace no respondía). Límites de subida: `UPLOAD_FILE_SIZE_LIMIT=200` y `NGINX_CLIENT_MAX_BODY_SIZE=250M` (22 PDFs pasaban de 15 MB; el mayor, 148 MB).
- `07_prototipo_dify/subir_a_dify.py`: crea (o reutiliza) la base "Prototipo paz INCLUIR 2011-2021" por la API de conocimiento y sube los 598 PDFs con máximo 6 indexándose a la vez. Reanudable (`estado_subida.csv`). Opciones `--prueba`, `--limite`, `--cola`, `--solo-estado`, `--reintentar`.
  - Config: búsqueda **híbrida 0.7 vectorial / 0.3 palabras clave**, sin reranker, Top K 6, fragmentos de 2048 con solapamiento 256, bge-m3.
  - Metadata por documento (13 campos, desde la DB): título, autor, director, año, tipo, nivel, sede, facultad, colección, dewey, temas, link e id del repositorio. Grupo y línea de investigación quedaron fuera por datos incompletos.
  - Algunos documentos fallaron al indexar por agotamiento del pool de conexiones de Dify mientras se usaba el chat al mismo tiempo. Se reintentan con `--reintentar`. Regla: no usar el chat mientras se indexa.
- Dos apps Chatbot sobre la misma base: concisa y analítica (prompts en `07_prototipo_dify/prompts_apps_dify.md`), gemma4:31b con razonamiento encendido.
  - El filtrado automático por metadata dejaba el contexto vacío en el link público: queda desactivado. Filtros elegidos por el usuario (botones) = idea a futuro con un Chatflow.
  - Primera prueba: respondió solo con el contexto y citó bien, pero tardó ~100 s (≈70 s razonando). Los fragmentos traen enlaces de imágenes del PDF que ensucian el texto.
- `07_prototipo_dify/probar_apps.py`: batería de 12 preguntas contra las dos apps por API, una a la vez; guarda respuesta, razonamiento, tiempos y fragmentos recuperados en `datos/pruebas_apps_<etiqueta>.jsonl` y `.csv`, para comparar con y sin razonamiento.
- Pendiente: correr la batería (con y sin razonamiento), confirmar los 598 documentos disponibles, ngrok en el Nodo 10 y compartir con la coordinación.

## 24 nov 2026 — Reunión con la coordinación, ampliación del corpus y plan para la demo

- Reunión (Jairo, Natalia, Daniela): el corpus actual (575 documentos) se queda corto; la versión concisa no convenció (se usa la analítica); cuando no hay respuesta igual se mostraban los 6 fragmentos abajo (confunde); falta que el chat conozca título, autor, año y link de sus fuentes; se quiere UI propia y preguntas sugeridas. Prueba el jueves, presentación a la Vicerrectoría el viernes.
- Pregunta de Jairo ("los puntos de... con un punto de género"): son los 14 principios de la Reforma Rural Integral (punto 1 del Acuerdo). El chat no supo porque el Acuerdo no está en el corpus → idea de una segunda base "Marco normativo" (por validar con la coordinación).
- `07_prototipo_dify/chatflow_v1_guia.md` + `nodos_codigo_chatflow.py`: Chatflow que numera las fuentes con sus metadatos, deja que el modelo cite [n] y arma la lista de fuentes solo con lo citado (si no cita, no hay lista). Citas automáticas de Dify apagadas. Filtros de año/tipo en modo Manual.
- `08_ampliacion_memoria_participacion/` (correo de Natalia del 23-nov): categorías Memoria histórica/colectiva y Participación política, 2011-2021.
  - `prompt_clasificacion.py` (mem-pol-v1-2026-11-24): misma estructura que el v1 de reforma agraria (alcance, NO ENTRA, decide el foco, ante la duda POSIBLE, evidencia literal, red de términos poco ambiguos). Se usa con una copia de `06_clasificacion_ia/clasificar_ia.py` en la misma carpeta.
  - `armar_entrada_ampliacion.py`: el filtro Dewey NO aplica (se armó para tierras). Entra todo el repositorio 2011-2021 que es texto: **21.280** (8.837 pasan Dewey, van primero; 12.443 resto). Las bases de Natalia van aparte (`entrada_bases.csv`, 1.027 que no están en el repositorio; 606 sin enlace, 226 de tipo no académico, 10 posibles duplicados) y son opcionales.
  - `armar_excel_ampliacion.py`: Excel de revisión con columna Fuente.
- `09_ui_propia/PROMPT_CLAUDE_CODE.md`: especificación de la UI propia sobre la API de Dify (plantilla MIT `webapp-conversation`), para tenerla antes de la reunión del jueves.
- Ajuste (24-nov noche): no se reclasifican los INCLUIR/POSIBLE de reforma agraria (1.145 en 2011-2021, ya van al corpus) y se priorizan las facultades de sociales, humanas y artes (pedido de Natalia). `entrada_repo.csv` = 20.135: 7.905 sociales/humanas/artes (~6,6 h), 3.206 otras que pasan Dewey (~2,7 h), 9.024 resto (~7,5 h). De las bases, `entrada_bases_con_enlace.csv` = 424 con enlace (118 de revistas.unal); se clasifican de últimas.
- Chatflow v1 como DSL importable (`07_prototipo_dify/generar_dsl_chatflow.py` → `chatflow_paz_v1.yml`, formato de Dify 1.16 versión 0.7.0). Las preguntas de seguimiento las escribe el modelo al final ("SUGERENCIAS:") sobre lo que los documentos sí responden; el Code 2 las deja en `<!--sugerencias:[...]-->` para la UI propia. Sin filtros en v1.
- Nombres de las bases según Natalia: **Red Paz** (= "Base final 2010-2021"), **Legado 1** (Legado de octubre, 377 filas) y **Legado 2** (base de William Mancera, 9-nov).
- Pendiente para la DB final unida: columna con la fuente de cada documento (Repositorio UNAL / Red Paz / Legado 1 / Legado 2). No cambia la corrida del Nodo 10: se arma con los resultados.
- Bases de Natalia (25-nov, con Natalia): no se descartan las que no tienen enlace (muchas sí tienen documento aunque el link no esté en la base). Se clasifican con lo que haya (título, síntesis/resumen, temas, eje temático) usando `--min-resumen 0`. Corridas separadas: `entrada_repo.csv` (prioridad, para el viernes) y `entrada_bases.csv` (Red Paz + Legado 1 + Legado 2 ya unidas y sin repetidos, solo 2011-2021; para después).
- Corridas en el Nodo 10 (desde `08_ampliacion_memoria_participacion/datos`): repositorio → `mempol_repo_g31.jsonl` (~17 h, paralelo 2, ctx 8k); bases → `mempol_bases_g31.jsonl` (`--min-resumen 0`, ~1 h). "g31" = gemma4:31b.
- Siguientes pasos: importar y probar `chatflow_paz_v1.yml`; UI propia con Claude Code (`09_ui_propia/`) lista antes de la reunión del jueves; Excel de la ampliación; DB final con columna de fuente; base "Marco normativo"; Aluna; skill de paz (al final). Paralelo 1 / ctx 16k para la demo solo después de que termine la clasificación.

## 24 nov 2026 (noche) — Prompt de la UI propia v2

- `09_ui_propia/PROMPT_CLAUDE_CODE.md` actualizado: identidad visual con colores de la UNAL (fondo blanco; franja verde #5F7E24 como en aluna.unal.edu.co; verde #466B3F y #94B43B, grises y rojo solo en detalles; paleta institucional 2016), logo en insignia circular arriba a la izquierda (`09_ui_propia/assets/logo-unal.png`, provisional hasta recibir el oficial de Unimedios), título central "Título por definir", frase breve y general, tipografía Ancízar con fallback, y modo demo (`DEMO_MODE`) para ver la UI sin API key de Dify.

## 25 nov 2026 — UI propia construida, Chatflow importado y UI conectada a Dify

- `09_ui_propia/`: app Next.js (hecha con Claude Code) sobre la API de Dify. Rutas del servidor `/api/*` reenvían a Dify (la API key nunca llega al navegador), streaming, citas [n] con tooltip, tarjetas de fuentes, preguntas sugeridas (de `/parameters` y del comentario `<!--sugerencias:[...]-->`), historial, aviso al pie, errores amables y modo demo (`DEMO_MODE=true`). Identidad UNAL: fondo blanco, franja verde `#5F7E24` como en aluna.unal.edu.co, logo provisional en insignia circular (`assets/logo-unal.png`, a reemplazar por el oficial de Unimedios), título "Título por definir". Textos y logo en `lib/config.ts`; colores en `app/globals.css`. Dockerfile + `docker-compose.yml` para el Nodo 10 (puerto 3000, `host.docker.internal`). `tsc` sin errores; probada en modo demo.
- `07_prototipo_dify/chatflow_paz_v1.yml` importado en Dify y probado en la vista previa (respuesta con citas y lista de fuentes con link). Se eligió la base "Prototipo paz INCLUIR 2011-2021" en el nodo de búsqueda. Solo el nodo "Redactar respuesta" usa IA; el contexto, la lista de fuentes y las sugerencias los arman los dos nodos Code (scripts). Al modelo solo le llega `[n] Título — autor, año, tipo` + fragmentos (no link, Dewey, id ni score). Pendiente a futuro: agregar director/facultad al encabezado para preguntas de metadatos; renumerar las fuentes en orden de cita.
- Dify del Nodo 10: el editor se quedaba en "Sincronizando datos" porque la colaboración en tiempo real usa un websocket a `NEXT_PUBLIC_SOCKET_URL` (por defecto `ws://localhost`, que desde la laptop apunta a la laptop). Se puso `NEXT_PUBLIC_SOCKET_URL=ws://100.103.228.104` y luego `ENABLE_COLLABORATION_MODE=false` en `~/dify/docker/.env` (se trabaja solo). Lección: tras recrear contenedores con `docker compose up -d` hay que hacer `docker compose restart nginx` (si no, 502) y volver a iniciar sesión en Dify.
- Estado de la clasificación de la ampliación (25-nov 10:10): 88,6 % (17.839/20.135), INCLUIR 548 · POSIBLE 890 · EXCLUIR 16.060 · REVISAR 341; termina hacia las 12:10.
- Siguiente: ngrok al puerto 3000 del Nodo 10 con la UI en Docker (la política de ngrok de la carpeta 07 bloquea `/` y no sirve para la UI), Excel de la ampliación, base "Marco normativo".

## 25 nov 2026 (mediodía) — UI en Docker, ngrok al 3000 y siguientes pasos

- La UI propia (09_ui_propia) quedó corriendo en Docker en el Nodo 10 (puerto 3000, contenedor `unal-paz-ui`, `host.docker.internal` hacia Dify). ngrok pasó al puerto 3000 con el mismo dominio fijo y sin policy (la anterior bloqueaba "/"). Probado desde el celular con datos móviles: funciona.
- Dify: colaboración desactivada (`ENABLE_COLLABORATION_MODE=false`). Tras recrear api/web: `docker compose restart nginx` y volver a iniciar sesión.
- Clasificación de la ampliación (Memoria histórica + Participación política, 2011-2021): 18.729/20.135 a las 10:57; INCLUIR 548 · POSIBLE 896 · EXCLUIR 16.940 · REVISAR 345. Termina ~12:10.
- Marco normativo: segunda base de conocimiento (normas, tipo "Norma") con segundo nodo de recuperación en el chatflow; lista propuesta por validar con la coordinación.
- Pendiente: Excel de la ampliación, bases de Natalia, paralelo 1 / ctx 16k para la demo, `.stignore` con node_modules y .next, logo oficial (Unimedios), título final.

## 25 nov 2026 (tarde) — Clasificación de la ampliación terminada y Excel de revisión

- Corrida del repositorio terminada (12:11): 20.135/20.135 con gemma4:31b, sin razonamiento, paralelo 2, contexto 8k (`mempol_repo_g31.jsonl`). Resultado: **INCLUIR 548 · POSIBLE 904 · EXCLUIR 18.337 · REVISAR 346** (REVISAR = sin resumen o muy corto; no pasa por el modelo).
  - Banderas: 346 sin resumen, 122 con cita de evidencia que no aparece literal en el resumen, 19 subidos de EXCLUIR a POSIBLE por la red de términos.
  - Categorías (INCLUIR + POSIBLE): Memoria histórica y colectiva 494, Participación política 964, las dos 180. Hay 174 POSIBLE sin categoría marcada.
  - Revisión rápida de una muestra: los INCLUIR se ven bien; los POSIBLE traen algo de ruido (gobierno corporativo, política internacional sin Colombia), como se esperaba con "ante la duda POSIBLE"; los EXCLUIR revisados son técnicos, médicos o empresariales.
- `datos/Revision_ampliacion_memoria_participacion.xlsx` generado con `armar_excel_ampliacion.py` (hojas Resumen, Cómo leer, Para revisar con 19.789 filas ordenadas INCLUIR → POSIBLE → EXCLUIR, y REVISAR sin resumen). La columna Fuente marca también los documentos del repositorio que ya estaban en Red Paz / Legado 1 / Legado 2.
- `.stignore` de la laptop: se agregaron `node_modules` y `.next` (no se sincronizan ~670 MB de la UI; se reconstruyen con `npm install` / Docker). Falta hacerlo en la torre y en el Nodo 10 (el `.stignore` no se sincroniza).
- Siguiente: clasificar las bases de Natalia (`entrada_bases.csv`, 1.036, `--min-resumen 0`); después reiniciar Ollama con paralelo 1 / ctx 16k para la demo.

## 26 nov 2026 — Bases de Natalia con los sin año y Excel de revisión en el formato de reforma agraria

- Corrida de las bases (`mempol_bases_g31.jsonl`): se cortó en 953/1.036 el 25-nov a las 15:56 (reinicio de Ollama). Hasta ahí: INCLUIR 505 · POSIBLE 400 · EXCLUIR 48.
- `armar_entrada_ampliacion.py`: los documentos **sin año** de las bases ya no se descartan; entran marcados "Sin año" en Observaciones y se procesan al final, para que un sin año no "tape" a su gemelo con año en la deduplicación. `entrada_bases.csv` pasa de 1.036 a **1.178** (+142; 111 son de tipo "Asignatura"). `entrada_repo.csv` quedó idéntico y los ID de lo ya clasificado no cambian. Quedan 225 por clasificar (83 que faltaban + 142 sin año); se retoma con el mismo comando.
- `armar_excel_ampliacion.py` reescrito con el formato del Excel de reforma agraria (`Revision_clasificacion_IA_V_2.0.xlsx`): hojas Cómo leer, Resumen (tablas con fórmulas), **Repositorio UNAL** y **Bases de Natalia** (mismas columnas; se separan por fuente porque todo es 2011-2021) y REVISAR. Arial 10, lista desplegable en "Decisión revisión", Link penúltimo y Resumen al final. Columnas nuevas frente al de reforma agraria: Memoria histórica, Participación política (en vez de dimensión agraria/ejes/técnico), Fuente, Autor, Año y Observaciones. Recibe las dos clasificaciones a la vez (`--repo` y `--bases`) y avisa si faltan documentos.

## 26 nov 2026 (mañana) — Apagón, BIOS y servicios que arrancan solos

- El 25-nov en la tarde se fue la luz en la oficina: el Nodo 10 quedó apagado (la corrida de las bases se cortó en 953/1.036). Jairo lo prendió el 26-nov.
- BIOS (ASUS, *Advanced → APM Configuration*): **Restore AC Power Loss = Power On** (ErP Ready sigue en Disabled). Si se va la luz, el PC prende solo al volver.
- Servicios systemd nuevos en el Nodo 10 (antes corrían en tmux y se caían con cualquier reinicio):
  - `proxy-nothink.service`: `/usr/bin/python3 .../04_prueba_local_comision_verdad/proxy_nothink.py` (puerto 11435, el que usa Dify para gemma4 sin thinking).
  - `ngrok-ui.service`: `/usr/local/bin/ngrok http 3000 --url https://sequester-composite-pretender.ngrok-free.dev --log=stdout` (UI propia).
  - Ambos con `User=paz_unal`, `Restart=always` y `enable`. Logs: `journalctl -u proxy-nothink` / `journalctl -u ngrok-ui`. Probado: el proxy responde `/api/tags` y el link público da 200.
- Arrancan solos al prender: sshd, tailscaled, ollama, docker (Dify y la UI, `restart: unless-stopped`), syncthing, proxy-nothink, ngrok-ui y el aviso de healthchecks. A mano (tmux): las clasificaciones, descargas y subidas.
- Lección: no pegar `sudo -v` junto con más líneas; el pegado se toma como contraseña y faillock bloquea sudo ~10 min (un reinicio lo limpia).
- Ampliación al chat (preparado, `bc55213`): `08_ampliacion_memoria_participacion/armar_db_ampliacion.py` → `DB_ampliacion_INCLUIR_2011-2021.xlsx` (548); `armar_manifiesto.py --db ... --salida ... --api` consulta la API para los 92 items que no se midieron el 5-oct (no pasaban el filtro Dewey); `subir_a_dify.py` acepta `--db --manifiesto --pdfs --estado --nombre-base --descripcion`. La ampliación va en una base aparte ("Memoria y participación 2011-2021") para poder quitarla si empeora las respuestas. Natalia aprobó que los INCLUIR entren directo (26-nov).

## 26 nov 2026 (mediodía) — Bases de Natalia con tres temas (Tierras + Memoria + Participación)

- Corrección: la corrida mem-pol de las bases sí terminó el 25-nov a las 16:01 (1.036/1.036: INCLUIR 536 · POSIBLE 441 · EXCLUIR 59), antes del apagón; lo de "953" era una copia a medio sincronizar.
- Las bases nunca se habían evaluado para Tierras. Decisión: reclasificar los 1.178 de las bases con un prompt de **tres categorías**, cada una con su dimensión central/secundaria/contexto/ninguna.
- `10_bases_natalia_tres_temas/`: `prompt_clasificacion.py` (`tres-temas-v1-2026-11-26`: une el v1 agrario y el mem-pol-v1 sin cambiar sus criterios; campos `dimension_tierras`, `dimension_memoria`, `dimension_participacion`, `tecnico_agronomico`; red de términos = unión de las dos), copia de `clasificar_ia.py` y `evaluar_tierras.py` (evalúa solo Tierras contra la muestra de Natalia: central → INCLUIR, secundaria/contexto → POSIBLE).
- `08_ampliacion_memoria_participacion/armar_excel_ampliacion.py`: `--repo` y `--bases` opcionales (se puede armar con una sola fuente); si la clasificación trae `dimension_tierras`, agrega la columna Tierras y sus tablas; secciones numeradas solas; hoja REVISAR solo si hay.
- La prueba con el equipo pasó al viernes 27-nov; la presentación a la Vicerrectoría, a la semana siguiente.
- Validación del prompt de tres temas en la muestra EVALUACIÓN (200), solo Tierras (`evaluar_tierras.py`): 14/15 positivos de Natalia detectados (perdido N°236, el mismo de siempre), 10 de 185 de más (el v1 agrario daba 12), acierto binario 94,5 %. Juntar los tres temas no dañó Tierras. 7,1 s/doc mediana (3,7 s/doc efectivo con paralelo 2).
- Lanzada la corrida de las bases (26-nov ~12:20, Nodo 10, tmux): `10_bases_natalia_tres_temas/datos/tres_bases_g31.jsonl` (1.178, `--min-resumen 0`, paralelo 2, ctx 8k; ~1 h 15). Al terminar: `armar_excel_ampliacion.py --bases ... tres_bases_g31.jsonl --salida Revision_bases_Natalia_tres_temas.xlsx`.

## 26 nov 2026 (tarde) — Bases externas, ampliación en la misma base y prompt con alcance ampliado

- Clasificación de las bases externas (Red Paz, Legado 1, Legado 2) con el prompt de tres temas terminada: 1.178 documentos en 1 h 12 min (3,7 s/doc). INCLUIR 707 · POSIBLE 424 · EXCLUIR 47 · REVISAR 0. Excel `Revision_bases_externas_tres_temas.xlsx` (hojas Cómo leer, Resumen y Bases externas). En la documentación y los Excels ya no se usa el nombre de una persona: se dice "bases externas".
- Ampliación al chat: manifiesto de 593 filas (589 PDFs de 544 ítems; 4 ítems sin PDF: 78243 y 68853, y 79046 y 79482 por `bundles_401`, acceso restringido). Descarga: 587 de 589 (errores `no_es_pdf` en 63138, parte 3, y en 12257, que queda sin documento).
- Decisión: los 548 INCLUIR de la ampliación van en la MISMA base de Dify del prototipo (no en una base aparte). Quitarlos por API es fácil porque `estado_subida_ampliacion.csv` guarda el `document_id` de cada PDF. Solo "Marco normativo" irá en una base separada. Se sube con `subir_a_dify.py --estado ... --nombre-base "Prototipo paz INCLUIR 2011-2021"`; la prueba de 3 PDFs dejó la base en 601 documentos con los 13 campos de metadata. Total esperado al terminar: 1.185.
- Prompt del chatflow: el alcance pasa de "cuestión agraria, tierra y paz" a tierra, memoria histórica y colectiva, participación política y paz (`generar_dsl_chatflow.py`, guía y `chatflow_paz_v1.yml` regenerado; el saludo inicial también). Pendiente pegar el prompt nuevo en el nodo del LLM en Dify.
- Filtros por metadatos: la UI propia ya los lee de `user_input_form`; falta un Chatflow v2 con variables de inicio y recuperación en modo Manual.

## 28 nov 2026 — Base completa (1.185) y reclasificación de los POSIBLE con texto del PDF

- Subida de la ampliación cerrada: la base "Prototipo paz INCLUIR 2011-2021" quedó con 1.185 documentos (598 agrarios + 587 PDFs de la ampliación). El 87957 fallaba con `400 invalid_param` porque pesaba 207 MB (límite `UPLOAD_FILE_SIZE_LIMIT=200`): se comprimió con ghostscript (`-dPDFSETTINGS=/ebook`, original en `~/pdfs_originales`) y subió. 12257 y 63138 parte 3 no tienen PDF.
- Prompt con alcance ampliado pegado en Dify (2.ª frase de la caja SYSTEM de "Redactar respuesta" + mensaje de apertura). Las preguntas de apertura las definen Natalia y Daniela.
- Ollama del Nodo 10 en paralelo 1 y contexto 16k.
- Muestra de POSIBLE devuelta: 206 de 250. Natalia (N° 1-76) incluyó el 25 % y miró casi solo participación política; Daniela (resto) incluyó ~60 % con un criterio amplio de memoria. Criterio acordado: el de Natalia como base y el de Daniela solo para dar variedad en la duda; las palabras del correo de Natalia son temas; memoria cultural sola no entra; patrimonio e identidad colectiva cuentan si son de una comunidad o territorio; género entra.
- Nueva carpeta `11_posibles_texto/`: `extraer_texto.py` saca de cada PDF índice, introducción y conclusiones (~10.000 caracteres) y `clasificar_texto.py` se los pasa a gemma junto con título y resumen. Los 904 POSIBLE de memoria/participación se evalúan solo por esos dos temas (tierras ya estaba descartada para ellos); los 570 POSIBLE agrarios 2011-2021, con los tres temas. `armar_db_ampliacion.py` y `07_prototipo_dify/armar_db.py` aceptan un 4.º argumento con la decisión (POSIBLE).
- Prompt en dos pasos en una sola llamada: paso 1 con el criterio de Natalia (INCLUIR si hay relación directa o indirecta clara que aporte; EXCLUIR si no hay ninguna); paso 2 solo para los POSIBLE, puntaje de utilidad 1-5 con casos cerrados (participación y tierras estrictos; lo jurídico/normativo, máximo 3) y entra con 4 o más. Con un sí/no en el paso 2 pasaban 50 de 51 POSIBLE; con el puntaje, 9-21.
- Validación con la muestra (mempol-texto-v5): AJUSTE final 38 % INCLUIR (Natalia vs paso 1 58 %, Daniela vs final 67 %); EVALUACIÓN final 44 % vs 49 % de ellas (Natalia 56 %, Daniela 64 %; 60 % de lo que incluye la IA lo incluyeron ellas). AJUSTE ≈ EVALUACIÓN: sin sobreajuste. Tierras: verificación con los 23 de la muestra de 300 de Natalia que quedaron POSIBLE.
- Lanzada la corrida completa (noche del 28): `datos/mempol_texto_todos.jsonl` (904) y `datos/tres_temas_todos.jsonl` (570). En los 206 revisados manda la decisión de ellas.

## 29 nov 2026 — Resultados de la corrida de POSIBLE con texto y lista final

- Corrida completa terminada (05:06; ~4,1 h): 904 de memoria/participación y 570 agrarios, sin errores ni repetidos. IA: memoria/participación 321 INCLUIR (235 paso 1 + 86 paso 2), agrarios 181 (166 + 15). Todo INCLUIR tiene al menos una cita verificada; 44 se decidieron solo con título y resumen (PDF escaneado o sin texto).
- En los 206 revisados a mano manda la decisión de Natalia/Daniela (97 INCLUIR, 109 EXCLUIR). Coincidencia de la IA con ellas: 60 % (AJUSTE 59 %, EVALUACIÓN 61 %).
- `11_posibles_texto/armar_final_posibles.py`: arma `datos/lista_final_posibles.csv` (los 1.474, con quién decide) y filtra las DB y manifiestos de POSIBLE a los que entran (`--umbral` para el paso 2, `--solo-conteo`). Entran 336 de memoria/participación y 181 agrarios = 517 (591 PDFs; 78423 y 78868 sin PDF, así que suben 515). Salidas: `DB_ampliacion_POSIBLE_FINAL_2011-2021.xlsx` + `manifiesto_posibles_final.csv` (08) y `DB_agrario_POSIBLE_FINAL_2011-2021.xlsx` + `manifiesto_agrario_posibles_final.csv` (07). Sin choques de nombre con los 1.185 de la base.
- `11_posibles_texto/armar_excel_posibles.py`: Excel para Natalia/Daniela `datos/Revision_POSIBLE_con_texto_IA.xlsx` (Cómo leer, Resumen, hojas Memoria y participación y Tierras). Versión sencilla: solo decisión final y quién decide (esta solo en Memoria y participación); sin columnas ni tablas de los pasos ni de coincidencia con la revisión a mano (los pasos quedan en `lista_final_posibles.csv` y en los .jsonl, y en "Cómo se hizo").

## 29 nov 2026 (tarde y noche) — Subida de los POSIBLE, sede corregida, Chatflow v2 con filtros y UI v2

- Subida a la misma base de Dify: 359 de memoria/participación + 225 agrarios. Errores: 2 por QueuePool (reintentados con `--reintentar`), 87959 de más de 250 MB (comprimido con ghostscript `/ebook`, original en `~/pdfs_originales`, y resubido) y 62173 sin archivo (no era PDF). La base quedó con unos 1.771 documentos (PDFs). A media subida el Nodo 10 perdió la red unos minutos (no se reinició; tmux siguió vivo).
- Sede corregida: en el reporte de DSpace la columna Sede trae colecciones en el 20,7 % ("Proyectos Temáticos", "Tesis y Disertaciones", "General"…) y la sede real queda en Facultad, Institución o Programa. `subir_a_dify.py` tiene `sede_normalizada()` (Bogotá, Medellín, Manizales, Palmira, La Paz, "Presencia Nacional - Amazonía/Caribe/Orinoquía/Tumaco", "Nivel nacional") y `07_prototipo_dify/actualizar_sede.py` corrigió por API (actualización parcial, solo "sede") los 1.771 documentos ya subidos, cruzados por nombre de archivo. Corpus: Bogotá 66,4 %, Medellín 12,3 %, Nivel nacional 11,6 %, Manizales 5,4 %, Amazonía 1,6 %, Palmira 1,6 %, Caribe 0,7 %, Orinoquía 0,3 %; sin La Paz ni Tumaco.
- Tipo (1.640 ítems): maestría 70,6 %, doctorado 8,1 %, libros y capítulos 6,5 %, artículos 4,9 %, pregrado 1,1 %, otros 8,8 % (sin opción propia en el filtro; solo con "Todos").
- Chatflow v2 (app nueva; la v1 queda igual): `07_prototipo_dify/nodos_codigo_chatflow_v2.py` + `generar_dsl_chatflow_v2.py` → `chatflow_paz_v2.yml`.
  - Inicio con 4 listas opcionales (desde/hasta el año, incluidos; tipo; sede). Code "Preparar filtros" (años por defecto 2011-2021, los voltea si vienen al revés, opción → texto que "contiene"). IF/ELSE con 4 ramas (tipo y sede / solo tipo / solo sede / ninguno) → 4 nodos de búsqueda con filtrado manual de metadatos (`anio ≥/≤` con variables, `tipo` y `sede` contiene) → agregador → Code "Armar contexto" (agrupa por ítem del repositorio: un libro en varios PDF es una sola fuente) → IF/ELSE "¿Sin documentos?" (respuesta fija sin LLM, dice qué filtros) → LLM → Code "Agregar fuentes".
  - El prompt recibe los filtros elegidos. Regla 8 nueva: sugerencias para profundizar pero ancladas a su documento (autor, caso o lugar), para que la búsqueda siguiente vuelva a encontrarlo; sin números [n] (el Code los quita igual) y sin sugerencias cuando no citó nada.
  - Lecciones de Dify: el id de la base viaja CIFRADO con la llave de la instancia (se sacó de un DSL exportado: `DATASET_ID_CIFRADO`) y cada condición necesita su `metadata_id` (`GET /datasets/{id}/metadata`); sin eso las condiciones se borran al importar. Con `"default": ""` en las listas, la vista previa falla ("must be one of"). Bug conocido de filtros con variables en 1.13.0, arreglado desde 1.13.3 (tenemos 1.16.1).
  - Batería de 8 pruebas en la app publicada (API web con `X-App-Passport`): rama correcta en todas, años y sedes respetados, combinación vacía con respuesta fija, 9-26 s por respuesta. Pendiente: preguntas fuera de tema (p. ej. una receta) se responden si algún documento las menciona; se dejó así.
- UI: filtros nuevos (`09_ui_propia/components/Filters.tsx`): se eligen en la bienvenida ("¿Dónde buscar?", menús propios, Periodo con "Solo ese año"); en la conversación quedan como chips fijos con "Cambiar filtros" (conversación nueva con esos filtros) y la nota de que aplican a toda la conversación. "Nueva conversación" los deja en blanco; al abrir una conversación vieja se ven sus filtros (la ruta /api/conversations devuelve los `inputs`). Si la última respuesta no trae sugerencias, se muestran las anteriores.
- Dos links para comparar mañana: v1 = contenedor `unal-paz-ui` (puerto 3000, ngrok fijo); v2 = `09_ui_propia/docker-compose.v2.yml` (contenedor `unal-paz-ui-v2`, puerto 3001, clave en `.env.v2.local`) con túnel rápido de Cloudflare (`cloudflared tunnel --url http://localhost:3001` en tmux `tunel-v2`; el link cambia si se reinicia).
- Pendiente: base de contexto (documentos del correo del 25-nov) para la reunión del 30-nov; reescribir la pregunta con el historial; numerar las fuentes en orden de cita; probar el operador "en" de Dify (checklists y "Otros").

## 29-30 nov 2026 (noche) — Base de contexto "Contexto paz" en el Chatflow v2

- Documentos: los 18 del correo "Documentos de contexto IA" (25-nov): Acuerdo Final, Plan Marco, La implementación territorial (CEPDIPO 2021), Negociando desde los márgenes / Mujeres en procesos de paz (Dejusticia 2017), La paz ambiental (Dejusticia 2017), No matarás (CEV 2022), El acuerdo de paz entre la perfidia y la potencia transformadora (CEPDIPO/CLACSO 2019), Rutas y retos (Centro de Pensamiento UNAL 2018), La guerra inscrita en el cuerpo (CNMH 2017), Basta ya (GMH 2013) y Tomos 1-6, 8 y 9 de la Biblioteca del Proceso de Paz (OACP 2018; el Tomo 6 sí abre). Todos con texto (sin escaneados), ~6.000 páginas. Los bajó Dani a mano (Gmail no deja adjuntos > 12 MB y los de Drive son solo para el dominio unal) a `12_base_contexto/documentos/` (Syncthing → Nodo 10). Rutas y retos venía duplicado (`_duplicados/`). Links vacíos por ahora: se revisa con Natalia/Daniela si son públicos.
- `12_base_contexto/subir_contexto.py` (reusa `subir_a_dify.py`) + `manifiesto_contexto.csv` (título, entidad autora, año, colección, prioridad 1-3). Base "Contexto paz" (id c6c35c7a-2524-4568-985e-ff72be371b49), misma configuración que el repositorio. Indexado rapidísimo: prioridad 1 en 2 min, el resto en 3,8 min.
- Chatflow v2: nodo "Buscar contexto general" en paralelo desde "Preparar filtros" (sin filtros, Top K 4 para la demo, umbral nativo 0,55); Code 1 arma [A]-[D] aparte de [1]-[6] (salida `contexto_ref`); prompt con regla 9 (el contexto define conceptos y marco, la evidencia principal es UNAL, nunca presentarlo como del repositorio) y bloque "CONTEXTO GENERAL"; Code 2 lista solo lo citado: "Fuentes" (UNAL) y "Documentos de referencia (contexto general, no hacen parte del repositorio UNAL)". Se cambió "no son producción de la UNAL" porque Rutas y retos SÍ es de la UNAL.
- Importado encima de la app v2 (misma clave y link). Ojo: al importar encima, Dify NO aplicó las Características (bienvenida y preguntas de apertura): se pusieron a mano. Top K 4 y umbral 0,55 se editaron en la UI y quedaron iguales en el generador.
- Calibración (`calibrar_umbral.py`, corre en el Nodo 10 con `--api http://localhost/v1`; desde la sesión de Claude la IP de Tailscale está bloqueada): mejor puntaje de contexto en 6 preguntas SI 0,576-0,706 y en 5 NO 0,377-0,547 → umbral 0,55 (con umbral apagado gemma no citó contexto en ninguna NO, así que un fragmento colado hace poco daño). `--demo` con 6 candidatas: PDET, mujeres en el Acuerdo y causas según la CEV citan bien [A]/[B] + UNAL; RRI trajo el Acuerdo (0,69) pero gemma le atribuyó los principios a una tesis; paz ambiental no pasó el umbral (el documento de Dejusticia queda < 0,55); La Habana/víctimas trajo tomos y no los citó.
- UI (solo se reconstruyó la v2): `parse.ts` lee también "Documentos de referencia" y citas con letra (también grupos mixtos `[2, 4, B]`, que antes quedaban como texto); citas [A] en gris con tooltip y hover; tarjetas aparte bajo "Fuentes" con la nota "Contexto general: no hacen parte del repositorio de la UNAL" (sin botón mientras no haya link). Code 2: máximo 3 autores por fuente ("y otros"). Preguntas de apertura propuestas para la demo (las finales las definen Natalia/Daniela): PDET y participación política de las mujeres en el Acuerdo.
- Pendiente: que una pregunta solo de contexto no cargue el corpus (hoy siempre llegan los 6 del repositorio); revisar umbral/Top K con más preguntas; links públicos de los documentos; autores larguísimos en fuentes (p. ej. Semillero 2014 con ~40 autores: truncar con "y otros").

## 30 nov 2026 (mediodía) — Bases externas: solo documentos, POSIBLE decididos y descarga

- Contexto: punto "ampliar corpus con las 3 bases externas" de la reunión del 30-nov. Partimos del Excel de la clasificación con IA (`10_bases_natalia_tres_temas/datos/Revision_bases_externas_tres_temas.xlsx`, 1.178: INCLUIR 707 · POSIBLE 424 · EXCLUIR 47).
- `armar_manifiesto_bases.py`: recupera el Tipo original de cada base (`entrada_bases.csv`) y saca lo que no es documento (Natalia/Daniela pidieron quitar proyectos, iniciativas, seminarios, capacitaciones…): los 347 ya marcados "Tipo no académico" + proyectos, diplomados, educación continua, contratos, convenios, cursos, observatorios, pasantías, conversatorios, centros de pensamiento y similares. Dudas (decididas con Dani): quedan los proyectos cuyo link es un PDF, las ponencias, los semilleros con link y 7 sueltos que parecen documento. Resultado: SALE 769, QUEDA 409.
- POSIBLE: los decidió Claude a mano con los tres temas (tierras, memoria, participación como tema central o parte sustantiva): 25 a INCLUIR, el resto a EXCLUIR. Ocho de los 25 son discutibles (justicia transicional: 790, 852, 865, 870, 913; implementación territorial: 767, 787, 881); Dani decidió dejarlos. 1113 y 1114 (Acción sin daño) salen del corpus pero sirven para la skill de Jairo. 958 (Rutas y retos) ya está en la base de contexto y 962 en el repo: quedan para el cruce de duplicados.
- Entran 345. Vía: revistas.unal (OJS 3.4, no DSpace) 93, repo UNAL 6, cruce por título con el reporte de DSpace 7 (pocos: casi todo Red Paz no está en el repo), PDF directo 56, a mano con link 100, a mano sin link 83.
- `descargar_bases_externas.py` (Nodo 10, `~/pdfs_bases_externas/NNNN.pdf`, N.º del Excel): OJS por la meta `citation_pdf_url` cambiando view → download; repo por la API (bundle ORIGINAL); PDF directo tal cual; solo guarda si empieza por %PDF. 152 de 162 OK; 10 errores (403, SSL de fadmon, no_es_pdf, "derecho.Bogotá" con tilde en el link).
- `armar_excel_manual_bases.py` → `datos/Descarga_manual_bases_externas.xlsx` para Natalia/Daniela con lo que falta: hoja "Con link" con 110 (100 + 10 fallidos, 3 links corregidos), con "¿Lo conseguí?" (pedirles guardar cada PDF como NNNN.pdf). Hoja "Sin link" con los 83 sin enlace (sin hoja de instrucciones: Dani les explica). Después: cruce de duplicados con el corpus y subida a Dify.

## 30 nov - 1 dic 2026 — Feedback de Natalia/Daniela y rediseño de la UI v2

- Feedback (30-nov): "Periodo de publicación"; en laptop la bienvenida parecía dos bloques (filtros vs preguntas fijas abajo) y los menús se cortaban; preguntas sugeridas grandes; aclarar letras = contexto y números = repositorio; "Documentos de contexto"; aviso de filtros en negrita; las sugerencias tras cada respuesta (regla 8, ancladas a autor/documento) parecen de comprensión lectora: quieren preguntas investigativas (conceptos, relacionar fuentes). Saludo nuevo de Natalia. A futuro: cambiar filtros dentro del chat.
- Mockups en un lienzo de diseño y luego cambios directos en `09_ui_propia` (probados en modo demo a 1366×768, 1920×1080 y 390 px):
  - Encabezado más bajo y escudo más grande (centrado sobre la barra lateral); al bajar se encoge (franja gris fuera, título y subtítulo en una línea, escudo al 44 %), con histéresis en el scroll. En celular la franja gris se queda (botón Historial).
  - Filtros en la barra lateral (encima del historial; la barra entera desplaza). En la conversación quedan bloqueados (`FilterSummary`, candado) con "Nueva conversación con otros filtros". En celular: botón "¿Dónde buscar?" en la bienvenida (abre el panel) y chips compactos arriba en la conversación. Los menús se abren hacia arriba si no caben y no tienen barra horizontal.
  - Preguntas sugeridas dentro del hilo: 4 en 2 columnas en la bienvenida + "Ver N más" (`SUGERIDAS_VISIBLES`); "Para seguir investigando" al final de la última respuesta (hasta 4; `parse.ts` cortaba en 3).
  - Fuentes en filas horizontales con "Ver en el repositorio ↗" a la derecha (en celular solo el ícono); "Documentos de contexto"; leyenda [1] Repositorio UNAL · [A] Documento de contexto junto a "Copiar".
  - Caja de texto más baja; aviso de una línea: "Prototipo en pruebas: puede contener errores. Verifica en las fuentes."
  - Saludo fijo en la UI (`lib/config.ts`, `BIENVENIDA`, con "el asistente de investigación de UNAL por la Paz" mientras se define el nombre); también actualizado en `generar_dsl_chatflow_v2.py` / `chatflow_paz_v2.yml` junto con las 6 preguntas de apertura.
- La v2 quedó aprobada: el ngrok fijo pasa a la v2 (`ngrok-ui.service`: `ngrok http 3001`), porque el Nodo 10 se reinicia y el link rápido de Cloudflare cambia cada vez. El contenedor v2 tiene `restart: unless-stopped`.
- Pendiente: prompt de sugerencias (preguntas investigativas, 4) y subir a Dify los 152 PDF de las bases externas.

## 1 dic 2026 — Subida de las bases externas a Dify (152 descargados → 142 nuevos)

- `10_bases_natalia_tres_temas/subir_bases_externas.py` (reusa `07_prototipo_dify/subir_a_dify.py`): sube a la MISMA base del repositorio ("Prototipo paz INCLUIR 2011-2021", 78430973) todo lo QUEDA + INCLUIR de `filtro_bases_externas.csv` cuyo `~/pdfs_bases_externas/NNNN.pdf` exista y empiece por %PDF. Reanudable; `--ver`, `--prueba`, `--solo-estado`, `--reintentar`, `--actualizar-meta`. Nombre en Dify: `Título (año) [BE-NNNN].pdf`. Los 193 a mano entran con el mismo script cuando se copien a esa carpeta con su NNNN.pdf.
- Duplicados (cruce por handle y por título ≥ 90 % contra las 4 DBs subidas y la base de contexto; el script los detecta solo y avisa si aparece uno nuevo): 10 de los 152 ya estaban en la base (51, 95, 204, 317, 324, 410, 566, 569, 642, 819) y se excluyen además 155, 455 (sin PDF, ya en el repo) y 958 (en "Contexto paz"). 962 (unal/10070) NO estaba en nuestra base: entra.
- Metadata: titulo, autor, anio, tipo normalizado para que case con los filtros "contiene" del Chatflow v2 (Artículo de revista (investigación/reflexión/revisión) → *Artículos de revista*; Capítulo - Parte de Libro y Libro → *Libros y capítulos*; informes y proyectos con su nombre, solo con "Todos"), sede = "Nivel nacional" para todos (las bases externas no traen sede; sacarla por revista sería a mano; decidido por Dani), coleccion = Red Paz / Legado 1 / Legado 2 ("Legado 1; Legado 2" si viene en ambas), link_repositorio = Link, id_repositorio = ID del Excel. Correcciones a mano: 229 (El orden desarmado) año 2011; 591 autor "Autor no confirmado".
- Resultado en el Nodo 10: 142 subidos, 0 errores, 5,7 min de indexado; base con 1.913 documentos (142 [BE-] completos). Tipos: 97 artículos, 28 capítulos, 9 libros, 4 informes, 4 proyectos; colecciones: Legado 2 91, Legado 1; Legado 2 44, Red Paz 7.

## 1 dic 2026 (tarde) — Links de los documentos de contexto y Tomo 7

- Correo de Natalia (1-dic, "Links documentos de contexto - Chatbot"): links de los 19 documentos de contexto. Van en la columna `link` de `12_base_contexto/manifiesto_contexto.csv` (→ metadato `link_repositorio`; la UI pasa de "Enlace pendiente" a "Ver documento").
- Tomo 7 de la Biblioteca del Proceso de Paz (mecanismos e instancias de participación, 301 págs.) agregado a `documentos/` como `Tomo 7 - mecanismos de participación.pdf` y al manifiesto (prioridad 3).
- `subir_contexto.py --actualizar-meta`: actualización parcial de la metadata de lo ya subido (sin re-subir). En el Nodo 10: subir el Tomo 7 (reanudable, solo sube lo que falta) y luego `--actualizar-meta` para los links.
- Tomo 5: Natalia confirmó que el PDF es la Parte 2 (aunque la portada diga Parte uno), así que el link de bapp.com.co está bien. El de *Rutas y retos* (Aluna) es temporal: el libro solo está en físico.

## 1 dic 2026 (noche) — Regla 8 nueva: sugerencias investigativas

- Feedback de Natalia/Daniela: las sugerencias ancladas a autor/documento parecían de comprensión lectora. Regla 8 nueva (publicada en la UI de Dify y replicada en `generar_dsl_chatflow_v2.py` → `chatflow_paz_v2.yml`): 3 preguntas de investigación (relaciones entre conceptos, comparaciones entre regiones/periodos/actores/enfoques, causas y consecuencias, tensiones, vacíos), sin autores, títulos ni "el autor/el documento", pero con los conceptos, lugares, actores y periodos concretos de los documentos para que al hacer clic la búsqueda siga encontrando documentos. Se queda en 3 (Code 2 corta en 3; la UI acepta 4 si se quiere después).
- Prueba (JEP y víctimas): salieron preguntas como "¿Cómo se tensiona el derecho a la reparación integral con las amnistías generales en la ley 1820 de 2016?". La [A] ya muestra "Ver documento".
- Bug: a veces gemma inventa citas que no existen ([21], [23], [25], [34] con solo 2 fuentes); al repetir la pregunta no pasa. Arreglo en el Code 2 (`nodos_codigo_chatflow_v2.py`): se borran las citas que no corresponden a ninguna fuente (en un grupo [1, 21] queda [1]). Pegar en el nodo Code 2 de Dify y publicar.
- DB unificada del corpus (`07_prototipo_dify/armar_db_unificada.py` → `entregables/DB_corpus_chatbot_paz.xlsx`): mismo formato de las DB de `armar_db.py` + columna "Fuente". 1.782 documentos: Repositorio UNAL 1.640 (las 4 DB subidas) + bases externas 142 (Legado 2 91, Legado 1; Legado 2 44, Red Paz 7), tomados de lo "completo" en `estado_subida_bases.csv`. Volver a correrlo cuando se suban los 193 a mano.
- La DB unificada pasa a dos hojas: "Repositorio UNAL" (formato de las DB, 1.640) y "Bases externas" (ID, Base, Título, Autor, Año, Tipo, Link; 142).

## 1 dic 2026 (noche) — Alcance y pregunta con historial: nodo "Preparar pregunta"

- Problema: el chat respondía cosas fuera del tema (leyes de Newton a partir de una tesis rara, código en Python, ajiaco). La v2 no tenía regla de alcance y la búsqueda del repositorio siempre trae 6 documentos (sin umbral), así que "¿Sin documentos?" nunca frena nada. Además, una pregunta de seguimiento ("¿y en el Cauca?") se buscaba tal cual, sin el contexto.
- Chatflow v2: primer nodo "Preparar pregunta" (LLM gemma, temperatura 0, memoria de 2 turnos) que devuelve `TEMA: SI|SALUDO|NO` y `CONSULTA: <pregunta reescrita para que se entienda sola>`; "Leer pregunta" (Code 3) lo separa (si no respeta el formato: tema SI y la pregunta original); "¿Es del tema?" → SALUDO/NO van a una respuesta fija sin buscar ni redactar. Las 5 búsquedas usan `leer.consulta`; el LLM final sigue viendo la pregunta original y su memoria de 6. Regla 10 de alcance en el prompt principal como segunda barrera. Costo estimado: 2-4 s más por pregunta (medir en "Última ejecución").
- 2-dic: se maneja como **v3** aparte para comparar tiempos (la v2 vuelve a `c954e0d`, que es lo publicado): `generar_dsl_chatflow_v3.py` + `nodos_codigo_chatflow_v3.py` → `chatflow_paz_v3.yml`, app nueva en Dify; UI v3 en el puerto 3003 (el 3002 lo tiene la UI vieja de comparación; `docker-compose.v3.yml`, `.env.v3.local` con `MARCAR_SUGERIDAS=true`), solo localhost. Las preguntas de los botones (bienvenida y "Para seguir investigando") llegan con una marca invisible (U+2063) y se saltan "Preparar pregunta" (nodo "¿Viene de un botón?" + agregador "Pregunta para buscar"); sin la variable, la UI no marca nada (v1/v2 igual). `medir_tiempos.py` corre las mismas preguntas en v2 y v3 por la API, alternando, y guarda tiempo a la primera palabra, total y por nodo (`datos/tiempos_v2_v3.csv`). Cuando la v3 quede bien, ngrok pasa al 3003.
- 2-dic, UI: "Para seguir investigando" plegable (botón con flecha que gira; se recuerda en el navegador con localStorage). Primera prueba de la v3 en el 3003: "Leer pregunta" reescribió bien "¿y en el Cauca?" → "¿Cómo se relaciona la concentración de la tierra con el conflicto armado específicamente en el departamento del Cauca?". En esa prueba la v2 respondió casi igual (con "Cauca" la búsqueda ya acierta sola); la reescritura importa más en seguimientos sin palabras clave ("¿qué críticas se le han hecho?").
- 2-dic, medición v2 vs v3 (`medir_tiempos.py --rondas 1`): "Preparar pregunta" cuesta 1,5 s de mediana (0,8-2,5); preguntas normales iguales (v2 24,8 s / v3 24,2 s); fuera del tema v2 17 s (respondió Python y Newton) / v3 1,1 s con aviso; saludo 6,6 / 1,3 s; las sugeridas sí se saltan el nodo. Las reescrituras salieron bien, pero los seguimientos trajeron las MISMAS fuentes en v2 y v3: el agregador "Pregunta para buscar" devuelve la primera variable con valor y "¿Viene de un botón?" corre siempre, así que siempre ganaba la pregunta original. Arreglo: "leer.consulta" primero en el agregador. Hay que repetir la medición.
- 2-dic (tarde), medición repetida con el agregador arreglado: "Preparar pregunta" 1,5 s de mediana; normales iguales (24,6 / 24,9 s); fuera del tema 15 → 1,2 s; saludo 6,4 → 1,3 s; sugeridas iguales (se saltan el nodo). Seguimientos: la v3 ahora trae otras fuentes y mejores respuestas. "¿Qué críticas se le han hecho?": v2 citó desaparición forzada, el metro de Bogotá y endorracismo; v3 respondió sobre restitución con fuentes de restitución. "¿Y qué pasó con ellas después del Acuerdo de 2016?": v2 "no hay información"; v3 respondió sobre las ZRC tras el Acuerdo. Cauca: ambas bien, la v3 más centrada en la concentración. Mujeres: la v3 se centró en la JEP pero con 1 sola fuente UNAL + contexto; la v2 fue más general. Los seguimientos de la v3 tardan más (25,6 vs 19,8 s) porque responden de verdad en lugar de decir que no hay información. Decisión pendiente de Dani: pasar ngrok a la v3 (3003).
- 2-dic, 14:50: ngrok pasa a la v3 (`ngrok-ui.service`: `ngrok http 3003`). La v2 queda en el 3001 de respaldo (para volver: el mismo sed al revés + daemon-reload + restart). Las conversaciones viejas quedan en la app v2.
