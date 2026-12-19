"""Publish only validated aggregate collection metadata, never ticks or secrets."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

SYMBOLS = ("1HZ10V", "1HZ25V", "1HZ50V", "1HZ75V", "1HZ100V")
SOURCE = "API PUBLICA - coleta historica"
START = "<!-- REAL_STATUS_BEGIN -->"
END = "<!-- REAL_STATUS_END -->"
REPO = "https://github.com/alefvia/Synthetic-Intelligence-Lab"

def checked_int(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("Invalid integer")
    return value

def sanitize(data, run_id):
    if data.get("source") != SOURCE or data.get("errors") != []:
        raise ValueError("Only successful public historical collections may publish")
    if not re.fullmatch(r"[0-9]+", str(run_id)):
        raise ValueError("Invalid run ID")
    end = checked_int(data["end_utc_epoch"], 1)
    if end % 1800 or end > 4102444800:
        raise ValueError("Invalid window end")
    markets = data["markets"]
    if len(markets) != len(SYMBOLS) or {m["symbol"] for m in markets} != set(SYMBOLS):
        raise ValueError("Unexpected market set")
    clean = []
    for m in markets:
        blocks = checked_int(m["blocks"])
        ticks = checked_int(m["ticks"])
        missing = checked_int(m["missing"])
        coverage = m["coverage_24h"]
        if type(coverage) not in (int, float) or not 0 <= coverage <= 100 or ticks + missing != blocks * 1800:
            raise ValueError("Inconsistent collection totals")
        if coverage > (ticks / 86400 * 100) + 0.0051:
            raise ValueError("Coverage exceeds available ticks")
        clean.append(dict(symbol=m["symbol"], blocks=blocks, ticks=ticks,
                          missing=missing, coverage_24h=round(coverage, 2)))
    return dict(source=SOURCE, end_utc_epoch=end, run_id=str(run_id),
                markets=sorted(clean, key=lambda m: SYMBOLS.index(m["symbol"])),
                errors_count=0)

def br(value):
    return f"{value:,}".replace(",", ".")

def render(template, data):
    if template.count(START) != 1 or template.count(END) != 1 or template.index(START) >= template.index(END):
        raise ValueError("Template must have exactly one status region")
    markets = data["markets"]
    utc = datetime.fromtimestamp(data["end_utc_epoch"], timezone.utc)
    brt = utc.astimezone(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y, %H:%M BRT")
    rows = "".join(f"<tr><td>{m['symbol']}</td><td>{br(m['ticks'])}</td><td>{br(m['blocks'])}</td><td>{br(m['missing'])}</td><td>{m['coverage_24h']:.2f}%</td></tr>" for m in markets)
    rows = re.sub(r"([0-9]+)\.([0-9]{2})%", r"\1,\2%", rows)
    section = f'''<section><h2>Coleta real — última janela publicada</h2>
<p>Janela encerrada em <time datetime="{utc.isoformat()}">{brt}</time>. Resumo agregado gerado após a última coleta bem-sucedida; não é uma transmissão ao vivo. Dados brutos não são publicados.</p>
<p id="freshness" class="notice"></p>
<div class="grid"><article><small>Ticks reais persistidos</small><strong>{br(sum(m["ticks"] for m in markets))}</strong></article><article><small>Blocos gravados</small><strong>{br(sum(m["blocks"] for m in markets))}</strong></article><article><small>Mercados</small><strong>{len(markets)}</strong></article><article><small>Falhas nessa coleta</small><strong>{data["errors_count"]}</strong></article></div>
<div class="scroll"><table><tr><th>Mercado</th><th>Ticks acumulados</th><th>Blocos</th><th>Ausentes nos blocos</th><th>Cobertura (24h)</th></tr>{rows}</table></div>
<p>Os ticks e blocos acumulados podem abranger mais de 24h. A cobertura considera somente a janela de 24h encerrada acima. Ausência de falhas não significa cobertura integral. Nenhum resultado comprova vantagem financeira.</p>
<p><a href="{REPO}/actions/runs/{data["run_id"]}">Evidência da coleta</a> · <a href="{REPO}/actions/workflows/collect.yml">Histórico de execuções</a> · <a href="status.json">Resumo JSON</a></p>
<script>if(Date.now()/1000-{data["end_utc_epoch"]}>5400)document.getElementById("freshness").textContent="Atenção: esta janela terminou há mais de 90 minutos. Confira o histórico de execuções.";</script></section>'''
    return template.split(START, 1)[0] + START + section + END + template.split(END, 1)[1]

STUDY_START="<!-- STUDY_STATUS_BEGIN -->"
STUDY_END="<!-- STUDY_STATUS_END -->"
STUDY_SOURCE="API PUBLICA - SOMENTE PESQUISA"

def sanitize_study(report):
    from market_study import FAMILIES, CAP_QUOTES
    if report.get("version")!="1.3" or report.get("source")!=STUDY_SOURCE:
        raise ValueError("Invalid study source")
    state=report["state"]
    if state not in ("VERIFICADO","PARCIAL","BLOQUEADO"): raise ValueError("Invalid study state")
    stamp=checked_int(report["generated"],1)
    if stamp>4102444800: raise ValueError("Invalid study date")
    markets=report["markets"]
    if not isinstance(markets,list) or len(markets)>11: raise ValueError("Invalid catalogue size")
    seen=set()
    clean=[]
    for m in markets:
        symbol=m["symbol"]
        if not isinstance(symbol,str) or not re.fullmatch(r"[A-Za-z0-9_]{2,30}",symbol) or symbol in seen or m["family"] not in FAMILIES or m["state"] not in ("VERIFICADO","FALHA"):
            raise ValueError("Invalid catalogue entry")
        seen.add(symbol)
        n=checked_int(m["all_types"]); digital=checked_int(m["digital_types"])
        if digital>n or n>200: raise ValueError("Invalid catalogue counts")
        clean.append({k:m[k] for k in ("symbol","family","state","digital_types","all_types")})
    quotes,matched,new=(report[k] for k in ("quotes","matched","new_quotes"))
    reference=report["neutral_reference_bp"]
    if state=="BLOQUEADO":
        if any(v is not None for v in (quotes,matched,new,reference)) or markets: raise ValueError("Invalid blocked study")
    else:
        quotes,matched,new=map(checked_int,(quotes,matched,new))
        if matched>quotes or new>quotes or quotes>CAP_QUOTES or new>10: raise ValueError("Invalid observation totals")
        if quotes==0 and reference is not None: raise ValueError("Missing source quotes")
        if quotes>0 and (type(reference) is not int or not -10000<=reference<=10000000): raise ValueError("Invalid reference")
    return dict(version="1.3",source=STUDY_SOURCE,generated=stamp,state=state,
                markets=clean,quotes=quotes,matched=matched,new_quotes=new,
                neutral_reference_bp=reference,failures=checked_int(report["failures"]))

def render_study(template,data):
    if template.count(STUDY_START)!=1 or template.count(STUDY_END)!=1 or template.index(STUDY_START)>=template.index(STUDY_END):
        raise ValueError("Invalid study anchors")
    def fmt(x): return "—" if x is None else br(x)
    reference=data["neutral_reference_bp"]
    label="—" if reference is None else f"{reference/100:+.2f}%".replace(".",",")
    date=datetime.fromtimestamp(data["generated"],timezone.utc).astimezone(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y, %H:%M BRT")
    rows="".join(f"<tr><td>{m['family']}</td><td>{m['symbol']}</td><td>{m['digital_types']}</td><td>{m['all_types']}</td><td>{m['state']}</td></tr>" for m in data["markets"])
    table=f"<div class='scroll'><table><tr><th>Família</th><th>Símbolo</th><th>Tipos digitais</th><th>Total de tipos</th><th>Estado</th></tr>{rows}</table></div>" if rows else "<p>Catálogo ainda indisponível nesta execução.</p>"
    section=f'''<section><h2>v1.3 — Pesquisa de mercados e preços</h2>
<p>Atualização: {date} · Estado: {data["state"]}. Consultas públicas, sem conta de corretora, sem ordens.</p>
<div class="grid"><article><small>Mercados consultados</small><strong>{len(data["markets"])}</strong></article><article><small>Cotações registradas</small><strong>{fmt(data["quotes"])}</strong></article><article><small>Amostras prospectivas pareadas</small><strong>{fmt(data["matched"])}</strong></article><article><small>Referência matemática com 50% de acertos</small><strong>{label}</strong></article></div>
<p class="notice">A referência pressupõe probabilidade fixa de 50% e usa preços registrados; não é desempenho observado, previsão ou recomendação. O pareamento didático usa um tick posterior à captura, não a liquidação de um contrato.</p>
{table}
<p>Um símbolo por família adicional, para descoberta de tipos disponíveis; preços experimentais apenas de paridade nos cinco mercados de 1 segundo. Nenhuma família é declarada lucrativa, e catálogo não confirma disponibilidade de contratação. Falhas neste ciclo: {data["failures"]}.</p><p><a href="study_status.json">Resumo de pesquisa JSON</a></p></section>'''
    return template.split(STUDY_START,1)[0]+STUDY_START+section+STUDY_END+template.split(STUDY_END,1)[1]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--status", type=Path, default=Path("status.json"))
    p.add_argument("--template", type=Path, default=Path("docs/index.html"))
    p.add_argument("--out", type=Path, default=Path("public_site"))
    p.add_argument("--run-id", required=True)
    p.add_argument("--study",type=Path,default=Path("study_status.json"))
    args = p.parse_args()
    clean = sanitize(json.loads(args.status.read_text()), args.run_id)
    page = render(args.template.read_text(), clean)
    try:
        study_clean=sanitize_study(json.loads(args.study.read_text()))
    except (OSError, ValueError, KeyError, TypeError):
        from market_study import blocked
        study_clean=sanitize_study(blocked())
    page=render_study(page,study_clean)
    import decision_view as dv
    try:
        decision=dv.sanitize(json.loads(Path("decision_status.json").read_text()))
        if decision["window_end"]!=clean["end_utc_epoch"]: raise ValueError("Wrong window")
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError):
        decision={"version":"1.4","source":dv.STUDY_SOURCE,"state":"BLOQUEADO"}
        print("::warning::Diagnóstico v1.4 indisponível ou rejeitado")
    page=dv.render(page,decision)
    script = (args.template.parent / "decision.js").read_bytes()
    version = hashlib.sha256(script).hexdigest()[:12]
    page = page.replace('src="decision.js"', f'src="decision.js?v={version}"')
    # Refuse to package files from any pre-existing directory.
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "decision.js").write_bytes(script)
    (args.out / "decision_status.json").write_text(json.dumps(decision,ensure_ascii=False),encoding="utf-8")
    (args.out / "index.html").write_text(page, encoding="utf-8")
    (args.out / "status.json").write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.out / "study_status.json").write_text(json.dumps(study_clean,ensure_ascii=False,indent=2),encoding="utf-8")

if __name__ == "__main__":
    main()

