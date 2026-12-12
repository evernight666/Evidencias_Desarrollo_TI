const content = document.getElementById("content");
const title = document.getElementById("page-title");
const names = {inicio:"Resumen general",regresion:"Análisis de regresión",clasificacion:"Modelo de clasificación",clustering:"Segmentación de clientes"};
document.addEventListener("click", e => {
  const btn = e.target.closest("[data-page]");
  if (!btn) return;
  const page = btn.dataset.page;
  document.querySelectorAll(".nav-btn").forEach(x=>x.classList.toggle("active",x.dataset.page===page));
  title.textContent = names[page];
  if(page==="inicio") renderHome(); else loadPage(page);
});
function renderHome(){
  content.innerHTML = `<div class="welcome"><div><span class="eyebrow">BIENVENIDO</span><h2>Analiza tus datos con Machine Learning.</h2><p>Selecciona un módulo para entrenar modelos, evaluar resultados y visualizar los datos de entrenamiento y prueba.</p></div><div class="welcome-art">ML</div></div><div class="cards"><button class="module-card" data-page="regresion"><span class="card-icon blue">⌁</span><h3>Regresión</h3><p>Relaciones entre variables, predicciones y métricas.</p><b>Ver análisis →</b></button><button class="module-card" data-page="clasificacion"><span class="card-icon green">◎</span><h3>Clasificación</h3><p>Predicción de aprobación de créditos.</p><b>Ver análisis →</b></button><button class="module-card" data-page="clustering"><span class="card-icon purple">◉</span><h3>Clustering</h3><p>Segmentación de clientes con K-Means.</p><b>Ver análisis →</b></button></div>`;
}
async function loadPage(page){
  content.innerHTML='<div class="panel loading">Procesando los datos y entrenando los modelos…</div>';
  try{
    const res=await fetch(`/api/${page}`);
    const data=await res.json();
    if(!res.ok) throw new Error(data.detail||"No se pudo procesar el dataset.");
    if(page==="regresion") renderRegression(data);
    if(page==="clasificacion") renderClassification(data);
    if(page==="clustering") renderClustering(data);
  }catch(err){content.innerHTML=`<div class="error"><b>No se pudo cargar el análisis</b><p>${escapeHtml(err.message)}</p><p>Verifica que los CSV estén dentro de backend/datasets y tengan los nombres de columnas indicados.</p></div>`;}
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function metricCards(obj){return `<div class="metrics">${Object.entries(obj).map(([k,v])=>`<div class="metric"><small>${k.toUpperCase()}</small><strong>${v}</strong></div>`).join("")}</div>`;}
function table(rows){if(!rows.length)return "";const cols=Object.keys(rows[0]);return `<div style="overflow:auto"><table class="data-table"><thead><tr>${cols.map(c=>`<th>${c}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${cols.map(c=>`<td>${typeof r[c]==="boolean"?(r[c]?"Sí":"No"):r[c]}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;}
function renderRegression(data){
 let html=`<div class="section-card"><h2>Regresión lineal</h2><p>Cuatro parejas de variables. Cada análisis utiliza 70% para entrenamiento y 30% para prueba (random_state=42).</p><div class="tabs" id="reg-tabs">${data.regresiones.map((r,i)=>`<button class="tab ${i===0?'active':''}" data-i="${i}">${r.x} → ${r.y}</button>`).join("")}</div><div id="reg-detail"></div></div>`;
 content.innerHTML=html;
 const show=i=>{document.querySelectorAll("#reg-tabs .tab").forEach(b=>b.classList.toggle("active",+b.dataset.i===i));const r=data.regresiones[i];document.getElementById("reg-detail").innerHTML=`<p><b>Correlación de Pearson:</b> ${r.correlacion} · ${r.conclusion}</p><p class="muted">Registros: ${r.n} | Entrenamiento: ${r.train_n} | Prueba: ${r.test_n} | Ecuación: y = ${r.ecuacion.pendiente}x + ${r.ecuacion.intercepto}</p><h3>Entrenamiento</h3>${metricCards(r.train)}<h3>Prueba</h3>${metricCards(r.test)}<div id="reg-chart" class="chart"></div><h3>Tabla de prueba (primeros registros)</h3>${table(r.tabla_test)}<h3>Regresión polinómica grado 2</h3><p class="muted">Train MAE: ${r.polinomica.train.mae} · Train R²: ${r.polinomica.train.r2} | Test MAE: ${r.polinomica.test.mae} · Test R²: ${r.polinomica.test.r2}</p><div id="degree-chart" class="chart"></div><p class="muted">El menor RMSE de prueba entre los grados 1 a 10 corresponde al grado ${r.mejor_grado}. Compara la curva de entrenamiento y prueba para detectar sobreajuste.</p>`;Plotly.newPlot("reg-chart",[{x:r.grafico.x_train,y:r.grafico.y_train,mode:"markers",name:"Entrenamiento",type:"scatter"},{x:r.grafico.x_test,y:r.grafico.y_test,mode:"markers",name:"Prueba",type:"scatter"},{x:r.grafico.line_x,y:r.grafico.line_y,mode:"lines",name:"Recta lineal",type:"scatter"},{x:r.grafico.line_x,y:r.grafico.poly_y,mode:"lines",name:"Curva polinómica",type:"scatter"}],{title:`${r.x} vs ${r.y}`,xaxis:{title:r.x},yaxis:{title:r.y},margin:{t:45}},{responsive:true});Plotly.newPlot("degree-chart",[{x:r.grados.map(x=>x.grado),y:r.grados.map(x=>x.rmse_train),mode:"lines+markers",name:"RMSE entrenamiento"},{x:r.grados.map(x=>x.grado),y:r.grados.map(x=>x.rmse_test),mode:"lines+markers",name:"RMSE prueba"}],{title:"Comparación del RMSE por grado",xaxis:{title:"Grado polinómico"},yaxis:{title:"RMSE"},margin:{t:45}},{responsive:true});};
 document.getElementById("reg-tabs").addEventListener("click",e=>{const b=e.target.closest("[data-i]");if(b)show(+b.dataset.i)});show(0);
}
function renderClassification(d){
 content.innerHTML=`<div class="section-card"><h2>Clasificación: aprobación de créditos</h2><p>Regresión logística con estandarización. Variables: ${d.features.join(", ")}. Objetivo: ${d.objetivo}.</p><p class="muted">Registros: ${d.registros} | Train: ${d.train_n} (70%) | Test: ${d.test_n} (30%)</p><h3>Métricas de entrenamiento</h3>${metricCards(d.train)}<h3>Métricas de prueba</h3>${metricCards(d.test)}<div class="panel"><h3>Matriz de confusión · conjunto de prueba</h3><div id="confusion" class="chart"></div><p class="muted">Filas: clase real. Columnas: clase predicha.</p></div><h3>Comparación de predicciones de prueba</h3>${table(d.tabla_test)}<p class="muted">${d.conclusion}</p></div>`;
 Plotly.newPlot("confusion",[{z:d.matriz_confusion,x:d.etiquetas.map(String),y:d.etiquetas.map(String),type:"heatmap",colorscale:"Blues",showscale:true}],{xaxis:{title:"Predicción"},yaxis:{title:"Valor real"},margin:{t:20}},{responsive:true});
}
function renderClustering(d){
 content.innerHTML=`<div class="section-card"><h2>Clustering: segmentación de clientes</h2><p>K-Means con variables estandarizadas. El algoritmo aprende con entrenamiento y asigna el conjunto de prueba a los centroides.</p><div class="metrics"><div class="metric"><small>GRUPOS ELEGIDOS</small><strong>${d.k}</strong></div><div class="metric"><small>CLIENTES</small><strong>${d.registros}</strong></div><div class="metric"><small>TRAIN</small><strong>${d.train_n}</strong></div><div class="metric"><small>TEST</small><strong>${d.test_n}</strong></div></div><p>Silhouette entrenamiento: <b>${d.silhouette_train}</b> · Silhouette prueba: <b>${d.silhouette_test??"No calculable con los grupos presentes"}</b></p><div id="cluster-chart" class="chart"></div><h3>Perfil de los segmentos</h3>${table(d.perfiles)}<p class="muted">${d.conclusion}</p></div>`;
 const groups=[...new Set(d.puntos.map(p=>p.grupo))];
 const traces=groups.map(g=>{const p=d.puntos.filter(x=>x.grupo===g);return {x:p.map(x=>x.ingreso),y:p.map(x=>x.puntaje),mode:"markers",type:"scatter",name:`Grupo ${g}`,text:p.map(x=>`Cliente ${x.id}<br>Visitas: ${x.visitas}<br>${x.conjunto}`),hoverinfo:"text+x+y"}});
 Plotly.newPlot("cluster-chart",traces,{title:"Segmentos de clientes",xaxis:{title:"Ingreso anual (miles)"},yaxis:{title:"Puntaje de gasto"},margin:{t:45}},{responsive:true});
}
