#!/usr/bin/env python3
"""Mapa de estructura de un .py y cazador de código inalcanzable tras un `return`.

Para qué: comprobar DÓNDE ha caído una edición hecha por índice de cadena. Un bloque con sangría
insertado antes de `def siguiente(` acaba DENTRO de la función anterior si ésta termina en `return`:
Python lo acepta como suite que sigue al `return` y nunca se ejecuta, sin error y sin aviso.

Uso:
    python3 mapa-estructura.py fichero.py            # clases, métodos y funciones de módulo
    python3 mapa-estructura.py fichero.py --tests    # añade el recuento de tests recogibles

Salida: código 1 si hay código inalcanzable (mira si tu bloque cayó dentro); 0 si está limpio.
"""
import ast
import pathlib
import sys

CORTES = (ast.Return, ast.Raise, ast.Break, ast.Continue)


def tras_corte(fn):
    """Sentencias que quedan después de un return/raise/break/continue al mismo nivel."""
    muertas, cortado = [], False
    for sent in fn.body:
        if cortado:
            muertas.append(type(sent).__name__)
        if isinstance(sent, CORTES):
            cortado = True
    return muertas


def pinta(arbol):
    sospechosas = 0
    for nodo in arbol.body:
        if isinstance(nodo, ast.ClassDef):
            metodos = [m for m in nodo.body if isinstance(m, ast.FunctionDef)]
            print("class %s   (%d metodos)" % (nodo.name, len(metodos)))
            for m in metodos:
                muertas = tras_corte(m)
                if muertas:
                    sospechosas += 1
                    print("    def %s()   <-- CODIGO INALCANZABLE tras un corte: %s"
                          % (m.name, ", ".join(muertas)))
                else:
                    print("    def %s()" % m.name)
        elif isinstance(nodo, ast.FunctionDef):
            muertas = tras_corte(nodo)
            if muertas:
                sospechosas += 1
                print("def %s()  [modulo]  <-- CODIGO INALCANZABLE tras un corte: %s"
                      % (nodo.name, ", ".join(muertas)))
            else:
                print("def %s()  [modulo]" % nodo.name)
    return sospechosas


def main(argv):
    rutas = [a for a in argv if not a.startswith("--")]
    if not rutas:
        print(__doc__)
        return 2
    arbol = ast.parse(pathlib.Path(rutas[0]).read_text(encoding="utf-8"))
    sospechosas = pinta(arbol)
    if "--tests" in argv:
        n = sum(1 for x in ast.walk(arbol)
                if isinstance(x, ast.FunctionDef) and x.name.startswith("test_"))
        print("\ntests recogibles: %d  (tiene que cuadrar con el `Ran N tests` del runner)" % n)
    if sospechosas:
        print("\n%d funcion(es) con codigo despues de un corte: mira si tu bloque cayo dentro."
              % sospechosas)
        return 1
    print("\nEstructura limpia: nada inalcanzable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
