"""Small self-contained reports: no CDN, accounts or frontend build step."""
import html
import json
from pathlib import Path

CSS = """
:root{--ink:#17343c;--muted:#586c72;--paper:#f3f5f1;--line:#d9e2da;--accent:#dce99d;--teal:#11766b}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.6 system-ui,sans-serif}
main{max-width:1180px;margin:auto;padding:30px 28px 60px}header{padding:22px 0 30px;border-bottom:1px solid var(--line);margin-bottom:24px}
.eyebrow{font-size:11px;letter-spacing:2px;text-transform:uppercase;color:var(--muted)}h1{font:normal 46px/1.1 Georgia,serif;max-width:850px;margin:15px 0}
h2{font:normal 27px/1.2 Georgia,serif;margin:0 0 13px}h3{font-size:16px}p{max-width:960px;overflow-wrap:anywhere}button,input,select{font:inherit}
button,.button{background:var(--ink);color:white;border:1px solid var(--ink);padding:9px 15px;border-radius:5px;cursor:pointer;text-decoration:none}
button.secondary{background:transparent;color:var(--ink)}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #367cbd;outline-offset:3px}
input,select{border:1px solid #b9cac1;border-radius:4px;background:white;padding:9px;color:var(--ink);max-width:100%}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:22px 0}.card,.panel{background:white;border:1px solid var(--line);border-radius:8px;padding:22px;min-width:0}
.card strong{display:block;font-size:28px;margin-top:8px;overflow-wrap:anywhere}.card span,.muted{color:var(--muted)}.card small{display:block;color:var(--muted)}
.panel{margin:18px 0}.notice{padding:14px 18px;border-left:3px solid var(--teal);background:#e5eee6}.warning{background:#fff0da;border-color:#a96e21}
.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}th{text-align:left;background:#f0f4ef;font-size:12px;color:var(--muted)}
td,th{padding:12px 10px;border-bottom:1px solid var(--line);vertical-align:top}th.num,td.num{text-align:right;font-variant-numeric:tabular-nums}
.toolbar{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:18px 0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.gallery{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}.digit{background:#f5f7f1;border:1px solid var(--line);border-radius:6px;padding:12px;font-size:12px}
.digit img{width:100%;max-width:120px;image-rendering:pixelated;display:block;margin:auto auto 9px}.digit strong{display:block}
svg{max-width:100%;height:auto}.code,pre{background:#f1f4ef;padding:15px;border-radius:5px;overflow:auto;font-size:12px}
.badge{background:var(--accent);padding:3px 7px;border-radius:3px;white-space:nowrap;font-size:11px}a{color:var(--teal)}details{margin:15px 0}
footer{color:var(--muted);border-top:1px solid var(--line);padding-top:20px;margin-top:30px;font-size:12px}.bar{display:flex;gap:10px;align-items:center;margin:12px 0}.bar span{width:150px;font-size:12px}.bar i{height:13px;background:var(--teal);display:block}
@media(max-width:760px){main{padding:20px 16px 40px}h1{font-size:36px}.cards{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}.gallery{grid-template-columns:repeat(3,1fr)}.panel{padding:17px}}
"""

JS = """
const D=JSON.parse(document.getElementById('report-data').textContent);
const E=(v)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const N=(v,n=2)=>v==null?'Not available':Number(v).toLocaleString('en-CA',{maximumFractionDigits:n});
function table(id,heads,rows){document.getElementById(id).innerHTML='<div class="table-wrap"><table><thead><tr>'+heads.map(x=>'<th>'+E(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+E(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';}
function cards(items){document.getElementById('cards').innerHTML=items.map(x=>'<section class="card"><span>'+E(x[0])+'</span><strong>'+E(x[1])+'</strong><small>'+E(x[2]||'')+'</small></section>').join('');}
document.getElementById('download').addEventListener('click',()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(D,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='analysis-evidence.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});
"""

def write_report(path, title, description, data, body, script=""):
    encoded=json.dumps(data,allow_nan=False).replace("<","\\u003c")
    source=data.get("source",{})
    if not isinstance(source,dict):source=data.get("data",{})
    url=source.get("url") or source.get("source") or data.get("source_url")
    attribution=source.get("attribution") or source.get("name") or "Dataset source"
    source_line=""
    if isinstance(url,str) and url.startswith("https://"):
        source_line="<p>Source: <a href='"+html.escape(url,quote=True)+"'>"+html.escape(attribution)+"</a>"
        if source.get("license"):source_line+=" · "+html.escape(source["license"])
        source_line+="</p>"
    text=("<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
          "<title>"+html.escape(title)+"</title><style>"+CSS+"</style><main><header>"
          "<p class='eyebrow'>Mohamed Barakat / Applied AI portfolio</p><h1>"+html.escape(title)+"</h1><p>"+html.escape(description)+"</p>"
          "<button id='download'>Download analysis evidence</button></header><div class='cards' id='cards'></div>"+body+
          "<footer>"+source_line+"Independent student project. Code, assumptions and reproducible outputs belong together.</footer></main>"
          "<script type='application/json' id='report-data'>"+encoded+"</script><script>"+JS+"\n"+script+"</script></html>")
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(text,encoding="utf-8")
