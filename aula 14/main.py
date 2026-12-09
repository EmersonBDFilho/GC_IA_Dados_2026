import unicodedata

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="API da Casa de Sucos 🥤")

FRUITYVICE_URL = "https://www.fruityvice.com/api/fruit"


# ---------- Tradução das frutas (inglês da Fruityvice -> português) ----------
EN_PARA_PT = {
    "apple": "Maçã",
    "apricot": "Damasco",
    "avocado": "Abacate",
    "banana": "Banana",
    "blackberry": "Amora",
    "blueberry": "Mirtilo",
    "cherry": "Cereja",
    "cranberry": "Cranberry",
    "dragonfruit": "Pitaya",
    "durian": "Durian",
    "feijoa": "Feijoa",
    "fig": "Figo",
    "gooseberry": "Groselha",
    "grape": "Uva",
    "guava": "Goiaba",
    "jackfruit": "Jaca",
    "kiwi": "Kiwi",
    "lemon": "Limão-siciliano",
    "lime": "Limão",
    "lychee": "Lichia",
    "mango": "Manga",
    "melon": "Melão",
    "orange": "Laranja",
    "papaya": "Mamão",
    "passionfruit": "Maracujá",
    "peach": "Pêssego",
    "pear": "Pera",
    "persimmon": "Caqui",
    "pineapple": "Abacaxi",
    "plum": "Ameixa",
    "pomegranate": "Romã",
    "pumpkin": "Abóbora",
    "raspberry": "Framboesa",
    "strawberry": "Morango",
    "tangerine": "Tangerina",
    "tomato": "Tomate",
    "watermelon": "Melancia",
}

# Apelidos aceitos além do nome principal (já sem acento, minúsculos)
APELIDOS_PT = {
    "mexerica": "tangerine",
    "bergamota": "tangerine",
    "poncan": "tangerine",
    "limao taiti": "lime",
    "limao siciliano": "lemon",
    "fruta do dragao": "dragonfruit",
    "maracuja": "passionfruit",
}


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos e sem espaços nas pontas. Ex: ' Maçã ' -> 'maca'."""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return sem_acento.strip().lower()


# Português normalizado -> inglês (aceita o nome em português ou o original em inglês)
PT_PARA_EN = {normalizar(pt): en for en, pt in EN_PARA_PT.items()}
PT_PARA_EN.update(APELIDOS_PT)


def para_ingles(nome: str) -> str:
    """Converte o nome informado (pt ou en) para o nome usado na Fruityvice."""
    chave = normalizar(nome)
    return PT_PARA_EN.get(chave, chave)  # se não conhece, tenta como veio


def para_portugues(nome_en: str) -> str:
    """Converte o nome vindo da Fruityvice para português."""
    return EN_PARA_PT.get(nome_en.lower(), nome_en)


# ---------- Modelos ----------
class SucoEntrada(BaseModel):
    nome: str
    frutas: list[str]
    descricao: str  # descrição do gosto


# "Banco de dados" em memória
sucos = {}


# ---------- Função auxiliar: consulta a Fruityvice ----------
def consultar_fruta(nome: str) -> dict:
    """Consulta a Fruityvice e devolve nome, calorias e açúcar em português."""
    nome_en = para_ingles(nome)

    try:
        resposta = requests.get(f"{FRUITYVICE_URL}/{nome_en}", timeout=10)
    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=503,
            detail="Não foi possível acessar a API Fruityvice no momento. Tente novamente mais tarde.",
        )

    if resposta.status_code == 404:
        raise HTTPException(
            status_code=404,
            detail=f"Fruta '{nome}' não encontrada. Verifique o nome (ex: banana, maçã, laranja, morango).",
        )

    if resposta.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail="Erro ao consultar a API Fruityvice.",
        )

    dados = resposta.json()
    nutricao = dados.get("nutritions", {})

    return {
        "nome": para_portugues(dados.get("name", nome_en)),
        "calorias": nutricao.get("calories"),
        "acucar": nutricao.get("sugar"),
    }


# ---------- Endpoints ----------
@app.get("/")
def inicio():
    return {"mensagem": "Bem-vindo à API da Casa de Sucos! Acesse /docs"}


# GET - consultar uma fruta (path parameter)
# Ex: /frutas/banana  ou  /frutas/maçã
@app.get("/frutas/{nome}")
def buscar_fruta(nome: str):
    return consultar_fruta(nome)


# POST - cadastrar um suco
@app.post("/sucos", status_code=201)
def criar_suco(suco: SucoEntrada):
    if not suco.frutas:
        raise HTTPException(
            status_code=400,
            detail="Informe pelo menos uma fruta para o suco.",
        )

    # Consulta todas as frutas (se alguma não existir, já levanta 404)
    informacoes = [consultar_fruta(fruta) for fruta in suco.frutas]

    # Considera 100 g de cada fruta
    total_calorias = sum(f["calorias"] for f in informacoes)
    total_acucar = sum(f["acucar"] for f in informacoes)

    novo_id = max(sucos.keys(), default=0) + 1
    sucos[novo_id] = {
        "id": novo_id,
        "nome": suco.nome,
        "frutas": [f["nome"] for f in informacoes],  # nomes em português
        "descricao": suco.descricao,
        "total_calorias": round(total_calorias, 2),
        "total_acucar": round(total_acucar, 2),
    }

    return sucos[novo_id]


# GET - listar todos os sucos
@app.get("/sucos")
def listar_sucos():
    return list(sucos.values())
