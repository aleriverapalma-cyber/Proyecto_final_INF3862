import pandas as pd
import numpy as np
import duckdb, zipfile, gzip, json, shutil, time
from pathlib import Path
import os
display = print
# Ruta de las bases originales en Drive.
RAW = Path(os.environ.get('WEARABLE_DATA', 'datos'))
OUT = Path('E3_resultados')
OUT.mkdir(exist_ok=True)
for nombre in ['mediciones.zip','dispositivos.csv','comidas.csv','sesiones.jsonl','recipes.parquet']:
    assert (RAW/nombre).exists(), f'Falta {nombre}'
    print(nombre, (RAW/nombre).stat().st_size, 'bytes')
INICIO, FIN = '2007-12-17', '2007-12-24'


d = pd.read_csv(RAW/'dispositivos.csv')
c = pd.read_csv(RAW/'comidas.csv')
s = pd.read_json(RAW/'sesiones.jsonl', lines=True)
r = pd.read_parquet(RAW/'recipes.parquet', columns=['RecipeId','RecipeCategory','Calories','RecipeServings'])
from collections import Counter
import hashlib
from datetime import datetime, timezone
partes=[]; filas_total=0; bytes_json=0; esquemas=Counter(); candidatos=Counter()
with zipfile.ZipFile(RAW/'mediciones.zip') as z:
    nombres=[n for n in z.namelist() if n.endswith(('.jsonl','.jsonl.gz'))]
    for n in nombres:
        with z.open(n) as f:
            contenido=gzip.decompress(f.read()) if n.endswith('.gz') else f.read()
        bytes_json += len(contenido)
        seleccion=[]
        for l in contenido.splitlines():
            if not l.strip(): continue
            x=json.loads(l); filas_total+=1
            esquema='FitBand 2 (alias)' if 'dev' in x else 'canónico'
            esquemas[esquema]+=1
            ts=x.get('ts_medicion',x.get('timestamp'))
            if isinstance(ts,(int,float)):
                ts=datetime.fromtimestamp(ts/1000,tz=timezone.utc).isoformat()
            if isinstance(ts,str) and not ('2007-12-16' <= ts[:10] <= '2007-12-25'): continue
            candidatos[esquema]+=1
            seleccion.append({'device_id':x.get('device_id',x.get('dev')), 'ts_medicion':ts,'ts_recepcion':x.get('ts_recepcion',x.get('received_at')), 'pasos':x.get('pasos',x.get('steps')), 'calorias':x.get('calorias',x.get('kcal')), 'frecuencia_cardiaca':x.get('frecuencia_cardiaca',x.get('fc',x.get('heart_rate'))),'esquema':esquema})
        if seleccion: partes.append(pd.DataFrame(seleccion))
m=pd.concat(partes,ignore_index=True); del partes
print('Archivos:',len(nombres),'Filas:',filas_total,'Bytes:',bytes_json)
audit_schema=pd.DataFrame({'originales':esquemas,'candidatas':candidatos}).fillna(0)
audit_schema.to_csv(OUT/'esquemas.csv'); display(audit_schema)
manifest={}
for nombre in ['mediciones.zip','dispositivos.csv','comidas.csv','sesiones.jsonl','recipes.parquet']:
    sha=hashlib.sha256()
    with open(RAW/nombre,'rb') as f:
        for bloque in iter(lambda:f.read(1024*1024),b''): sha.update(bloque)
    manifest[nombre]=sha.hexdigest()
(OUT/'snapshot.json').write_text(json.dumps({'sha256':manifest,'inicio':INICIO,'fin_exclusivo':FIN,'pandas':pd.__version__,'duckdb':duckdb.__version__},indent=2))


aud=[]
def registrar(tabla,regla,n): aud.append([tabla,regla,int(n)])
def quitar(t,mask,tabla,regla):
    registrar(tabla,regla,mask.sum()); return t.loc[~mask].copy()
def fecha(t,col): return pd.to_datetime(t[col],utc=True,errors='coerce',format='mixed')
def local(t,col):
    salida=pd.Series(pd.NaT,index=t.index,dtype='datetime64[ns]')
    for zona,idx in t.groupby('zona_horaria').groups.items():
        salida.loc[idx]=t.loc[idx,col].dt.tz_convert(zona).dt.tz_localize(None).dt.normalize()
    return salida
