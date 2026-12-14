"""Gera os insumos do vídeo Remotion: capturas do dashboard e narração (voz Luciana).

Precisa do servidor local rodando: python3 scripts/video/servidor.py
(o Chrome gerenciado bloqueia o endereço público; o servidor repassa /api/ ao site publicado).
Saída: public/*.png, public/*.wav e src/cenas.json
"""
import json, pathlib, subprocess, tempfile

AQUI = pathlib.Path(__file__).resolve().parent
PUB = AQUI / "public"
PUB.mkdir(exist_ok=True)
SITE = "http://127.0.0.1:8765/"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PERFIL = tempfile.mkdtemp()

# id, página, altura da captura (px CSS, largura 1600), rolagem de/até (px CSS), fala, destaque
CENAS = [
    ("abertura", None, 0, 0, 0,
     "SUSmetria: reinternação por insuficiência cardíaca no SUS, com dados de mundo real.", ""),
    ("visao", "visao", 1300, 0, 300,
     "Acompanhamos 20.960 adultos na primeira internação por insuficiência cardíaca, em 2023 e 2024. "
     "14,4% voltaram ao hospital em até 30 dias.", "14,4% reinternam em 30 dias"),
    ("perfis", "perfis", 1700, 0, 780,
     "Em Perfis, quem já tinha internado no ano anterior volta mais: 18,6% contra 11,9%.", "18,6% × 11,9%"),
    ("trajetorias", "trajetorias", 1300, 0, 330,
     "Em Trajetórias, vemos que 42% voltam pela própria insuficiência cardíaca.", "42% voltam pela própria IC"),
    ("mapa", "mapa", 1300, 0, 120,
     "O Mapa compara estados com intervalo de confiança: de 12% no Nordeste a 16,5% no Sul.", "Nordeste 12% · Sul 16,5%"),
    ("preditiva", "preditiva", 1400, 0, 450,
     "Na parte preditiva, o modelo testado em 2024 chegou a AUC de 0,58: "
     "desempenho modesto, que mostra o limite dos dados administrativos.", "AUC 0,58"),
    ("metodologia", "metodologia", 1000, 0, 100,
     "Tudo é agregado, com grupos pequenos ocultos. "
     "SUSmetria: evidência para cuidar melhor depois da alta.", ""),
]


def rodar(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duracao(arq):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(arq)],
                       capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


saida = []
for cid, pag, altura, de, ate, fala, destaque in CENAS:
    wav = PUB / f"{cid}.wav"
    rodar("say", "-v", "Luciana", "-r", "185", "--file-format=WAVE", "--data-format=LEI16@48000", "-o", str(wav), fala)
    if pag:
        rodar(CHROME, "--headless=new", f"--user-data-dir={PERFIL}", "--no-first-run", "--hide-scrollbars",
              f"--screenshot={PUB / (cid + '.png')}", f"--window-size=1600,{altura}",
              "--force-device-scale-factor=1.2", "--virtual-time-budget=9000", f"{SITE}#/{pag}")
    d = duracao(wav)
    saida.append(dict(id=cid, imagem=f"{cid}.png" if pag else None, altura=round(altura * 1.2),
                      de=round(de * 1.2), ate=round(ate * 1.2), fala=fala, destaque=destaque, segundos=round(d, 2)))
    print(f"{cid}: {d:.1f}s")

(AQUI / "src").mkdir(exist_ok=True)
(AQUI / "src/cenas.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1))
print("total fala:", round(sum(c["segundos"] for c in saida), 1))
