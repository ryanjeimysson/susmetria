"""Grupos clínicos de CID-10 (versão da final, definida pela mentoria antes de rodar a associação).

Mutuamente exclusivos e aplicados nesta ordem: o primeiro grupo que casar vence.
Uso: grupos do histórico de 365 dias = preditores; grupos do motivo da reinternação = só descrevem o desfecho.
Síndrome edemigênica é limitação declarada: o edema pode ser cardíaco, renal ou de volemia; o grupo reflete o
CID declarado no atendimento, não um esclarecimento diagnóstico que o registro não dá.
"""
import pandas as pd

# (nome curto, nome completo, códigos como texto, regra)
TABELA = [
    ("IC", "Insuficiência cardíaca", "I50, I11.0, I13.0, I13.2, I42–I43",
     lambda c3, c4: c3 in ("I50", "I42", "I43") or c4 in ("I110", "I130", "I132")),
    ("Edema", "Síndrome edemigênica", "J81, R60, E87.7, N17, N18–N19",
     lambda c3, c4: c3 in ("J81", "R60", "N17", "N18", "N19") or c4 == "E877"),
    ("Infecção", "Infecciosas", "A00–B99, J09–J22, J44.0, J85–J86, N10, N30.0, N39.0, L00–L08",
     lambda c3, c4: "A00" <= c3 <= "B99" or "J09" <= c3 <= "J22" or c4 == "J440" or c3 in ("J85", "J86", "N10")
     or c4 in ("N300", "N390") or "L00" <= c3 <= "L08"),
    ("DIC", "Coronariana", "I20–I25", lambda c3, c4: "I20" <= c3 <= "I25"),
    ("Arritmia", "Arritmias e condução", "I44–I49", lambda c3, c4: "I44" <= c3 <= "I49"),
    ("Valvopatia", "Valvopatias", "I05–I09, I34–I39", lambda c3, c4: "I05" <= c3 <= "I09" or "I34" <= c3 <= "I39"),
    ("HAS", "Hipertensão", "I10, I12, I15", lambda c3, c4: c3 in ("I10", "I12", "I15")),
    ("DM", "Diabetes e complicações", "E10–E14, E16.0–E16.2",
     lambda c3, c4: "E10" <= c3 <= "E14" or c4 in ("E160", "E161", "E162")),
    ("Sangramento", "Sangramento", "K92.0–K92.2, K25–K28 (.0, .2, .4, .6), I85.0, D62",
     lambda c3, c4: c4 in ("K920", "K921", "K922", "I850") or c3 == "D62"
     or ("K25" <= c3 <= "K28" and c4[3:4] in ("0", "2", "4", "6"))),
    ("AVC", "Cerebrovascular", "I60–I69, G45", lambda c3, c4: "I60" <= c3 <= "I69" or c3 == "G45"),
    ("TEV", "Tromboembolismo", "I26, I80–I82", lambda c3, c4: c3 == "I26" or "I80" <= c3 <= "I82"),
    ("DPOC", "DPOC", "J44 (exceto J44.0)", lambda c3, c4: c3 == "J44"),
]
NOMES = [t[1] for t in TABELA]
CURTO = {t[1]: t[0] for t in TABELA}


def grupo_clinico(cid):
    cid = str(cid).replace(".", "").strip().upper()
    c3, c4 = cid[:3], cid[:4]
    for _, nome, _, regra in TABELA:
        if regra(c3, c4):
            return nome
    return "Outros"


def agrupar(serie):
    """Aplica grupo_clinico a uma série grande (mapeia só os códigos distintos)."""
    unicos = pd.Series(serie.dropna().unique())
    return serie.map(dict(zip(unicos, unicos.map(grupo_clinico)))).fillna("Outros")


def tabela_publicada():
    return [{"ordem": i + 1, "grupo": nome, "curto": curto, "cids": cids} for i, (curto, nome, cids, _) in enumerate(TABELA)]


if __name__ == "__main__":
    testes = {"I500": "Insuficiência cardíaca", "I110": "Insuficiência cardíaca", "I119": "Outros", "J81": "Síndrome edemigênica",
              "N189": "Síndrome edemigênica", "J440": "Infecciosas", "J441": "DPOC", "A419": "Infecciosas", "I219": "Coronariana",
              "I48": "Arritmias e condução", "I350": "Valvopatias", "I10": "Hipertensão", "I13": "Outros", "E119": "Diabetes e complicações",
              "E161": "Diabetes e complicações", "E163": "Outros", "K250": "Sangramento", "K251": "Outros", "K921": "Sangramento",
              "I64": "Cerebrovascular", "G459": "Cerebrovascular", "I269": "Tromboembolismo", "I802": "Tromboembolismo",
              "E877": "Síndrome edemigênica", "N300": "Infecciosas", "N301": "Outros", "000": "Outros"}
    erros = {k: (grupo_clinico(k), v) for k, v in testes.items() if grupo_clinico(k) != v}
    print("ok" if not erros else erros)
