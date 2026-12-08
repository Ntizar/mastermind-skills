#!/usr/bin/env python3
"""Banco de pruebas: pandas vs DuckDB sobre el MISMO fichero tabular.

Uso:
    bench-duckdb.py {duckdb|pandas} <fichero.csv>

Imprime una línea JSON con tiempos, RSS y una huella de los valores del resultado
(NO un hash(): no es comparable entre procesos). Pensado para lanzarlo en procesos
separados con /usr/bin/time -f "wall=%es maxrss=%MKB", dos veces por motor, y
reportar la horquilla — una sola pasada es una anécdota.

Adaptar SQL y FILTRO al caso; mantener la forma: filtro de texto parcial dentro de
un grupo + count + avg + sum, que es lo que se compara de verdad.
"""
import json
import os
import resource
import sys
import time

FILTRO = os.environ.get("BENCH_FILTRO", "REPSOL")
COL_TEXTO = os.environ.get("BENCH_COL_TEXTO", "rotulo")
COL_GRUPO = os.environ.get("BENCH_COL_GRUPO", "provincia")

SQL = f"""
SELECT {COL_GRUPO} AS grupo, count(*) AS n
FROM t
WHERE {COL_TEXTO} ILIKE '%' || ? || '%'
GROUP BY {COL_GRUPO}
ORDER BY n DESC
"""


def rss_mb():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)


def main():
    motor, fichero = sys.argv[1], sys.argv[2]
    t0 = time.perf_counter()
    if motor == "duckdb":
        import duckdb
        con = duckdb.connect()
        con.execute("SET threads=2")            # 2 vCPU en la VM
        con.execute("SET memory_limit='2GB'")   # 3,9 GB de RAM compartidos
        t_imp = time.perf_counter() - t0
        t1 = time.perf_counter()
        con.execute(f"CREATE VIEW t AS SELECT * FROM read_csv_auto('{fichero}', header=true)")
        t_carga = time.perf_counter() - t1
        t2 = time.perf_counter()
        filas = con.execute(SQL, [FILTRO]).fetchall()
        t_query = time.perf_counter() - t2
    else:
        import pandas as pd
        t_imp = time.perf_counter() - t0
        t1 = time.perf_counter()
        df = pd.read_csv(fichero)
        t_carga = time.perf_counter() - t1
        t2 = time.perf_counter()
        m = df[df[COL_TEXTO].str.contains(FILTRO, case=False, na=False, regex=False)]
        g = m.groupby(COL_GRUPO).size().sort_values(ascending=False).reset_index()
        g.columns = ["grupo", "n"]
        filas = [(r.grupo, int(r.n)) for r in g.itertuples()]
        t_query = time.perf_counter() - t2

    print(json.dumps({
        "motor": motor, "fichero": os.path.basename(fichero),
        "mb": round(os.path.getsize(fichero) / 1048576, 1),
        "t_import": round(t_imp, 2), "t_carga": round(t_carga, 3),
        "t_query": round(t_query, 3), "t_total": round(time.perf_counter() - t0, 3),
        "rss_peak_mb": rss_mb(), "grupos": len(filas), "top3": filas[:3],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