assert not d.device_id.duplicated().any()
d['vinculo']=fecha(d,'fecha_vinculacion'); d['desvinculo']=fecha(d,'fecha_desvinculacion')
mapa=d[['device_id','AuthorId','zona_horaria','vinculo','desvinculo']]
def eventos(t,col,nombre):
    t=t.merge(mapa,on='device_id',how='left',validate='many_to_one')
    t=quitar(t,t.AuthorId.isna(),nombre,'dispositivo sin vínculo')
    t[col]=fecha(t,col)
    t=quitar(t,t[col].isna(),nombre,'fecha inválida')
    t=quitar(t,(t[col]<t.vinculo)|(t.desvinculo.notna()&(t[col]>=t.desvinculo)),nombre,'fuera de vínculo')
    t['fecha']=local(t,col)
    return t.loc[t.fecha.between(INICIO,FIN,inclusive='left')].copy()
m['vinculado']=m.device_id.isin(d.device_id)
control=m.groupby('esquema').vinculado.agg(['size','sum']); control['sin_vinculo']=control['size']-control['sum']; display(control); control.to_csv(OUT/'vinculos.csv')
assert control['sin_vinculo'].sum()==0, 'Investigar dispositivos no vinculados antes de continuar'
m=m.drop(columns='vinculado')
m=eventos(m,'ts_medicion','mediciones')
for col in ['frecuencia_cardiaca','heart_rate','fc']:
    if col not in m: m[col]=np.nan
registrar('mediciones','alias FC utilizados',(m.frecuencia_cardiaca.isna()&(m.heart_rate.notna()|m.fc.notna())).sum())
m['frecuencia_cardiaca']=m.frecuencia_cardiaca.combine_first(m.heart_rate).combine_first(m.fc)
m=m.drop(columns=['heart_rate','fc'])
m['ts_recepcion']=fecha(m,'ts_recepcion')
registrar('mediciones','recepción >24 horas',((m.ts_recepcion-m.ts_medicion).dt.total_seconds()>86400).sum())
for col in ['pasos','calorias','frecuencia_cardiaca']:
    m[col]=pd.to_numeric(m[col],errors='coerce')
    mal=m[col]<0
    if col=='frecuencia_cardiaca': mal |= (m[col]<30)|(m[col]>240)
    registrar('mediciones',col+' fuera de rango, a nulo',mal.sum()); m.loc[mal,col]=np.nan
registrar('mediciones','FC nula conservada',m.frecuencia_cardiaca.isna().sum())
keys=['device_id','ts_medicion']
registrar('mediciones','filas en claves repetidas',m.duplicated(keys,keep=False).sum())
m=m.sort_values('ts_recepcion',na_position='first',kind='stable')
m=quitar(m,m.duplicated(keys,keep='last'),'mediciones','duplicados retirados')
s=eventos(s,'inicio','sesiones'); s['fin']=fecha(s,'fin')
s=quitar(s,s.fin.isna()|(s.fin<s.inicio),'sesiones','intervalo inválido')
s=quitar(s,s.session_id.duplicated(),'sesiones','ID duplicado')
# Reviso los duplicados de comidas antes de seleccionar la semana.
c['fecha_hora']=fecha(c,'fecha_hora')
c=quitar(c,c.fecha_hora.isna(),'comidas','fecha inválida histórico')
c=quitar(c,c.comida_id.duplicated(),'comidas','ID duplicado histórico')
c['porciones']=pd.to_numeric(c.porciones,errors='coerce')
c=quitar(c,c.porciones.isna()|(c.porciones<=0),'comidas','porciones inválidas histórico')
claves=['AuthorId','RecipeId','porciones']
c=c.sort_values(claves+['fecha_hora','comida_id']).copy()
diferencia=c.groupby(claves).fecha_hora.diff().dt.total_seconds()
# Considero duplicados potenciales los registros separados por hasta 30 segundos.
sensibilidad=pd.DataFrame({'segundos':[30,60,120,300,600,1800,3600]})
sensibilidad['duplicados']=sensibilidad.segundos.map(lambda x: diferencia.between(0,x).sum())
display(sensibilidad); sensibilidad.to_csv(OUT/'sensibilidad_comidas.csv',index=False)
duplicados=diferencia.between(0,30)
excluidas=c.loc[duplicados].copy()
excluidas['diferencia_segundos']=diferencia.loc[duplicados]
excluidas.to_csv(OUT/'comidas_duplicadas_historico.csv',index=False)
c=quitar(c,duplicados,'comidas','duplicados temporales histórico')
# Fecha local de las comidas: usuarios con una sola zona horaria.
zonas=d[['AuthorId','zona_horaria']].drop_duplicates()
ambiguos=zonas.loc[zonas.AuthorId.duplicated(False),'AuthorId']
zonas=zonas.loc[~zonas.AuthorId.isin(ambiguos)]
excluidas=excluidas.merge(zonas,on='AuthorId',how='inner',validate='many_to_one')
excluidas['fecha']=local(excluidas,'fecha_hora')
registrar('comidas','duplicados temporales en semana con zona válida',excluidas.fecha.between(INICIO,FIN,inclusive='left').sum())
c=c.merge(zonas,on='AuthorId',how='left',validate='many_to_one')
c=quitar(c,c.zona_horaria.isna(),'comidas','usuario sin zona inequívoca')
c['fecha']=local(c,'fecha_hora')
c=c.loc[c.fecha.between(INICIO,FIN,inclusive='left')].copy()
c=quitar(c,~c.RecipeId.isin(r.RecipeId),'comidas','receta inexistente')
assert not r.RecipeId.duplicated().any()
r['Calories']=pd.to_numeric(r.Calories,errors='coerce')
# Supuesto: Calories corresponde a una porción.
r.loc[r.Calories<0,'Calories']=np.nan
c=c.merge(r,on='RecipeId',how='left',validate='many_to_one')
c['calorias_estimadas']=c.porciones*c.Calories
registrar('comidas','calorías desconocidas',c.calorias_estimadas.isna().sum())
calidad=pd.DataFrame(aud,columns=['tabla','regla','filas_afectadas']); display(calidad)
calidad.to_csv(OUT/'calidad.csv',index=False)


