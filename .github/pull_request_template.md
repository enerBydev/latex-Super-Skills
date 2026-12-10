## Resumen

<!-- Qué cambia y por qué. Enlaza la issue con "Closes #123" cuando aplique. -->

## Política de ramas

- Rama base: `develop` / `staging` / `release/X.Y.Z` / `main`
- Rama origen: `feature/*` / `fix/*` / `docs/*` / otras:
- [ ] Origen y destino permitidos por `docs/public/branching.md`.
- [ ] El título del PR sigue Conventional Commits (`feat:`, `fix(scope):`…).

## Verificación

- [ ] `make pipeline` en verde localmente (o explico por qué no).
- [ ] `python3 -m pytest` en verde.
- [ ] `shellcheck scripts/*.sh` si toqué scripts.
- [ ] `actionlint` si toqué workflows.
- [ ] Comportamiento nuevo con test ejecutable; sin skips sin justificar.

Evidencia:

```text
Pega resultados breves o enlaza el run de CI.
```

## Documentación e impacto

- [ ] Documentación actualizada donde corresponde (`docs/{public,internal}`).
- [ ] Impacto de seguridad, compatibilidad o migración descrito.
- [ ] Sin credenciales ni documentación interna en el repo público.
- [ ] Sin artefactos generados (`corpus/`, `index/`, `reports/`, `.kb/`).

## Seguimiento GitFlow

- [ ] Back-merge `main → develop` y limpieza de `staging` previstos, o no aplica.

## Notas para revisión

<!-- Riesgos, comandos para reproducir, capturas, lo que se aplaza a propósito. -->
