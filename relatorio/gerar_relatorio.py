import json, os
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, Image,
                                PageBreak, KeepTogether, ListFlowable, ListItem, Preformatted, CondPageBreak)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from PIL import Image as PI

REPO = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
FIGD = REPO + "/figuras/"
URL = "https://github.com/isaac1406/redes-trabalho-2026-2"
F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", F + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DVM", F + "DejaVuSansMono.ttf"))
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

NAVY, TEAL = colors.HexColor("#14213d"), colors.HexColor("#0f766e")
LIGHT, GRAY, LINE = colors.HexColor("#eef4f4"), colors.HexColor("#5b6472"), colors.HexColor("#d5dbe1")
OK, WARN = colors.HexColor("#15803d"), colors.HexColor("#b45309")
TXT = colors.HexColor("#1f2937")
S = {
    "body": ParagraphStyle("body", fontName="DV", fontSize=9.6, leading=14, textColor=TXT, spaceAfter=5),
    "small": ParagraphStyle("small", fontName="DV", fontSize=8.2, leading=11.4, textColor=GRAY, spaceAfter=4),
    "h1": ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=19, textColor=NAVY, spaceBefore=8, spaceAfter=8,
                         keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=11.2, leading=15, textColor=TEAL, spaceBefore=9, spaceAfter=4,
                         keepWithNext=1),
    "q": ParagraphStyle("q", fontName="DVB", fontSize=9.8, leading=14, textColor=NAVY, spaceBefore=7, spaceAfter=3,
                        keepWithNext=1),
    "cell": ParagraphStyle("cell", fontName="DV", fontSize=8.3, leading=10.8, textColor=TXT),
    "cellb": ParagraphStyle("cellb", fontName="DVB", fontSize=8.3, leading=10.8, textColor=colors.white),
    "cap": ParagraphStyle("cap", fontName="DV", fontSize=8.2, leading=11.2, textColor=GRAY, alignment=TA_CENTER,
                          spaceBefore=3, spaceAfter=10),
    "code": ParagraphStyle("code", fontName="DVM", fontSize=7.8, leading=10.4, backColor=colors.HexColor("#f3f5f7"),
                           borderColor=LINE, borderWidth=0.5, borderPadding=6, spaceBefore=4, spaceAfter=10,
                           leftIndent=6, rightIndent=6),
    "box": ParagraphStyle("box", fontName="DV", fontSize=9.4, leading=13.6, textColor=TXT, backColor=LIGHT,
                          borderPadding=8, leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=12),
}


def P(t, s="body"):
    return Paragraph(t, S[s])


def code(t):
    return Preformatted(t.strip("\n"), S["code"])


def bullets(items):
    return ListFlowable([ListItem(P(i), leftIndent=12, value="•") for i in items], bulletType="bullet", start="•",
                        leftIndent=12, bulletFontName="DV", bulletFontSize=8)