for capa in ['silver','gold']:
    shutil.rmtree(OUT/capa,ignore_errors=True); (OUT/capa).mkdir()
def guardar(t,nombre,capa,part=False):
    p=OUT/capa/nombre
    if part:
        t=t.assign(anio=t.fecha.dt.year,mes=t.fecha.dt.month)
        t.to_parquet(p,index=False,partition_cols=['anio','mes'])
    else: t.to_parquet(str(p)+'.parquet',index=False)
for t,n in [(m,'mediciones'),(c,'comidas'),(s,'sesiones')]: guardar(t,n,'silver',True)
guardar(d,'dispositivos','silver'); guardar(r,'recetas','silver')
k=['AuthorId','fecha']
a=m.groupby(k).agg(calorias_wearable_reportadas=('calorias',lambda x:x.sum(min_count=1)),pasos_reportados=('pasos',lambda x:x.sum(min_count=1)),lecturas_validas=('device_id','size')).reset_index()
b=c.groupby(k).agg(calorias_recetas_registradas=('calorias_estimadas',lambda x:x.sum(min_count=1)),numero_comidas=('comida_id','size')).reset_index()
e=s.groupby(k).size().rename('numero_sesiones').reset_index()
h=a.merge(b,on=k,how='outer').merge(e,on=k,how='outer')
for col in ['numero_comidas','numero_sesiones','lecturas_validas']: h[col]=h[col].fillna(0).astype(int)
assert not h.duplicated(k).any()
guardar(h,'hecho_usuario_dia','gold',True)
guardar(c[['comida_id','AuthorId','RecipeId','fecha','calorias_estimadas']],'hecho_comida','gold')
guardar(r,'dim_receta','gold'); guardar(d[['AuthorId']].drop_duplicates(),'dim_usuario','gold')
print('Filas gold:',len(h)); display(h.head())

fecha_dim=pd.DataFrame({'fecha':pd.date_range(INICIO,pd.Timestamp(FIN)-pd.Timedelta(days=1))})
fecha_dim['anio']=fecha_dim.fecha.dt.year; fecha_dim['mes']=fecha_dim.fecha.dt.month; fecha_dim['dia_semana']=fecha_dim.fecha.dt.dayofweek+1
guardar(fecha_dim,'dim_fecha','gold')

# Promedio de los tres días anteriores, sin incluir el actual.
panel=pd.MultiIndex.from_product([h.AuthorId.unique(),fecha_dim.fecha],names=k).to_frame(index=False).merge(h,on=k,how='left').sort_values(k)
panel['pasos_media_3d_previos']=panel.groupby('AuthorId').pasos_reportados.transform(lambda x:x.shift(1).rolling(3,min_periods=1).mean())
panel['dias_observados_3d']=panel.groupby('AuthorId').pasos_reportados.transform(lambda x:x.notna().shift(1).rolling(3,min_periods=1).sum())
h=h.merge(panel[k+['pasos_media_3d_previos','dias_observados_3d']],on=k,validate='one_to_one')
shutil.rmtree(OUT/'gold/hecho_usuario_dia'); guardar(h,'hecho_usuario_dia','gold',True)


