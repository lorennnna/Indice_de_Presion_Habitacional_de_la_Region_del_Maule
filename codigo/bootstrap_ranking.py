"""Sensibilidad exclusiva a los pesos: matriz original fija, vectores bootstrap conjuntos."""
import json
import numpy as np
import pandas as pd
from scipy.stats import rankdata


def evaluar(root, base, z, reps, cols, seed):
    out = root / 'resultados'
    w = reps / 100.0
    assert np.isfinite(w).all() and (w >= 0).all()
    assert np.allclose(w.sum(axis=1), 1)
    original = np.asarray(z, float)
    from analizar_sensibilidad_robustez import weights
    baseline = original @ weights(original)
    scores = w @ original.T
    ranking = rankdata(-scores, axis=1, method='average')
    rank0 = rankdata(-baseline, method='average')
    assert np.unique(rank0).size == len(base)
    req = base['requerimientos'].to_numpy(float)
    high = (scores > np.median(scores, axis=1)[:, None]) & (req > np.median(req))
    high0 = (baseline > np.median(baseline)) & (req > np.median(req))
    rho = np.array([np.corrcoef(rank0, r)[0, 1] for r in ranking])
    overlap = ((ranking <= 5) & (rank0 <= 5)).sum(axis=1)
    vectors = pd.DataFrame(w, columns=cols)
    vectors.insert(0, 'replica', np.arange(1, len(w)+1))
    vectors.to_csv(out/'bootstrap_vectores_pesos.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(w).corr().set_axis(cols).set_axis(cols, axis=1).to_csv(out/'bootstrap_correlaciones_pesos.csv', encoding='utf-8-sig')
    np.savez_compressed(out/'bootstrap_ranking_replicas.npz', pesos=w, indices=scores, puestos=ranking, prioridad=high, CUT=base['CUT'].to_numpy(), columnas=np.array(cols), semilla=seed)
    rows = []
    for i, name in enumerate(base.index):
        q = np.quantile(ranking[:, i], [.05, .5, .95])
        s = np.quantile(scores[:, i], [.025, .975])
        rows.append(dict(CUT=int(base.iloc[i]['CUT']), COMUNA=name, puesto_base=int(rank0[i]), puesto_p05=q[0], puesto_mediana=q[1], puesto_p95=q[2], frecuencia_top5=float((ranking[:,i]<=5).mean()), frecuencia_prioridad=float(high[:,i].mean()), prioritaria_base=bool(high0[i]), indice_base=float(baseline[i]), indice_p025=s[0], indice_p975=s[1]))
    details = pd.DataFrame(rows).sort_values('puesto_base')
    details.to_csv(out/'bootstrap_ranking_comunas.csv', index=False, encoding='utf-8-sig')
    summary = dict(replicas=len(w), semilla=seed, spearman_mediana=float(np.median(rho)), spearman_p05=float(np.quantile(rho,.05)), top5_coincidencias_mediana=float(np.median(overlap)), frecuencia_top5_identico=float((overlap==5).mean()), frecuencia_prioridad_identica=float(np.all(high==high0, axis=1).mean()), matriz_original_fija=True)
    (out/'bootstrap_ranking_resumen.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    pd.DataFrame(dict(replica=np.arange(1,len(w)+1), spearman=rho, coincidencias_top5=overlap, prioridad_identica=np.all(high==high0,axis=1))).to_csv(out/'bootstrap_ranking_metricas.csv', index=False)
    def f(x,n=1): return f'{x:.{n}f}'.replace('.', ',')
    lines = [f"{r.COMUNA} & {r.puesto_base} & {f(r.puesto_p05,0)}--{f(r.puesto_p95,0)} & {f(100*r.frecuencia_top5)} & {f(100*r.frecuencia_prioridad)}\\\\" for r in details.itertuples()]
    (root/'informe_fuente/tablas/tabla_bootstrap_ranking.tex').write_text('\n'.join(lines)+r'\bottomrule'+'\n', encoding='utf-8')
    # Comprobación independiente de una réplica exportada sobre los datos originales.
    assert np.allclose(original @ vectors[cols].iloc[0].to_numpy(), scores[0])
    print(json.dumps(summary, ensure_ascii=False))
    return summary
