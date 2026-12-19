"""Publish only validated aggregate collection metadata, never ticks or secrets."""
import argparse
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

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--status", type=Path, default=Path("status.json"))
    p.add_argument("--template", type=Path, default=Path("docs/index.html"))
    p.add_argument("--out", type=Path, default=Path("public_site"))
    p.add_argument("--run-id", required=True)
    args = p.parse_args()
    clean = sanitize(json.loads(args.status.read_text()), args.run_id)
    page = render(args.template.read_text(), clean)
    # Refuse to package files from any pre-existing directory.
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "index.html").write_text(page, encoding="utf-8")
    (args.out / "status.json").write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