con=duckdb.connect()
g=str(OUT/'gold/hecho_usuario_dia/**/*.parquet')
con.execute(f"CREATE VIEW hecho AS SELECT * FROM read_parquet('{g}', hive_partitioning=true)")
u=int(h.AuthorId.value_counts().index[0])
q1=f"SELECT fecha, calorias_recetas_registradas, calorias_wearable_reportadas FROM hecho WHERE AuthorId={u} AND fecha >= DATE '{INICIO}' AND fecha < DATE '{FIN}' ORDER BY fecha"
q2="SELECT date_trunc('week',fecha) semana, AVG(pasos_reportados) promedio_pasos, SUM(numero_comidas) comidas FROM hecho GROUP BY 1 ORDER BY 1"
q3=f"SELECT RecipeCategory categoria, SUM(calorias_estimadas) calorias FROM read_parquet('{OUT}/gold/hecho_comida.parquet') JOIN read_parquet('{OUT}/gold/dim_receta.parquet') USING(RecipeId) GROUP BY 1 ORDER BY 2 DESC"
for i,q in enumerate([q1,q2,q3],1):
    resultado=con.execute(q).df(); display(resultado); resultado.to_csv(OUT/f'consulta_{i}.csv',index=False)


h.to_csv(OUT/'comparacion.csv',index=False); h.to_parquet(OUT/'comparacion.parquet',index=False)
tipos={col:('TIMESTAMP' if col=='fecha' else 'BIGINT' if pd.api.types.is_integer_dtype(h[col]) else 'DOUBLE') for col in h.columns}
consultas={'CSV':f"read_csv('{OUT}/comparacion.csv', auto_detect=false, header=true, delim=',', columns={tipos})",'Parquet':f"read_parquet('{OUT}/comparacion.parquet')"}
med={k:[] for k in consultas}; res={}
for _ in range(5):
    for formato,origen in consultas.items():
        t=time.perf_counter(); res[formato]=con.execute(q2.replace('FROM hecho',f'FROM {origen}')).df(); med[formato].append(time.perf_counter()-t)
pd.testing.assert_frame_equal(res['CSV'],res['Parquet'],check_dtype=False,check_exact=False)
benchmark=pd.DataFrame([{'formato':f,'mediana_ms':1000*np.median(med[f]),'bytes_disco':(OUT/('comparacion.'+f.lower())).stat().st_size} for f in consultas]); display(benchmark); benchmark.to_csv(OUT/'benchmark.csv',index=False)


tasas=m.groupby(['AuthorId','fecha']).size(); tasa=tasas.mean(); print('Lecturas por usuario-día observado:',tasa); display(tasas.describe())
esc=[]
for factor in [1,100]:
    for anios in [1,3]:
        filas=271907*factor*tasa*365*anios
        esc.append([factor,anios,filas,filas*bytes_json/filas_total/1e12])
escala=pd.DataFrame(esc,columns=['factor','anios','filas','TB_JSON']); display(escala); escala.to_csv(OUT/'escala.csv',index=False)
print('RAM de mediciones muestra MB:',m.memory_usage(deep=True).sum()/1e6)

# Indicadores diarios y número de usuarios con dato.
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

indicadores=h.groupby('fecha').agg(pasos=('pasos_reportados','mean'),calorias_recetas=('calorias_recetas_registradas','mean'),calorias_reloj=('calorias_wearable_reportadas','mean'),n_pasos=('pasos_reportados','count'),n_recetas=('calorias_recetas_registradas','count'),n_reloj=('calorias_wearable_reportadas','count')).reset_index()
indicadores.to_csv(OUT/'indicadores.csv',index=False); display(indicadores)
# Período de referencia: 17 al 20 de diciembre.
corte=pd.Timestamp('2007-12-21'); ref=indicadores.loc[indicadores.fecha<corte,['pasos','calorias_recetas','calorias_reloj']].mean()
fig,axes=plt.subplots(3,1,figsize=(10,9),layout='constrained')
for ax,col,titulo in zip(axes,['pasos','calorias_recetas','calorias_reloj'],['Pasos medios por usuario-día observado','Calorías medias de comidas registradas','Calorías medias reportadas por wearable']):
    ax.plot(indicadores.fecha,indicadores[col],marker='o'); ax.axhline(ref[col],linestyle='--',label='Referencia 17–20 dic'); ax.axvline(corte,linestyle=':',label='Inicio contraste'); ax.set_title(titulo); ax.legend()
fig.savefig(OUT/'dashboard.png',dpi=150); plt.close(fig)
shutil.make_archive('E3_resultados','zip',OUT)

