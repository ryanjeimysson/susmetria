"""Gera o vídeo de até 1 min do dashboard SUSmetria.

Capturas do site publicado (Chrome headless), narração com a voz Luciana do macOS
e legendas desenhadas em HTML. Só usa agregados já públicos no dashboard.
Uso: python3 scripts/video/gerar_video.py  ->  entrega/SUSmetria_Video.mp4
"""
import html, json, pathlib, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
TMP = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "scripts/video/_tmp"
TMP.mkdir(parents=True, exist_ok=True)
SAIDA = RAIZ / "entrega/SUSmetria_Video.mp4"
SITE = "http://127.0.0.1:8765/"  # scripts/video/servidor.py (o Chrome gerenciado bloqueia o endereço público)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
VOZ, VELOC = "Luciana", 192
ESC = 1.2  # 1600x900 CSS -> 1920x1080

# (página, deslocamento vertical em px CSS, narração)
CENAS = [
    (None, 0, "SUSmetria: reinternação por insuficiência cardíaca no SUS."),
    ("visao", 0, "A Visão Geral acompanha 20.960 adultos internados por insuficiência cardíaca. "
                 "14,4% voltaram ao hospital em até 30 dias."),
    ("perfis", 1180, "Em Perfis, quem já tinha internado no ano anterior volta mais: 18,6% contra 11,9%."),
    ("trajetorias", 330, "Em Trajetórias, vemos que 42% voltam pela própria insuficiência cardíaca."),
    ("mapa", 80, "O Mapa compara os estados, com intervalo de confiança: de 12% no Nordeste a 16,5% no Sul."),
    ("preditiva", 0, "Na parte preditiva, o modelo testado em 2024 tem AUC de 0,58: "
                     "desempenho modesto, limite dos dados administrativos."),
    ("metodologia", 0, "Tudo é agregado, com grupos pequenos ocultos. SUSmetria: evidência para cuidar melhor depois da alta."),
]


def rodar(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duracao(arq):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", str(arq)],
                       capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def chrome(url, png, w, h, escala=1.0, transparente=False):
    cmd = [CHROME, "--headless=new", f"--user-data-dir={TMP / 'perfil'}", "--no-first-run", "--hide-scrollbars", "--disable-gpu", f"--screenshot={png}",
           f"--window-size={w},{h}", f"--force-device-scale-factor={escala}", "--virtual-time-budget=9000"]
    if transparente:
        cmd.append("--default-background-color=00000000")
    rodar(*cmd, url)


def legenda_html(texto, arq):
    arq.write_text(f"""<!doctype html><meta charset=utf-8><style>
html,body{{margin:0;background:transparent;width:1920px;height:1080px;font-family:Urbanist,'Helvetica Neue',sans-serif}}
.b{{position:absolute;left:50%;bottom:48px;transform:translateX(-50%);max-width:1560px;padding:22px 36px;
border-radius:22px;background:rgba(1,32,50,.92);color:#fff;font-size:40px;line-height:1.3;font-weight:600;text-align:center}}
</style><div class=b>{html.escape(texto)}</div>""")


def capa_html(arq):
    logo = (RAIZ / "web/src/logo.svg").as_uri()
    arq.write_text(f"""<!doctype html><meta charset=utf-8><style>
html,body{{margin:0;width:1920px;height:1080px;background:#012032;font-family:Urbanist,'Helvetica Neue',sans-serif;color:#fff}}
.c{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px}}
img{{width:760px}} h1{{margin:0;font-size:58px;font-weight:700;text-align:center}}
p{{margin:0;font-size:34px;color:#B4FA73}}</style>
<div class=c style="padding-bottom:180px"><img src="{logo}"><h1>Insuficiência cardíaca e reinternação em 30 dias</h1>
<p>Dashboard · dados de mundo real do SUS</p></div>""")


clipes = []
for i, (pag, y, fala) in enumerate(CENAS):
    aiff, png, leg = TMP / f"c{i}.aiff", TMP / f"c{i}.png", TMP / f"l{i}.png"
    rodar("say", "-v", VOZ, "-r", str(VELOC), "-o", str(aiff), fala)
    dur = duracao(aiff) + 0.35
    if pag is None:
        h = TMP / "capa.html"; capa_html(h)
        chrome(h.as_uri(), png, 1920, 1080)
        crop = "crop=1920:1080:0:0"
    else:
        chrome(f"{SITE}#/{pag}", png, 1600, y + 900, ESC)
        crop = f"crop=1920:1080:0:{int(y * ESC)}"
    lh = TMP / f"l{i}.html"; legenda_html(fala, lh)
    chrome(lh.as_uri(), leg, 1920, 1080, transparente=True)
    quadros = int(dur * 30) + 1
    clip = TMP / f"v{i}.mp4"
    filtro = (f"[0:v]{crop},scale=3840:2160,zoompan=z='1+0.035*on/{quadros}':x='iw/2-(iw/zoom/2)':"
              f"y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]")
    rodar("ffmpeg", "-y", "-framerate", "30", "-loop", "1", "-i", str(png), "-framerate", "30", "-loop", "1", "-i", str(leg), "-i", str(aiff),
          "-filter_complex", filtro, "-map", "[v]", "-map", "2:a", "-af", "apad", "-t", f"{dur:.2f}",
          "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", str(clip))
    clipes.append(clip)
    print(f"cena {i}: {dur:.1f}s")

lista = TMP / "lista.txt"
lista.write_text("".join(f"file '{c}'\n" for c in clipes))
rodar("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", "-movflags", "+faststart", str(SAIDA))
print(f"{SAIDA}  total {duracao(SAIDA):.1f}s")
