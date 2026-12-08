"""Revisa las cinco exclusiones existentes y genera tablas; no ejecuta Monte Carlo.

Uso: py codigo/revisar_exclusiones_dimensiones.py
Reproduce cada exclusión y concilia los 150 puestos y grupos con los CSV originales.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from analizar_sensibilidad_robustez import COLS, LABELS, model, ranks, priority, spearman_rank

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'resultados'
TAB=ROOT/'informe_fuente/tablas'
NAMES=['Necesidad habitacional','Restricción económica','Oferta residencial','Dinámica de hogares','Estructura etaria']
FOUR=['Cauquenes','Longaví','San Clemente','Parral']

def main():
    base=pd.read_csv(ROOT/'datos_preparados/base_analitica.csv',sep=';').sort_values('CUT').reset_index(drop=True)
    x=base[COLS].to_numpy(float)
    original,_=model(x)
    rank0=ranks(original)
    req=base.requerimientos.to_numpy(float)
    group0=priority(original,req)
    saved=pd.read_csv(OUT/'sensibilidad_comunas.csv')
    summaries=[]; details=[]; allr=[]
    def names(ids):return ', '.join(base.iloc[sorted(ids)].COMUNA) or 'Ninguna'
    for j,label in enumerate(LABELS):
        name='Sin '+label
        score,w=model(x,omit=j)
        rank=ranks(score);group=priority(score,req);allr.append((rank,group))
        old=saved[saved.escenario==name].set_index('CUT').loc[base.CUT]
        assert np.array_equal(rank,old.puesto_escenario.to_numpy())
        assert np.allclose(score,old.puntaje_escenario.to_numpy(),rtol=0,atol=1e-10)
        flags=np.array([i in group for i in range(len(base))])
        assert np.array_equal(flags,old.prioritaria_escenario.to_numpy())
        summaries.append(dict(dimension_excluida=NAMES[j],escenario=name,spearman=spearman_rank(rank0,rank),top5_comun=len(set(np.flatnonzero(rank0<=5))&set(np.flatnonzero(rank<=5))),prioritarias_comunes=len(group&group0),prioritarias_escenario=len(group),jaccard=len(group&group0)/len(group|group0),max_cambio=int(np.abs(rank-rank0).max()),salen=names(group0-group),entran=names(group-group0),cuatro_recomendadas_conservadas=sum(base.index[base.COMUNA==n][0] in group for n in FOUR)))
        for i,row in base.iterrows():
            details.append(dict(CUT=int(row.CUT),COMUNA=row.COMUNA,dimension_excluida=NAMES[j],puesto_original=int(rank0[i]),puesto_sin_dimension=int(rank[i]),cambio_puestos=int(rank[i]-rank0[i]),prioridad_original=i in group0,prioridad_sin_dimension=i in group,puntaje_sin_dimension=float(score[i])))
    pd.DataFrame(summaries).to_csv(OUT/'revision_exclusiones_resumen.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(details).to_csv(OUT/'revision_exclusiones_30_comunas.csv',index=False,encoding='utf-8-sig')
    def f(n,d=3):return f'{n:.{d}f}'.replace('.',',')
    lines=[f"{r['dimension_excluida']} & {f(r['spearman'])} & {r['top5_comun']}/5 & {r['prioritarias_comunes']}/7 & {f(r['jaccard'])} & {r['max_cambio']} & {r['cuatro_recomendadas_conservadas']}/4\\\\" for r in summaries]
    (TAB/'tabla_exclusiones_resumen.tex').write_text('\n'.join(lines+[r'\bottomrule'])+'\n',encoding='utf-8')
    lines=[]
    for i in np.argsort(rank0):
        cells=[str(rank0[i])+('$^{*}$' if i in group0 else '')]+[str(rank[i])+('$^{*}$' if i in group else '') for rank,group in allr]
        lines.append(base.iloc[i].COMUNA+' & '+' & '.join(cells)+r'\\')
    (TAB/'tabla_exclusiones_30_comunas.tex').write_text('\n'.join(lines+[r'\bottomrule'])+'\n',encoding='utf-8')
    (OUT/'revision_exclusiones_verificacion.json').write_text(json.dumps({'comunas':30,'exclusiones':5,'puestos_y_puntajes_conciliados':150,'grupos_conciliados':True,'diseno':'Matriz y extremos originales fijos; se retira una columna y se recalculan pesos CRITIC de las cuatro restantes; requerimientos fijos y mediana de índice recalculada.','resultados':summaries},ensure_ascii=False,indent=2),encoding='utf-8')
    print(pd.DataFrame(summaries).to_string(index=False))

if __name__=='__main__': main()
