Coach CAD UTI, FastAPI
1, crie venv, instale dependências, exporte API_KEY, rode uvicorn
2, teste os endpoints com curl
3, faça deploy em Render ou Docker

Local
  python -m venv .venv
  source .venv/bin/activate  macOS Linux  ou  .venv\Scripts\Activate.ps1  Windows
  pip install -r requirements.txt
  set API_KEY=SEU_TOKEN  Windows  ou  export API_KEY=SEU_TOKEN  macOS Linux
  uvicorn fastapi_cad:app --host 0.0.0.0 --port 8080
