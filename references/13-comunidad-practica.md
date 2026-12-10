---
id: ref-13-comunidad-practica
title: Comunidad y práctica
sources: [tex-se, tex-faq, tug, cervantex, tugboat, wikibooks-latex]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 13 · Comunidad y práctica

## Dónde está la comunidad

| Lugar | Qué aporta |
|---|---|
| [TeX.SE](https://tex.stackexchange.com) | respuestas rápidas y precisas |
| [LaTeX.org](https://latex.org/forum) | foro clásico, principiantes |
| [TeXwelt.de](https://texwelt.de) | Q&A en alemán |
| [ConTeXt Garden](https://wiki.contextgarden.net) | wiki de ConTeXt |
| [Wikibooks LaTeX](https://en.wikibooks.org/wiki/LaTeX) | tutorial libre |
| [TUG](https://tug.org) | organización, TUGboat, congreso |
| CervanTeX | comunidad hispanohablante, traducciones |
| Listas TUG (`texhax`, `tex-live`, `luatex`, `context`) | desarrollo y soporte |

## Cómo preguntar bien

1. Busca primero el mensaje de error literal.
2. Prepara un **MWE**: `\documentclass{article}`, paquetes mínimos, el error.
3. Incluye:
   - MWE completo (no una captura del editor);
   - log relevante (o el primer error);
   - salida de `pdflatex --version` / `tex --version`;
   - motor y sistema operativo;
   - qué intentaste y qué esperabas.
4. Título descriptivo: “tabularray: Extra alignment tab con colspec S” mejor que
   “¡Ayuda urgente!”.
5. No publiques en cinco sitios a la vez; si cruzas, enlaza.
6. Agradece, acepta la respuesta que resolvió y edita para mejorar.

En TeX.SE la pregunta ideal es autocontenida y reproducible; la comunidad es
mayoritariamente en inglés, pero se responde a preguntas claras en varios
idiomas.

## Cómo buscar

- `"Overfull \hbox"` entre comillas para el mensaje exacto.
- Filtra por etiquetas: `[tikz-pgf]`, `[tables]`, `[biblatex]`, `[fonts]`.
- `site:tex.stackexchange.com <tema>` en tu buscador.
- Lee la respuesta aceptada **y** la de mayor voto: a veces la segunda es más
  general.
- Comprueba la fecha y la versión del paquete: respuestas de 2013 pueden usar
  comandos obsoletos.

## Ruta de aprendizaje

**30 días**
- `lshort` completo, compilando cada ejemplo.
- Un documento propio: CV o informe de 5 páginas.
- Tablas, figuras, bibliografía.

**60 días**
- Un paper o capítulo de tesis con plantilla oficial.
- `TeX by Topic` para entender macros y errores.
- Resuelve 10 preguntas en TeX.SE (leer las respuestas cuenta).

**90 días**
- Escribe un paquete pequeño con `expl3` y `l3build`.
- Publica una plantilla propia o contribuye a una.
- Lee `source2e` de las partes que uses.

## Proyectos para practicar

1. CV con `moderncv` o una clase propia.
2. Póster con `beamerposter` o `tikzposter`.
3. Presentación beamer de 10 diapositivas.
4. Capítulo de tesis con figuras, tablas y bibliografía.
5. Reimplementa una figura de TikZ de TeXample.
6. Un comando propio con `\NewDocumentCommand` y expl3.

## Contribuir

- **Bugs**: reporta en GitHub del paquete (`latex3/latex2e`, `plk/biblatex`,
  `pgf-tikz/pgf`) con MWE y versión.
- **Documentación**: traducciones y erratas se agradecen (CervanTeX,
  TUGboat, wikis).
- **CTAN**: publica paquetes con `l3build`, README, licencia y PDF de manual.
- **TUGboat**: artículos técnicos revisados por la comunidad.
- **Eventos**: TUG Annual Meeting, EuroTeX, BachoTeX, ConTeXt Meeting,
  encuentros de grupos locales.

## Etiqueta y licencias

- Cita la fuente cuando copies un ejemplo (TeX.SE es CC BY-SA 4.0).
- No redistribuyas libros con copyright.
- Respeta la licencia de fuentes y paquetes.
- Da crédito a autores de plantillas.

## Mantén tu propio conocimiento

```bash
python3 tools/kb.py report "no encontré X"   # hueco → inbox/
python3 tools/kb.py search "tema"            # recupera lo que ya sabes
python3 tools/kb.py status                  # ¿qué está desactualizado?
```

Guarda tus MWEs resueltos, una plantilla base propia y notas con fecha. La
memoria se degrada; el repositorio no.
