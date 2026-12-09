# API da Casa de Sucos

Este projeto é uma API feita em Python com FastAPI para uma casa de sucos. Com ela dá para consultar frutas, montar sucos e ver quantas calorias e quanto açúcar cada suco tem. Os dados nutricionais não são guardados aqui: a API busca tudo na Fruityvice (https://www.fruityvice.com/), uma API pública de frutas, e usa essas informações nos cálculos.

## Como a aplicação funciona

Existem três rotas principais.

A rota `GET /frutas/{nome}` consulta uma fruta na Fruityvice e devolve só o nome, as calorias e o açúcar, com os campos em português. Dá para pesquisar tanto em português quanto em inglês, com ou sem acento. Como a Fruityvice só entende inglês, a própria API faz a tradução do nome antes de consultar e traduz de volta na resposta. Assim, `maçã` vira `apple` na consulta e volta como `Maçã`.

A rota `POST /sucos` cadastra um suco. Ela recebe o nome do suco, uma lista de frutas e uma descrição do gosto. Para cada fruta da lista, a API consulta a Fruityvice e depois soma as calorias e o açúcar, considerando 100 g de cada fruta. O suco é guardado com esses totais e com os nomes das frutas em português.

A rota `GET /sucos` lista todos os sucos cadastrados, já com os valores nutricionais.

Os sucos ficam guardados só na memória, então a lista volta vazia sempre que o servidor é reiniciado.

## Tratamento de erros

Se uma fruta não for encontrada, a API responde com o código 404 e uma mensagem amigável. Num cadastro de suco, se qualquer fruta da lista não existir, o suco não é salvo. Além disso, a API responde 400 quando o suco é cadastrado sem nenhuma fruta, e 503 quando a Fruityvice está fora do ar ou sem conexão. Um corpo de requisição inválido gera um 422, que é a validação automática do FastAPI.

## Como executar

Você precisa do Python 3.10 ou mais novo. Com o projeto baixado, abra o terminal dentro da pasta e rode:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

No Linux ou no macOS, a ativação do ambiente virtual é `source venv/bin/activate`.

## Exemplos

Consultar uma fruta em `GET /frutas/banana` devolve algo assim:

```json
{
  "nome": "Banana",
  "calorias": 96,
  "acucar": 17.2
}
```

Para cadastrar um suco em `POST /sucos`, envie:

```json
{
  "nome": "Suco Tropical",
  "frutas": ["banana", "laranja"],
  "descricao": "Doce e refrescante, com toque cítrico"
}
```

A resposta traz o suco com um `id`, as frutas em português e os totais de calorias e açúcar, que são a soma dos valores das duas frutas.

Se você pedir uma fruta que não existe, como em `GET /frutas/abacaxizinho`, a resposta é um 404 com esta mensagem:

```json
{
  "detail": "Fruta 'abacaxizinho' não encontrada. Verifique o nome (ex: banana, maçã, laranja, morango)."
}
```

## Testes no Swagger

Os prints dos testes feitos na página `/docs` estão na pasta `evidencias`. Foram testados a consulta de uma fruta, o cadastro de um suco, a listagem dos sucos, o erro 404 ao consultar uma fruta inexistente e o erro 404 ao cadastrar um suco com uma fruta inválida.
