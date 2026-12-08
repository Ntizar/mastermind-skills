# Release versionada con tag y puerta de versión

Cuándo: el repo tiene un validador que compara la versión declarada (`VERSION`,
`components.json`, badge del README) con el **último tag de git**. Es el patrón de design
systems y librerías; si el tag no existe, la puerta falla aunque el código esté bien.

## Orden que funciona

1. Sube la versión en la única fuente que la declare.
2. Regenera las salidas en el orden que exija el repo. Si una salida embebe la versión (un
   índice, un JSON de catálogo), genérala **después** del bump; si la generas antes, queda
   desincronizada y el `--check` falla.
3. Commit.
4. Crea el tag **local**: `git tag -a vX.Y.Z -m "..."`.
5. Pasa el validador. Ahora `git describe --tags --abbrev=0` devuelve la versión nueva y la
   puerta deja de quejarse.
6. Push del commit y del tag: `git push origin master && git push origin vX.Y.Z`.
7. Verifica el tag en origin (`git ls-remote --tags origin | grep vX.Y.Z`) y, si hay CDN, el
   200 del fichero servido.

## Si el tag ya está creado y aparece una desincronización

- Corrige la salida, `git add`, `git commit --amend`.
- Borra y recrea el tag **local**: `git tag -d vX.Y.Z && git tag -a vX.Y.Z -m "..."`.
- Repite la validación y el push.
- Un tag **ya pusheado** no se mueve: un arreglo posterior es una versión nueva. Excepción:
  un fichero que no se sirve por CDN (el shell del catálogo, un script interno) puede quedarse
  en `master` sin re-taggear; no cambia lo que consume el usuario.

## Pitfall: el índice apunta a ficheros untracked

Antes de pushear, `git ls-files <dir>` sobre cada directorio que un JSON generado
referencie. Un `combos/` o un `examples/` que solo existe en tu disco hace que el índice y la
web den 404 aunque el JSON sea válido. El generador no avisa: el fichero existe en tu
máquina.
