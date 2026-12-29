"""Confere os números do README a partir dos CSV.   Na raiz: python -m pytest -q"""
from pathlib import Path
import pandas as pd

D = Path(__file__).resolve().parents[1] / "data"
it = pd.read_csv(D / "itens.csv")
ev = pd.read_csv(D / "evolucao_mensal.csv")
ob = pd.read_csv(D / "obras.csv")

def test_base_tem_8_obras_e_265_itens():
    assert it.obra.nunique() == 8 and len(it) == 265 and len(ob) == 8

def test_saldo_e_orcado_menos_real():
    assert (it.saldo - (it.orcado - it.custo_real)).abs().max() < 1e-6

def test_itens_somam_a_obra():
    soma = it.groupby("obra")[["orcado", "custo_real"]].sum()
    o = ob.set_index("obra")
    assert (soma.orcado - o.orcado).abs().max() < 1 and (soma.custo_real - o.custo_real).abs().max() < 1

def test_total_fechou_8_3_abaixo():
    assert round(it.saldo.sum() / it.orcado.sum(), 3) == 0.083

def test_46_por_cento_dos_itens_acima():
    assert round(it.situacao.isin(["Estourou", "Não orçado"]).mean(), 2) == 0.46

def test_3_4_do_erro_em_dinheiro_e_preco():
    p, q = it.efeito_preco.abs().sum(), it.efeito_quantidade.abs().sum()
    assert round(p / (p + q), 2) == 0.74

def test_efeitos_fecham_o_saldo_onde_ha_quantidade():
    ok = it.qtd_orcada.notna() & it.qtd_real.notna() & (it.qtd_orcada > 0)
    dif = (it.efeito_preco + it.efeito_quantidade - it.saldo)[ok].abs()
    assert dif.max() < 1  # preço + quantidade = saldo, item a item

def pareto():
    e = (-it.saldo[it.saldo < 0]).sort_values(ascending=False)
    antes = (e.cumsum() / e.sum()).shift(fill_value=0)
    return e, antes

def test_itens_que_somam_80_do_estouro():
    e, antes = pareto()
    assert (antes < 0.8).sum() == 40 and len(e) == 122  # 40 de 122 itens com estouro

def test_classe_a_soma_cerca_de_80():
    e, antes = pareto()
    assert 0.80 <= e[antes < 0.8].sum() / e.sum() < 0.82

def test_cpi_no_ultimo_mes():
    ult = ev.sort_values("mes").groupby("obra").tail(1)
    assert round(ult.ev_acum.sum() / ult.ac_acum.sum(), 2) == 1.10

def test_custo_do_mes_nunca_e_negativo():
    # acumulado que cai de um mês para o outro seria erro de dado
    ev2 = ev.sort_values(["obra", "mes_n"])
    assert (ev2.groupby("obra").ac_acum.diff().dropna() >= -1e-6).all()

def test_estouro_e_sobra():
    estouro = -it.saldo[it.saldo < 0].sum()
    sobra = it.saldo[it.saldo > 0].sum()
    e, antes = pareto()
    assert round(estouro / 1e6, 2) == 2.50 and round(sobra / 1e6, 2) == 3.55
    assert round(e[antes < 0.8].sum() / 1e6, 1) == 2.0

def test_terraplenagem_tem_o_maior_saldo_negativo():
    assert it.groupby("grupo").saldo.sum().idxmin() == "Terraplenagem"