def table(rows, widths, extra=None):
    data = [[c if not isinstance(c, str) else P(c, "cellb" if i == 0 else "cell") for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
          ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
          ("LEFTPADDING", (0, 0), (-1, -1), 4.5), ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
          ("BACKGROUND", (0, 0), (-1, 0), NAVY)]
    st += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f7f9fa")) for i in range(2, len(rows), 2)]
    t.setStyle(TableStyle(st + (extra or [])))
    return t


def fig(name, w_cm, caption):
    path = FIGD + name
    W, H = PI.open(path).size
    return KeepTogether([Image(path, width=w_cm * cm, height=w_cm * cm * H / W), P(caption, "cap")])


def n(x, d=1):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


p2 = json.load(open(REPO + "/resultados/p2_resumo.json"))
p2r = pd.read_csv(REPO + "/resultados/p2_rodadas.csv")
p4 = json.load(open(REPO + "/resultados/p4_resumo_reno-n2-B100.json"))
p4e = pd.read_csv(REPO + "/resultados/p4_eventos_reno-n2-B100.csv")
p5 = json.load(open(REPO + "/resultados/p5_resumo.json"))["reno"]
p5r = pd.read_csv(REPO + "/resultados/p5_rodadas.csv")
rc = p4["razao_ciclo"]
q20, q100 = p2["20"], p2["100"]
reg = p4e[p4e.fase == "regime"]
sinc = reg[reg.m == 2]
um = reg[reg.m == 1]


def on_page(c, doc):
    c.saveState()
    w, h = A4
    if doc.page == 1:
        c.setFillColor(NAVY)
        c.rect(0, h - 8.6 * cm, w, 8.6 * cm, fill=1, stroke=0)
        c.setFillColor(TEAL)
        c.rect(0, h - 8.75 * cm, w, 0.15 * cm, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("DV", 9.5)
        c.drawString(2 * cm, h - 1.6 * cm, "REDES DE COMPUTADORES · IC/UFRJ · 2026/2 · PROFS. DANIEL MENASCHÉ E HEUDSON MIRANDOLA")
        c.setFont("DVB", 20)
        c.drawString(2 * cm, h - 2.9 * cm, "Bufferbloat, controle de congestionamento")
        c.drawString(2 * cm, h - 3.8 * cm, "e a geometria da informação do AIMD")
        c.setFont("DV", 10.5)
        c.setFillColor(colors.HexColor("#cfe3e1"))
        c.drawString(2 * cm, h - 4.8 * cm, "Relatório final do trabalho — Partes 1 a 5 · Grupo 10")
        c.setFont("DV", 9.5)
        c.drawString(2 * cm, h - 5.6 * cm, "Isaac Maiolino Vianna (DRE 124023330) · Rafael Mello dos Santos (DRE 124016171)")
        c.drawString(2 * cm, h - 6.1 * cm, "Carlos Felipe dos Santos Pereira (DRE 124053979) · Felipe de Oliveira Alves Ferreira (DRE 124045471)")
        c.drawString(2 * cm, h - 6.6 * cm, "Rodrigo dos Reis Marques (DRE 123585711)")
        c.setFillColor(colors.white)
        c.setFont("DVB", 10)
        c.drawString(2 * cm, h - 7.7 * cm, "Repositório: " + URL)
        c.linkURL(URL, (2 * cm, h - 7.9 * cm, w - 2 * cm, h - 7.4 * cm), relative=0)
    else:
        c.setStrokeColor(LINE)
        c.setLineWidth(0.5)
        c.line(2 * cm, h - 1.35 * cm, w - 2 * cm, h - 1.35 * cm)
        c.setFont("DV", 7.8)
        c.setFillColor(GRAY)
        c.drawString(2 * cm, h - 1.15 * cm, "Trabalho de Redes 2026/2 — relatório final")
        c.drawRightString(w - 2 * cm, h - 1.15 * cm, URL.replace("https://", ""))
    c.setFont("DV", 7.8)
    c.setFillColor(GRAY)
    c.drawRightString(w - 2 * cm, 1.2 * cm, str(doc.page))
    c.restoreState()


OUT = REPO + "/relatorio/Relatorio_Final_Trabalho_Redes_2026-2.pdf"
doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                      title="Trabalho de Redes 2026/2 — relatório final", author="Grupo")
W = A4[0] - 4 * cm
doc.addPageTemplates([
    PageTemplate("first", [Frame(2 * cm, 2 * cm, W, A4[1] - 2 * cm - 9.6 * cm)], onPage=on_page, autoNextPageTemplate="rest"),
    PageTemplate("rest", [Frame(2 * cm, 2 * cm, W, A4[1] - 4 * cm)], onPage=on_page)])
st = []
A = st.append

# ======================================================================= resumo
A(P("Resumo", "h1"))
A(P(f"Medimos, no TCP Reno do kernel Linux 6.8 emulado no Mininet, o bufferbloat, a decomposição pitagórica "
    f"D<sub>IS</sub> = U + I e a lei de escala janela × perda, com 3 repetições por configuração (21 rodadas, nenhuma "
    f"descartada). Os principais números:"))
A(table([
    ["Parte", "Resultado medido", "Previsão"],
    ["2 — Bufferbloat", f"RTT médio {n(q20['rtt_medio'][0])} ± {n(q20['rtt_medio'][1])} ms (q = 20) contra "
     f"{n(q100['rtt_medio'][0])} ± {n(q100['rtt_medio'][1])} ms (q = 100), com a mesma vazão de "
     f"{n(q20['vazao_mbps'][0], 2)} Mb/s; RTT = 20 ms + ocupação/taxa com inclinação "
     f"{n(q100['ajuste_bytes_b'][0], 2)}", "buffer grande só aumenta o atraso"],
    ["3 — Aquecimento", "U(8,2) = U(4,1) = 0,4463; I(4,1) = 0,3863; U(λx) = U(x) com erro 1,3 × 10<super>−14</super>; "
     "U(1±u)/u² → 1", "contas do enunciado"],
    ["4 — Decomposição", f"D = U + I com erro 2,4 × 10<super>−15</super>; perda sincronizada mantém U (mediana "
     f"1,00, n = {len(sinc)}); entre eventos sincronizados U cai por <b>{n(rc['geo_sinc_ambos'], 2)} "
     f"[{n(rc['sinc_ic95'][0], 2)}; {n(rc['sinc_ic95'][1], 2)}]</b>; com todos os ciclos, "
     f"{n(rc['geo_entre_reps'], 2)} [{n(rc['ic95_entre_reps'][0], 2)}; {n(rc['ic95_entre_reps'][1], 2)}], porque "
     f"só ~1/3 das perdas é sincronizada (ŝ = 0,26–0,42)", "β² = 0,25 por ciclo com perdas sincronizadas"],
    ["5 — Leis de escala", f"inclinação {n(p5['b'], 3)} ± {n(p5['ic_b'], 3)}; <b>α̂ = {n(p5['alfa'], 2)} ± "
     f"{n(p5['ic_alfa'], 2)}</b>; constante {n(p5['const'], 2)} (R² = {n(p5['r2'], 4)})",
     "α = 2; Mathis: 1,22/√p"],
], [3.1, 10.2, 3.7]))
A(Spacer(1, 6))
A(P("<b>Leitura principal da Parte 4.</b> A geometria do AIMD vale no Linux evento a evento: o corte sincronizado "
    "não muda U, o aumento aditivo é exatamente igual para os dois fluxos, e entre perdas sincronizadas U encolhe pelo "
    "fator β² previsto. O que falha é a hipótese de sincronização: dois terços das perdas atingem um fluxo só, e cada "
    "uma delas injeta injustiça nova, de modo que U não decai geometricamente, mas flutua em torno de ~0,025.", "box"))

A(P("Como reproduzir", "h2"))
A(P(f"Tudo está no repositório <link href='{URL}' color='#0f766e'>{URL}</link> (licenças MIT para o código e "
    "CC-BY 4.0 para os dados). Em um Ubuntu 24.04:"))
A(code(f"""
git clone {URL} && cd redes-trabalho-2026-2
sudo ./setup/instalar.sh && sudo ./setup/verificar.sh     # ambiente (Parte 1)
sudo ./run_p2.sh      # Parte 2: 6 rodadas, ~22 min
sudo ./run_p4.sh      # Parte 4: 3 rodadas, ~8 min
sudo ./run_p5.sh      # Parte 5: 12 rodadas, ~45 min
./plot_all.sh         # regenera todos os graficos e tabelas (sem Mininet)
"""))
A(P("Para só refazer as análises e os gráficos com os nossos dados brutos basta Python 3 com numpy, pandas e "
    "matplotlib: <font face='DVM'>git clone</font> e <font face='DVM'>./plot_all.sh</font>. O README lista qual script "
    "gera cada figura. As tabelas intermediárias ficam em <font face='DVM'>resultados/</font>.", "small"))

# ======================================================================= parte 1
A(P("Parte 1 — Configuração", "h1"))
A(table([
    ["Item", "Valor"],
    ["Máquina", "VirtualBox 7.2.4 em Windows (i7-11390H, 8 processadores lógicos); VM com 4 vCPUs e 4 GB de RAM"],
    ["Sistema", "Ubuntu Server 24.04.5 LTS, kernel 6.8.0-155-generic"],
    ["Software", "Mininet 2.3.0, Open vSwitch, iperf 3.16, Python 3.12.3 (numpy, pandas, matplotlib)"],
    ["Kernel", "módulos sch_netem, sch_red e tcp_scalable; algoritmos reno, cubic, scalable; "
               "net.ipv4.tcp_no_metrics_save = 1 (permanente, em /etc/sysctl.d)"],
    ["Registro", "setup/ambiente.txt e, por rodada, metadata.json com versões, comandos tc, data e commit"],
], [3.0, 14.0]))
A(Spacer(1, 4))
A(P("O código fornecido (<font face='DVM'>ig_starter/</font>, commit 03413b9 de danielsadoc/trabalho-redes-ig) foi copiado "
    "para o repositório do grupo, para que o <font face='DVM'>metadata.json</font> registre o commit do nosso repositório. "
    "Cada parte tem um script (<font face='DVM'>run_p2.sh</font>, <font face='DVM'>run_p4.sh</font>, "
    "<font face='DVM'>run_p5.sh</font>) que retoma de onde parou e limpa o Mininet (<font face='DVM'>mn -c</font>) "
    "antes de cada rodada."))

# ======================================================================= parte 2
A(CondPageBreak(9 * cm))
A(P("Parte 2 — Bufferbloat e o dente de serra do Reno", "h1"))
A(P("Topologia h1 → s1 → s2 → r, gargalo de 1,5 Mb/s na saída s1→s2 com buffer de q pacotes, RTT de propagação "
    "de 20 ms, um fluxo Reno de 200 s, fila amostrada a cada 10 ms e 10 pings por segundo. Três repetições para "
    "cada q."))
A(table([
    ["Rodada", "RTT", "DP", "Máx", "Fila méd.", "Fila mín.", "Pico", "Vale", "V/P", "Período", "Vazão", "Load"],
    *[[r.rodada.replace("p2/", ""), n(r.rtt_medio), n(r.rtt_dp), n(r.rtt_max, 0), n(r.fila_media), str(int(r.fila_min_regime)),
       n(r.pico_medio), n(r.vale_medio), n(r.razao_vale_pico, 3), n(r.periodo_s, 2), n(r.vazao_mbps, 3), n(r.loadavg, 2)]
      for r in p2r.sort_values(["q", "rodada"]).itertuples()],
], [1.9, 1.6, 1.3, 1.4, 1.3, 1.1, 1.3, 1.3, 1.3, 1.4, 1.6, 1.0]))
A(P("RTT médio, desvio padrão (DP) e máximo do ping em ms; fila média e mínima em pacotes, fora dos 10 s iniciais; pico e "
    "vale da cwnd em pacotes, média sobre os cortes detectados (sem o slow start), e a razão vale/pico (V/P); período do "
    "dente de serra em s; vazão de dados úteis em Mb/s; load = loadavg da VM (4 CPUs) ao fim da rodada.", "small"))
A(Spacer(1, 4))
pair = Table([[[Image(FIGD + "p2-q20.png", width=8.3 * cm, height=8.3 * cm * 1230 / 1350),
                P("p2-q20.png (rep1): cwnd entre ~11 e ~22 pacotes, fila batendo em 20, RTT entre ~90 e ~175 ms.", "cap")],
               [Image(FIGD + "p2-q100.png", width=8.3 * cm, height=8.3 * cm * 1230 / 1350),
                P("p2-q100.png (rep1): cwnd entre ~48 e ~96 pacotes, dentes de ~29 s, RTT entre ~400 e ~770 ms.", "cap")]]],
             colWidths=[8.5 * cm, 8.5 * cm])
pair.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
A(pair)

A(P("2.1 — Onde ficam o buffer e o atraso", "q"))
A(P("Os comandos <font face='DVM'>tc</font> gravados no <font face='DVM'>metadata.json</font> mostram que o buffer de q "
    "pacotes fica na <b>interface s1-eth2, a saída s1→s2</b>: um <font face='DVM'>htb</font> com taxa de 1,5 Mb/s e, abaixo "
    "dele, uma fila folha <font face='DVM'>pfifo limit q</font>. O atraso de propagação é um <font face='DVM'>netem delay "
    "20 ms</font> na <b>saída do emissor, h1-eth0</b>. Motivo, nas nossas palavras: emissor e \"roteador\" rodam no mesmo "
    "kernel. Se o atraso não estivesse no emissor, um pacote parado na fila do gargalo continuaria contado no socket, e o "
    "TCP Small Queues limitaria o fluxo a poucos pacotes nessa fila: o buffer nunca encheria e não haveria perdas. O netem "
    "no emissor tira o pacote do socket ao enfileirá-lo, e a fila do gargalo passa a se comportar como a de um roteador "
    "de verdade."))
A(P("2.2 — RTT médio e relação com a ocupação da fila", "q"))
A(P(f"Com q = 20 o RTT médio do ping é <b>{n(q20['rtt_medio'][0])} ± {n(q20['rtt_medio'][1])} ms</b> (IC 95% entre "
    f"repetições) e o desvio padrão é {n(q20['rtt_dp'][0])} ms; com q = 100, <b>{n(q100['rtt_medio'][0])} ± "
    f"{n(q100['rtt_medio'][1])} ms</b> e {n(q100['rtt_dp'][0])} ms. A diferença (4,5 vezes, ~460 ms) é mais de 100 vezes "
    f"maior que a variação entre repetições."))
A(P("O atraso de fila é a ocupação dividida pela taxa de serviço: RTT ≈ 20 ms + (bytes na fila × 8) / 1,5 Mb/s, "
    "ou ~8 ms por pacote de 1500 bytes. Para conferir, juntamos cada ping à ocupação da fila no instante em que ele chegou "
    "ao gargalo (hora da resposta − RTT + 20 ms) e ajustamos uma reta:"))
A(table([
    ["", "q = 20", "q = 100"],
    ["Ajuste RTT = a + b × (ocupação/taxa)", f"a = {n(q20['ajuste_bytes_a'][0])} ms, b = {n(q20['ajuste_bytes_b'][0], 2)}",
     f"a = {n(q100['ajuste_bytes_a'][0])} ms, b = {n(q100['ajuste_bytes_b'][0], 2)}"],
    ["RTT médio durante o fluxo (medido)", f"{n(q20['rtt_medio_durante'][0])} ms", f"{n(q100['rtt_medio_durante'][0])} ms"],
    ["20 ms + ocupação média / taxa (previsto)", f"{n(q20['rtt_previsto_bytes'][0])} ms", f"{n(q100['rtt_previsto_bytes'][0])} ms"],
    ["Bytes por pacote na fila", f"{n(q20['bytes_por_pkt'][0], 0)}", f"{n(q100['bytes_por_pkt'][0], 0)}"],
    ["Pings acima de 20 + 8q ms", f"{n(100 * q20['frac_acima_teto'], 2)}% (teto 180 ms)", f"{n(100 * q100['frac_acima_teto'], 2)}% (teto 820 ms)"],
], [6.6, 5.2, 5.2]))
A(Spacer(1, 4))
A(fig("p2-rtt-fila.png", 15.5, "p2-rtt-fila.png: cada ping contra o atraso de fila no instante em que chegou ao gargalo. "
      "A reta tracejada é a previsão sem parâmetros livres."))
A(P(f"Com q = 100 a inclinação é {n(q100['ajuste_bytes_b'][0], 2)} e a previsão erra a média por 1,2%; o intercepto de "
    f"~26 ms inclui os 20 ms de propagação e, em média, meio pacote em transmissão (~4 ms). Com q = 20 a fila oscila a "
    f"cada ~1,7 s e a amostragem de 10 ms tem erro relativo maior, o que achata a reta (b = {n(q20['ajuste_bytes_b'][0], 2)}). "
    "A média de ~1405 bytes por pacote vem de ~7,5% de pings (98 bytes) misturados aos pacotes de dados (1514 bytes). "
    "Os poucos pings acima de 20 + 8q (máximo de 377 ms numa rodada) são picos isolados que não aparecem na fila: "
    "atribuímos ao escalonamento da VM. Todos os outros pings ficam na faixa prevista."))
A(P("2.3 — Pico e vale do dente de serra", "q"))
A(P(f"Com q = 20 o pico médio é <b>{n(q20['pico_medio'][0])} pacotes</b> contra BDP + q = 2,5 + 20 = 22,5, e com "
    f"q = 100 é <b>{n(q100['pico_medio'][0])}</b> contra 102,5. A razão vale/pico é <b>{n(q20['razao_vale_pico'][0], 3)}</b> "
    f"e <b>{n(q100['razao_vale_pico'][0], 3)}</b>, praticamente β = 1/2. A diferença de ~6 pacotes no q = 100 se explica "
    "pelos próprios pings: com 10 pings/s e ~0,75 s de espera, cerca de 7,5 vagas da fila estão ocupadas por pings quando "
    "ela enche (o mesmo 7,5% do tamanho médio dos pacotes). Descontando-os e somando o pacote que a janela cresce durante "
    "o RTT em que a perda é detectada, 2,5 + 100 − 7,5 + 1 ≈ 96, como medido. Na Parte 4 usamos c = BDP + B."))
A(P("2.4 — Por que buffer grande só aumenta o atraso", "q"))
A(P("O enlace já transmite a 1,5 Mb/s sempre que há pelo menos um pacote na fila. Pacotes a mais na fila não saem "
    "mais depressa, só esperam mais: a vazão fica igual (1,42 Mb/s de dados úteis nos dois casos, que é 1,5 Mb/s × 1448/1514 "
    "de cabeçalhos) e o RTT cresce 8 ms por pacote enfileirado. O Reno só reduz a janela quando perde um pacote, e com buffer "
    "grande a perda só acontece depois que a fila enche: o RTT alto é consequência da fila cheia, não o sinal que o Reno usa."))
A(P("Pela regra B = RTT · C, o menor buffer que mantém o gargalo ocupado é 1,5 Mb/s × 20 ms = 3750 bytes ≈ <b>2,5 pacotes</b>: "
    "logo depois do corte a janela cai à metade do pico e a fila precisa de reserva para cobrir esse vale. Nos dados, os dois "
    f"buffers são muito maiores que isso: a fila nunca esvazia em regime (mínimo de {int(p2r[p2r.q == 100].fila_min_regime.min())} "
    f"pacotes com q = 100 e de 1 a 6 com q = 20, nos raros cortes duplos) e a vazão é a mesma. Ou seja, q = 20 já dá a vazão "
    "máxima, e q = 100 acrescenta ~460 ms de atraso sem nenhum ganho."))

# ======================================================================= parte 3
A(CondPageBreak(9 * cm))
A(P("Parte 3 — Aquecimento teórico e computacional", "h1"))
A(P("3.1 — Exemplo da Seção 3 à mão e com o ig_metrics.py", "q"))
A(P("Com c = 10, n = 2 e x* = (5, 5). À mão: x = (8, 2) tem AM = 5 e GM = 4, logo U = 2 ln(5/4) = 0,446287; "
    "ρ = 10/10 = 1 e I = 0. Para x = (4, 1): AM = 2,5, GM = 2, U = 2 ln 1,25 = 0,446287 (igual) e ρ = 0,5, "
    "I = 2(0,5 − ln 0,5 − 1) = 0,386294. O <font face='DVM'>analise/parte3.py</font> confere com o "
    "<font face='DVM'>ig_metrics.py</font>:"))
A(table([
    ["x", "AM", "GM", "U", "ρ", "I", "U + I", "D<sub>IS</sub>(x ‖ x*) direto"],
    ["(8, 2)", "5", "4", "0,446287", "1", "0,000000", "0,446287", "0,446287"],
    ["(4, 1)", "2,5", "2", "0,446287", "0,5", "0,386294", "0,832581", "0,832581"],
], [1.8, 1.3, 1.3, 2.2, 1.2, 2.2, 2.2, 4.8]))
A(Spacer(1, 4))
A(P("<b>Invariância por escala.</b> Para λ > 0, AM(λx) = λ AM(x) e GM(λx) = (Π λx<sub>r</sub>)<super>1/n</super> = λ GM(x), "
    "então U(λx) = n log(λ AM / λ GM) = n log(AM/GM) = U(x). Numericamente, em 1000 sorteios (n de 2 a 5, λ de 0,01 a 100) "
    "o maior erro foi 1,3 × 10<super>−14</super>. Uma perda que atinge todos os fluxos faz x → βx: é uma mudança de escala, "
    "logo não muda U, só I (é o que se vê na passagem de (8, 2) para (4, 1))."))
A(P("3.2 — Por que a razão por ciclo é β² e não β", "q"))
A(P("Para x = (1 + u, 1 − u): AM = 1 e GM = √(1 − u²), logo U = −ln(1 − u²) = u² + u⁴/2 + ..."))
A(table([
    ["u", "U (ig_metrics.py)", "u²", "U / u²"],
    ["0,20", "0,04082199", "0,0400", "1,0205"],
    ["0,10", "0,01005034", "0,0100", "1,0050"],
    ["0,05", "0,00250313", "0,0025", "1,0013"],
], [2.5, 4.5, 3.0, 3.0]))
A(Spacer(1, 4))
A(P("Perto da reta justa, U ≈ u²: a injustiça se comporta como o quadrado de uma distância. Se a cada ciclo o desvio u "
    "encolhe por β, U encolhe por β². No Reno, β = 1/2 e a razão prevista é 0,25 por ciclo."))

# ======================================================================= parte 4
A(CondPageBreak(11 * cm))
A(P("Parte 4 — Medindo a decomposição pitagórica", "h1"))
A(P("Dois fluxos Reno, C = 10 Mb/s, RTT de propagação de 40 ms igual para os dois, B = 100 pacotes, fluxo 2 começando "
    "15 s depois do fluxo 1, 120 s após o início do último fluxo, 3 repetições. Usamos x<sub>r</sub> = cwnd<sub>r</sub>, "
    "μ = (1, 1) e c = BDP + B = 33,3 + 100 = 133,3 pacotes."))
A(P("Detecção das perdas (implementação de detect_backoffs)", "h2"))
A(P("Marcamos uma redução quando o <font face='DVM'>ssthresh</font> muda <b>ou</b> quando a cwnd desce (amostras seguidas "
    "sem subir) até menos de 80% do pico. A descida inteira conta como um evento, porque o PRR baixa a cwnd aos poucos "
    "ao longo de ~1 RTT; timeouts (cwnd ≤ 2) são contados à parte (não houve nenhum na Parte 4). A segunda regra foi "
    "necessária: nos nossos dados o <font face='DVM'>ssthresh</font> não muda quando a janela no corte repete a do corte "
    "anterior. Na Parte 2 com q = 20, em 84 a 96 dos ~120 cortes de cada rodada o ssthresh continua 11; só com o "
    "ssthresh detectaríamos 23 a 35. Reduções de fluxos diferentes a menos de 1 RTT medido (srtt médio de 137 ms) formam um "
    "<b>evento</b>; m é o número de fluxos atingidos."))
A(CondPageBreak(11 * cm))
A(P("4.1 — cwnd dos dois fluxos e eventos de perda", "q"))
A(fig("p4-cwnd-reno-n2-B100.png", 15.5, "p4-cwnd-reno-n2-B100.png (rep1): janelas, soma e c = 133 pacotes. Linhas "
      "vermelhas: eventos em que os dois fluxos cortam; cinza: um fluxo só."))
A(P(f"Os eventos são visíveis como as quedas da soma das janelas, sempre perto de c: a soma imediatamente antes das perdas "
    f"tem média de {n(reg.soma_antes.mean())} pacotes, 96% de c (mediana {n(reg.soma_antes.median(), 0)}). Em regime houve "
    f"{len(reg)} eventos nas 3 repetições, {len(sinc)} deles sincronizados (os dois fluxos cortam) e {len(um)} com um fluxo só."))
A(CondPageBreak(11 * cm))
A(P("4.2 — U(t), I(t), D<sub>IS</sub>(t) e a identidade", "q"))
A(fig("p4-decomp-reno-n2-B100.png", 15.5, "p4-decomp-reno-n2-B100.png (rep1): acima, U, I e D<sub>IS</sub>(x ‖ x*) em escala "
      "log, com U antes de cada evento (pontos); abaixo, I em escala linear e a amplitude prevista n(β − ln β − 1)."))
A(P("A identidade (1) vale nos dados com erro máximo de <b>2,4 × 10<super>−15</super></b> em todas as amostras das 3 "
    "repetições, ou seja, só arredondamento. I oscila entre ~0 (enlace cheio, logo antes da perda) e ~0,39 depois de "
    "um corte sincronizado, a amplitude n(β − ln β − 1) = 0,386 prevista: é o TCP sondando a banda. Depois de cortes de um "
    "fluxo só, I sobe menos (0,05 a 0,2), porque a soma cai menos da metade; o pico de ~0,7 em t ≈ 107 s vem de dois cortes "
    "isolados a 0,26 s um do outro."))
A(P("4.3 — U imediatamente antes e depois de cada perda", "q"))
A(table([
    ["Tipo de evento (regime, 3 repetições)", "Eventos", "U depois / U antes (mediana)", "Interpretação"],
    ["Os dois fluxos cortam (m = 2)", str(len(sinc)), f"{n(sinc.razao_UdUa.median(), 2)} (quartis "
     f"{n(sinc.razao_UdUa.quantile(.25), 2)}–{n(sinc.razao_UdUa.quantile(.75), 2)})", "previsão (i) vale: MD não muda U"],
    ["Só o fluxo MAIOR corta", str(int((um.cortou_maior == True).sum())),
     f"{n(um[um.cortou_maior == True].razao_UdUa.median(), 2)}", "U diminui"],
    ["Só o fluxo MENOR corta", str(int((um.cortou_maior == False).sum())),
     f"{n(um[um.cortou_maior == False].razao_UdUa.median(), 1)}", "U aumenta muito"],
], [5.4, 1.6, 4.4, 5.6]))
A(Spacer(1, 4))
A(P(f"\"Depois\" é o estado ao fim da recuperação: a janela mínima da descida de cada fluxo que cortou e a janela atual do "
    f"outro. Nos eventos sincronizados a razão fica em 1,00 (78% deles a menos de 10%): a previsão (i) da Seção 3 vale. "
    f"Quando falha, foi sempre porque <b>só um fluxo reduziu a janela</b>: 1 fluxo em {len(um)} dos {len(reg)} eventos "
    f"(68%). Um corte isolado não é mudança de escala; quem corta é o fluxo maior em {n(100 * (um.cortou_maior == True).mean(), 0)}% "
    f"desses casos, de acordo com a ideia de que um fluxo perde pacotes na proporção da sua taxa. O estimador ŝ = (m̄ − 1)/(n − 1) "
    f"(implementado em <font face='DVM'>sync_estimate</font>) dá ŝ = 0,26, 0,30 e 0,42 nas três repetições (Δ = 1 RTT); com "
    f"Δ entre 0,5 e 3 RTT fica entre 0,20 e 0,59."))
A(CondPageBreak(11 * cm))
A(P("4.4 — Razão U<sub>m+1</sub>/U<sub>m</sub> por ciclo", "q"))
A(fig("p4-ciclos-reno-n2-B100.png", 17.0, "p4-ciclos-reno-n2-B100.png: (esq.) U antes de cada evento nas 3 repetições e a "
      "previsão β²; (centro) razões por ciclo; (dir.) U<sub>m+1</sub> medido contra o previsto aplicando a MD medida e um "
      "aumento aditivo igual para os dois fluxos."))
A(P(f"Amostramos U imediatamente antes de cada evento. Ciclos limpos: depois que os dois fluxos saíram do slow start "
    f"(t ≈ 16,1 s nas 3 repetições) e enquanto U fica acima do piso de ruído (2w̄)<super>−2</super> ≈ 9 × 10<super>−5</super> "
    f"(w̄ ≈ 53 pacotes). Conseguimos <b>{rc['ciclos_limpos']} ciclos limpos</b> de {rc['ciclos_total']}. Como as razões se "
    f"multiplicam, usamos a média geométrica; o IC 95% é calculado em log, entre as médias das 3 repetições (t com 2 graus "
    f"de liberdade)."))
A(table([
    ["Conjunto de ciclos", "Ciclos", "Razão média (geométrica)", "IC 95%"],
    ["Todos os ciclos limpos (média das 3 repetições)", str(rc["ciclos_limpos"]), n(rc["geo_entre_reps"], 2),
     f"[{n(rc['ic95_entre_reps'][0], 2)}; {n(rc['ic95_entre_reps'][1], 2)}]"],
    ["Ciclos entre dois eventos sincronizados", str(rc["ciclos_sinc_ambos"]), n(rc["geo_sinc_ambos"], 2),
     f"[{n(rc['sinc_ic95'][0], 2)}; {n(rc['sinc_ic95'][1], 2)}]"],
    ["Previsão (perdas sincronizadas)", "—", "0,25", "—"],
], [7.6, 1.6, 4.0, 3.8]))
A(Spacer(1, 4))
A(P(f"<b>Com todos os ciclos, a previsão β² = 0,25 não se confirma</b>: a razão média é {n(rc['geo_entre_reps'], 2)} e o "
    f"intervalo inclui 1. U não decai geometricamente; depois do primeiro ciclo fica flutuando em torno de 0,025 (mediana "
    f"em regime), com razões individuais de 0,002 a 400. <b>Entre eventos sincronizados, a previsão se confirma</b>: as "
    f"{rc['ciclos_sinc_ambos']} razões dão {n(rc['geo_sinc_ambos'], 2)} [{n(rc['sinc_ic95'][0], 2)}; {n(rc['sinc_ic95'][1], 2)}], "
    f"com 0,25 dentro do intervalo, embora com poucos ciclos."))
A(P(f"A explicação está no painel da direita. Aplicando ao estado depois de cada evento o aumento aditivo igual para os "
    f"dois fluxos, até a soma medida antes do próximo evento, prevemos U<sub>m+1</sub> exatamente em {n(100 * rc['frac_previsto_exato'], 0)}% "
    f"dos {rc['n_previsto']} ciclos (correlação {n(rc['corr_log_previsto'], 2)} em log). Ou seja, o AI do Linux é o AI da "
    "teoria: os dois fluxos ganham 1 pacote por RTT. O que se afasta da teoria é o padrão das perdas: com perdas "
    "dessincronizadas, cada corte isolado do fluxo menor injeta injustiça nova, e o regime é um equilíbrio entre o AI, que "
    "aproxima os fluxos, e esses cortes. O transiente inicial também é curto: U cai de ~0,9 (t ≈ 15,9 s, fluxo 2 ainda "
    "em slow start) para 0,11–0,16 no evento seguinte, ~4 s depois, e a partir daí já está no nível de regime."))

# ======================================================================= parte 5
A(CondPageBreak(12 * cm))
A(P("Parte 5 — Leis de escala janela × perda", "h1"))
A(P("Um fluxo Reno, 50 Mb/s, RTT de 100 ms, buffer de 2000 pacotes, perda aleatória independente com netem na saída s1→s2 "
    "(<font face='DVM'>netem loss p% limit 2000</font>), 200 s por rodada, 4 valores de p e 3 repetições. O BDP é de 417 "
    "pacotes, bem acima das janelas medidas (vazão máxima de 10 Mb/s), então a perda aleatória é a única que limita a janela."))
A(fig("p5-scaling.png", 12.0, "p5-scaling.png: janela média (sem os 20 s iniciais) contra p em log-log, com IC 95% de 3 "
      "rodadas, o ajuste e a lei de Mathis 1,22/√p."))
A(P("5.1 — Janela média e α̂", "q"))
pts = pd.DataFrame(p5["pontos"])
A(table([
    ["p", "w̄ medida (média ± IC 95%)", "Mathis 1,22/√p", "Coef. de variação", "Reduções em 180 s", "Time-outs",
     "RTTs por rodada"],
    *[[["2 × 10<super>−4</super>", "1 × 10<super>−3</super>", "5 × 10<super>−3</super>", "2 × 10<super>−2</super>"][i],
       f"{n(r.w)} ± {n(r.ic)}", n(r.mathis), f"{n(100 * r.cv, 1)}%", f"{n(r.red, 0)} ({r.red_min}–{r.red_max})",
       n(r.to, 0), n(r.rtts, 0)] for i, r in enumerate(pts.itertuples())],
], [2.2, 3.3, 2.2, 2.1, 2.8, 1.8, 2.6]))
A(Spacer(1, 4))
A(P(f"O ajuste de log w̄ contra log p com as 12 rodadas dá inclinação <b>{n(p5['b'], 3)} ± {n(p5['ic_b'], 3)}</b> "
    f"(IC 95%, t com 10 graus de liberdade), logo <b>α̂ = −1/inclinação = {n(p5['alfa'], 2)} ± {n(p5['ic_alfa'], 2)}</b>, "
    f"com R² = {n(p5['r2'], 4)}. A previsão para o Reno, α = 2, está dentro do intervalo, e a constante "
    f"{n(p5['const'], 2)} [{n(p5['ic_const'][0], 2)}; {n(p5['ic_const'][1], 2)}] coincide com a de Mathis, 1,22. "
    "Em p = 2 × 10<super>−2</super>, com janela de ~9 pacotes, muitas perdas não geram 3 ACKs duplicados e viram timeout "
    "(13 a 20 por rodada, contados à parte); mesmo assim o ponto cai sobre a reta."))
A(P("5.2 — Número de eventos e precisão", "q"))
A(P(f"Cada ponto tem de ~31 (p = 2 × 10<super>−4</super>) a ~190 (p = 2 × 10<super>−2</super>) reduções por rodada, além dos "
    "timeouts. A precisão acompanha esse número: o coeficiente de variação entre repetições cai de 9,7% com ~31 eventos para "
    "3,4% com ~190, perto da escala 1/√(eventos). O ponto de menor p é o menos preciso e é o que mais pesa na incerteza da "
    "inclinação. Há um compromisso: para reduzir o erro de um ponto à metade é preciso ~4 vezes mais eventos, e a "
    "taxa de eventos cai com p, ~p · w̄ / RTT ∝ √p."))
A(P(f"Cada rodada tem ~1680 RTTs (180 s / ~108 ms de srtt). O <font face='DVM'>simula_aimd.py</font> usa 2 × 10<super>5</super> "
    f"RTTs por ponto, o equivalente a <b>~6 horas</b> de experimento por rodada aqui (2 × 10<super>5</super> × 108 ms), ou "
    "~72 horas para os 12 pontos. Mesmo com ~120 vezes menos RTTs, as 3 repetições de 200 s já dão α̂ com erro de ±5%."))

# ======================================================================= extras e sanidade
A(P("Sanidade, rodadas descartadas e limitações", "h1"))
A(bullets([
    "<b>Nenhuma rodada descartada.</b> As 21 rodadas passaram nas checagens (<font face='DVM'>analise/sanidade.py</font> e "
    "<font face='DVM'>sanidade_p5.py</font>): fila máxima igual ao buffer, vazão compatível com C e CPU abaixo de 80%.",
    "<b>CPU.</b> O loadavg ao fim das rodadas ficou entre 0,65 e 2,45 de 4 CPUs, exceto duas rodadas da Parte 4 (3,06 e 3,14). "
    "Nelas a vazão total (8,97 e 9,01 Mb/s de dados úteis, ~94% do teto de 9,56) bateu com as demais, então a CPU não foi o gargalo.",
    "<b>Vazão abaixo de C.</b> Medimos vazão de dados úteis (bytes_acked); 1448 bytes de dados em cada 1514 no enlace "
    "explicam 4,4% da diferença.",
    "<b>Pings.</b> Na Parte 2 os pings ocupam ~7,5% da fila do gargalo e baixam o pico da cwnd em ~6 pacotes com q = 100.",
    "<b>Limitações.</b> A cwnd é amostrada a cada 10 ms com ss (inteira) e a fila também a cada ~10 ms; o piso de ruído "
    "de U vem dessa discretização. Usamos 3 repetições (o mínimo); na Parte 4 só 9 ciclos ficaram entre eventos "
    "sincronizados, poucos para um intervalo estreito.",
]))
A(P("Extras (bônus)", "h2"))
A(bullets([
    "<b>B3.</b> Amplitude n(β − ln β − 1) de I: Reno (β = 0,5) 0,386 com n = 2 e 0,579 com n = 3; CUBIC (β = 0,7) 0,113 "
    "com n = 2 e 0,170 com n = 3. A medida na Parte 4 (picos de I de ~0,39 depois de cortes sincronizados) confere com o Reno, n = 2.",
    "<b>B4.</b> <font face='DVM'>analise/test_ig_metrics.py</font> verifica a identidade (11) em 1000 pontos aleatórios com "
    "erro máximo de 5,7 × 10<super>−14</super> (μ = 1) e 1,1 × 10<super>−13</super> (μ = (1, 1/4, 1/9)), as fórmulas do Apêndice A, "
    "U(λx) = U(x) e o detect_backoffs num dente de serra sintético.",
    "<b>B13 (parcial).</b> <font face='DVM'>sync_estimate</font> implementado e usado na pergunta 4.3 (ŝ = 0,26–0,42 com n = 2).",
]))

A(P("Declaração de contribuição", "h1"))
A(table([
    ["Integrante", "Contribuição"],
    ["Isaac Maiolino Vianna", "Montou o ambiente de experimentos, o repositório e os scripts de execução; rodou todas as "
     "rodadas das Partes 2, 4 e 5; organizou as análises, o relatório e os slides. Na apresentação, abre e explica "
     "o que foi medido."],
    ["Rafael Mello dos Santos", "Parte 2: análise do bufferbloat (perguntas 2.1 a 2.4) e conferência dos números de RTT, "
     "fila e janela. Apresenta a Parte 2."],
    ["Carlos Felipe dos Santos Pereira", "Parte 3 e início da Parte 4: contas do aquecimento (3.1 e 3.2), gráfico das "
     "janelas (4.1) e decomposição D = U + I (4.2). Apresenta 4.1 e 4.2."],
    ["Felipe de Oliveira Alves Ferreira", "Parte 4: detecção das perdas, análise dos eventos (4.3) e razão por ciclo (4.4). "
     "Apresenta 4.3 e 4.4."],
    ["Rodrigo dos Reis Marques", "Parte 5: lei de escala e estimativa de α (5.1 e 5.2), e as conclusões. Apresenta a "
     "Parte 5, as conclusões e o encerramento."],
], [5.0, 12.0]))
A(Spacer(1, 4))
A(P("Todos os integrantes revisaram o relatório e os slides."))
A(P("Declaração de uso de IA", "h1"))
A(P("O grupo usou ferramentas de inteligência artificial como apoio para escrever o código de análise, gerar os gráficos "
    "e revisar o texto deste relatório. Os experimentos foram rodados pelo grupo, e todos os números vêm dos dados brutos "
    "do repositório. O grupo revisou todo o conteúdo e se responsabiliza por ele."))
A(P("Referências", "h2"))
A(bullets([
    "Enunciado do Trabalho de Redes 2026/2 e código <font face='DVM'>ig_starter</font> (github.com/danielsadoc/trabalho-redes-ig).",
    "J. Gettys e K. Nichols, <i>Bufferbloat: Dark Buffers in the Internet</i>, ACM Queue, 2011.",
    "M. Mathis et al., <i>The macroscopic behavior of the TCP congestion avoidance algorithm</i>, 1997.",
    "D.-M. Chiu e R. Jain, <i>Analysis of the increase and decrease algorithms for congestion avoidance</i>, 1989.",
    "G. Appenzeller, I. Keslassy e N. McKeown, <i>Sizing router buffers</i>, ACM SIGCOMM 2004.",
    "Kurose e Ross, <i>Redes de Computadores e a Internet</i>, Seções 3.7 e 4.2.4.",
]))
doc.build(st)
print("ok", OUT)
