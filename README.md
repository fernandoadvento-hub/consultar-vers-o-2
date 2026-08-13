1. Instalação
No Termux (Android)
bash



pkg update && pkg upgrade -y
pkg install python -y
No Linux (Debian/Ubuntu)
bash



sudo apt update && sudo apt install python3 -y
Salvar o script
Copie o código completo da resposta anterior e salve num arquivo chamado consultabr.py:

bash



nano consultabr.py        # cola o código, Ctrl+O salva, Ctrl+X sai
chmod +x consultabr.py    # dá permissão de execução
Teste se funcionou:

bash



python3 consultabr.py cpf 111.444.777-35
Saída esperada:




CPF      : 111.444.777-35
Situacao : VALIDO OK
2. Comandos um a um
🪪 CPF — valida e gera
bash



# validar um CPF (com ou sem pontuação)
python3 consultabr.py cpf 111.444.777-35
python3 consultabr.py cpf 12345678909

# gerar CPF válido (o argumento é a UF de emissão)
python3 consultabr.py cpf --gerar
python3 consultabr.py cpf --gerar SP
python3 consultabr.py cpf --gerar RJ
🏢 CNPJ — valida, gera e consulta a empresa
bash



# validar (só o algoritmo, offline)
python3 consultabr.py cnpj 19131243000197

# validar E consultar dados da empresa (nome, situação, sócios...) — precisa de internet
python3 consultabr.py cnpj 19131243000197
Esse CNPJ de exemplo existe (é o da BrasilAPI), então você verá um dump com:




CNPJ     : 19.131.243/0001-97
Situacao : VALIDO OK

>> Empresa 19.131.243/0001-97
  razao_social: FOCUS PARTICIPACOES LTDA
  ...
bash



# gerar um CNPJ válido para testes
python3 consultabr.py cnpj --gerar

# validar sem consultar a internet
python3 consultabr.py cnpj 19131243000197 --offline
⚠️ A consulta de CNPJ consome créditos da ReceitaWS no fallback (3/min). A BrasilAPI é o caminho principal e não tem esse limite.

🏦 Banco — código COMPE → nome
bash



# consultar pelo código
python3 consultabr.py banco 341        # Itaú
python3 consultabr.py banco 260        # Nubank
python3 consultabr.py banco 380        # PicPay

# listar bancos (todos ou filtrando por nome)
python3 consultabr.py banco --listar
python3 consultabr.py banco --listar nubank
python3 consultabr.py banco --listar itau
🚗 Placa — valida, converte, gera e consulta
Validação de formato e conversão Mercosul:

bash



# placa antiga
python3 consultabr.py placa ABC1234
# Placa    : ABC1234  [antiga]
# Mercosul : ABC1C34

# placa já no padrão Mercosul
python3 consultabr.py placa ABC1C34
# Placa    : ABC1C34  [mercosul]

# placa inválida dá erro
python3 consultabr.py placa A1B2C3D
# [!] Formato de placa invalido
Gerador de placas para teste:

bash



# uma placa antiga aleatória
python3 consultabr.py placa --gerar

# 5 placas Mercosul
python3 consultabr.py placa --gerar --mercosul --quantidade 5

# placas dentro da faixa real de séries de SP
python3 consultabr.py placa --gerar --uf SP
Consulta de dados do veículo (precisa de tokens APIBrasil):

bash



python3 consultabr.py placa ABC1234 --consultar
Se você não configurou os tokens, ele te mostra as instruções na tela.

📮 CEP — consulta endereço
bash



python3 consultabr.py cep 01310-100
python3 consultabr.py cep 01001000     # sem hífen também funciona
Saída:




>> CEP 01310-100
  cep      : 01310100
  state    : SP
  city     : São Paulo
  ...
💰 FIPE — preço de veículos
bash



# modo interativo (menus de marca → modelo → ano)
python3 consultabr.py fipe --interativo
📄 Saída JSON para automação
Qualquer comando aceita --json na frente, útil para scripts:

bash



python3 consultabr.py --json cpf 111.444.777-35
python3 consultabr.py --json cnpj 19131243000197
python3 consultabr.py --json banco 341
python3 consultabr.py --json placa --gerar --mercosul
python3 consultabr.py --json cep 01310100
3. Configurando a consulta de placa (APIBrasil)
Só a consulta de dados do veículo e débitos precisam de conta. O resto funciona sem nada.

Crie conta grátis em https://app.apibrasil.io
Menu Minhas APIs → API Placa Dados (plano free = 100 consultas/dia)
Copie o DeviceToken e o BearerToken
Exporte como variáveis de ambiente (no Termux, rode no mesmo terminal ou adicione ao ~/.bashrc):
bash



export APIBRASIL_DEVICE_TOKEN='seu_device_token_aqui'
export APIBRASIL_BEARER_TOKEN='seu_bearer_token_aqui'
Depois:

bash



python3 consultabr.py placa ABC1234 --consultar
💡 O --debitos (IPVA/multas) usa o mesmo login, mas esse recurso da APIBrasil é pago/"sob consulta" — se o endpoint mudar, ajuste com export APIBRASIL_URL_DEBITOS='nova_url'.

4. Dicas rápidas


Problema	Solução
command not found	use python3 (não python) ou rode pkg install python -y
Sem internet	só cpf, cnpj --offline, banco (fallback), placa --gerar e validação de placa funcionam
"Tokens não configurados"	veja a seção 3 acima
Cores estranhas no output	normal se você redirecionar para arquivo (> saida.txt)
Ajuda rápida	python3 consultabr.py -h ou python3 consultabr.py placa -h
Atalho opcional — para rodar só consultabr ... em vez de python3 consultabr.py ..., crie um alias:

bash



echo "alias consultabr='python3 $(pwd)/consultabr.py'" >> ~/.bashrc
source ~/.bashrc
consultabr cpf 111.444.777-35
Exemplo de sessão completa
bash



$ python3 consultabr.py cpf --gerar SP
[+] CPF gerado: 415.928.718-08

$ python3 consultabr.py banco 341
>> Banco 341
  code    : 341
  name    : BANCO ITAU UNIBANCO S.A.
  ispb    : 60701190
  _fonte  : BrasilAPI

$ python3 consultabr.py placa --gerar --uf SP --mercosul --quantidade 3
Placas geradas (formato Mercosul - faixa SP):
    1 GDC6H21
    2 GFA2J03
    3 GEK9B77

$ python3 consultabr.py cep 01310-100
>> CEP 01310-100
  cep      : 01310100
  state    : SP
  city     : São Paulo
  neighborhood : Bela Vista
  street   : Avenida Paulista
