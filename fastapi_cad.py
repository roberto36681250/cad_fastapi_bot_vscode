from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List

import os

API_KEY = os.getenv("API_KEY", "CHANGE_ME")

app = FastAPI(title="Coach CAD UTI")

def na_corrigido(na: float, glic: float) -> float:
    return float(na + 1.6 * ((glic - 100.0) / 100.0))

def anion_gap(na: float, cl: float, hco3: float) -> float:
    return float(na - (cl + hco3))

def ag_corrigido(ag: float, alb: float) -> float:
    return float(ag + 2.5 * (4.0 - alb))

def osmol_efetiva(na: float, glic: float) -> float:
    return float(2.0 * na + glic / 18.0)

def auth_or_401(auth: Optional[str]):
    expected = f"Bearer {API_KEY}"
    if auth != expected:
        raise HTTPException(status_code=401, detail="unauthorized")

class BasicosIn(BaseModel):
    peso_kg: float = Field(..., gt=20, lt=250)
    glicemia_mg_dl: float
    k_meq_l: float
    na_meq_l: float
    cl_meq_l: float
    hco3_meq_l: float
    ph: float
    albumina_g_dl: float = 4.0
    fosforo_mg_dl: Optional[float] = None

class BasicosOut(BaseModel):
    na_corrigido: float
    ag: float
    ag_corr: float
    osm_eff: float
    deficit_hidrico_l: float
    alerts: List[str] = []

@app.post("/cad/calcular", response_model=BasicosOut)
def calcular(inp: BasicosIn, authorization: Optional[str] = Header(None)):
    auth_or_401(authorization)
    ag = anion_gap(inp.na_meq_l, inp.cl_meq_l, inp.hco3_meq_l)
    out = BasicosOut(
        na_corrigido = round(na_corrigido(inp.na_meq_l, inp.glicemia_mg_dl), 2),
        ag = round(ag, 2),
        ag_corr = round(ag_corrigido(ag, inp.albumina_g_dl), 2),
        osm_eff = round(osmol_efetiva(inp.na_meq_l, inp.glicemia_mg_dl), 1),
        deficit_hidrico_l = round(inp.peso_kg * 0.10, 2),
        alerts = []
    )
    if inp.k_meq_l < 3.3:
        out.alerts.append("bloquear_insulina_k_abaixo_3_3")
    return out

class PlanoInsulinaIn(BaseModel):
    peso_kg: float
    k_meq_l: float
    glicemia_mg_dl: float

class PlanoInsulinaOut(BaseModel):
    bloquear_insulina: bool
    bolus_u: Optional[float] = None
    taxa_u_h: Optional[float] = None
    manutencao_u_h: Optional[float] = None
    dextrose_trigger_mg_dl: int
    recomendacao: str

@app.post("/cad/plano-insulina", response_model=PlanoInsulinaOut)
def plano_insulina(inp: PlanoInsulinaIn, authorization: Optional[str] = Header(None)):
    auth_or_401(authorization)
    if inp.k_meq_l < 3.3:
        return PlanoInsulinaOut(
            bloquear_insulina = True,
            dextrose_trigger_mg_dl = 250,
            recomendacao = "corrigir potassio antes de iniciar insulina"
        )
    bolus = round(0.1 * inp.peso_kg, 2)
    taxa = round(0.1 * inp.peso_kg, 2)
    manut = round(0.03 * inp.peso_kg, 2)
    return PlanoInsulinaOut(
        bloquear_insulina = False,
        bolus_u = bolus,
        taxa_u_h = taxa,
        manutencao_u_h = manut,
        dextrose_trigger_mg_dl = 250,
        recomendacao = "queda alvo 50 a 75 mg/dL por hora, reduzir taxa e iniciar SG ao atingir 200 a 250"
    )

class PotassioIn(BaseModel):
    k_meq_l: float

class PotassioOut(BaseModel):
    acao: str
    faixa: str
    dose: str
    bloquear_insulina: bool

@app.post("/cad/plano-potassio", response_model=PotassioOut)
def plano_potassio(inp: PotassioIn, authorization: Optional[str] = Header(None)):
    auth_or_401(authorization)
    if inp.k_meq_l < 3.3:
        return PotassioOut(acao="repor", faixa="<3.3", dose="20 a 40 mEq por hora EV", bloquear_insulina=True)
    if 3.3 <= inp.k_meq_l <= 5.2:
        return PotassioOut(acao="repor", faixa="3.3-5.2", dose="20 a 30 mEq por litro de fluido", bloquear_insulina=False)
    return PotassioOut(acao="monitorar", faixa=">5.2", dose="sem reposicao", bloquear_insulina=False)

class BicarbonatoIn(BaseModel):
    ph: float

class BicarbonatoOut(BaseModel):
    indicar: bool
    esquema: Optional[str] = None
    observacao: str

@app.post("/cad/plano-bicarbonato", response_model=BicarbonatoOut)
def plano_bicarbonato(inp: BicarbonatoIn, authorization: Optional[str] = Header(None)):
    auth_or_401(authorization)
    if inp.ph < 6.9:
        return BicarbonatoOut(indicar=True, esquema="HCO3 50 mEq em 400 ml SF 0,45 com 20 mEq KCl em 2 horas", observacao="usar somente em acidose grave")
    return BicarbonatoOut(indicar=False, esquema=None, observacao="ph igual ou acima de 6,9, evitar bicarbonato")

class ResolucaoIn(BaseModel):
    ph: float
    hco3_meq_l: float
    ag_normal: bool
    glicemia_mg_dl: float

class ResolucaoOut(BaseModel):
    resolvido: bool
    proxima_etapa: str

@app.post("/cad/check-resolucao", response_model=ResolucaoOut)
def check_resolucao(inp: ResolucaoIn, authorization: Optional[str] = Header(None)):
    auth_or_401(authorization)
    ok = inp.ph >= 7.3 and inp.hco3_meq_l >= 18 and inp.ag_normal and inp.glicemia_mg_dl < 200
    if ok:
        return ResolucaoOut(resolvido=True, proxima_etapa="iniciar insulina SC e manter EV por 2 horas antes de desligar EV")
    return ResolucaoOut(resolvido=False, proxima_etapa="manter protocolo, revisar metas e cálculos")
