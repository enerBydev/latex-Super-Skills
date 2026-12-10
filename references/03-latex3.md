---
id: ref-03-latex3
title: LaTeX3 y expl3
sources: [latex3, latex-project-docs]
last_verified: 2026-12-10
license: CC-BY-4.0
---

# 03 · LaTeX3 y expl3

## Qué es expl3

El lenguaje de programación del LaTeX Project: convenciones y funciones
encima de TeX, pensado para escribir paquetes robustos. Se usa dentro de
`\ExplSyntaxOn ... \ExplSyntaxOff`, donde los espacios se ignoran y `_`/`:`
son letras.

## Convenciones de nombres

`\modulo_funcion:especificación`

- Módulo: `tl`, `seq`, `prop`, `int`, `dim`, `bool`, `box`, `msg`, `keys`, o el
  de tu paquete (`mipkg`).
- Tipo de variable: `\l_mipkg_nombre_tl` (local), `\g_...` (global),
  `\c_...` (constante).
- Función: verbo en minúsculas + argumentos: `\seq_map_inline:nn`.

Especificaciones de argumento más comunes:

| Letra | Espera |
|---|---|
| `n` | tokens entre llaves |
| `N` | un solo token |
| `V` | valor de una variable |
| `v` | nombre de variable expandido |
| `o` | argumento opcional `[...]` |
| `O{def}` | opcional con valor por defecto |
| `m` | como `n`, pero separable por comas en algunas funciones |
| `s` | estrella opcional |
| `t` | token literal opcional |
| `T`/`F` | ramas verdadero/falso |

## Variables y funciones

```tex
\ExplSyntaxOn
\seq_new:N \l_mipkg_items_seq
\seq_set_split:Nnn \l_mipkg_items_seq {,} {a,b,c}
\seq_map_inline:Nn \l_mipkg_items_seq { -~#1\par }
\ExplSyntaxOff
```

Tipos básicos: `tl` (tokens), `str` (string), `seq` (secuencia), `prop`
(diccionario clave-valor), `clist` (lista separada por comas), `int`, `dim`,
`bool`, `fp` (coma flotante), `box`, `coffin`.

## Condicionales y variantes

```tex
\tl_if_empty:nTF {#1}
  { \msg_warning:nnn {mipkg} {empty-arg} {#1} }
  { \mipkg_use:n {#1} }

\cs_generate_variant:Nn \tl_to_str:n { V }
```

- `\prg_new_conditional:Npnn \mipkg_is_foo:n #1 { p, T, F, TF } {...}`
- `\cs_new_protected:Npn` para código que hace asignaciones.
- `\cs_new:Npn` solo para funciones totalmente expandibles.

## Claves (keyval moderno)

```tex
\keys_define:nn { mipkg }
  {
    color .tl_set:N  = \l_mipkg_color_tl,
    color .initial:n = black,
    scale .fp_set:N  = \l_mipkg_scale_fp,
    unknown .code:n  = \msg_error:nnn {mipkg} {unknown-key} {#1},
  }

\keys_set:nn { mipkg } { color=red, scale=1.5 }
```

## Mensajes

```tex
\msg_new:nnn {mipkg} {empty-arg} { El argumento ~#1~ está vacío. }
\msg_error:nnn  {mipkg} {empty-arg} {foo}
\msg_warning:nnn {mipkg} {empty-arg} {foo}
```

Ventaja: mensajes traducibles y consistentes.

## Documentar y probar con l3build

```bash
l3build doc      # genera el PDF desde el .dtx
l3build check    # ejecuta los tests de tests/
l3build install  # instala en TEXMFHOME
```

Estructura típica:

```text
mipkg/
├── mipkg.dtx
├── mipkg.ins
├── build.lua
├── tests/
│   └── mipkg-001.lvt
└── README.md
```

## Estilo

- Sigue `l3styleguide.pdf`: nombres claros, sin abreviaturas crípticas,
  documenta funciones públicas con `\begin{function}`.
- No mezcles `\ExplSyntaxOn` con código clásico sin cerrarlo.
- Prefiere `\NewDocumentCommand` para la interfaz de usuario y expl3 para
  el motor interno.

## Referencias

- `interface3.pdf` (todas las funciones), `expl3.pdf` (conceptos),
  `l3styleguide.pdf` (estilo), `xparse.pdf` (interfaz de usuario).
- Código: https://github.com/latex3 (l3kernel, l3packages).
- Manual local: `texdoc interface3`, `texdoc expl3`, `texdoc l3styleguide`.
