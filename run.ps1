param(
    [ValidateSet('api', 'ui')]
    [string]$Mode = 'api'
)

$ErrorActionPreference = 'Stop'

if (!(Test-Path .venv)) {
    py -3.11 -m venv .venv
}

. .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if ($Mode -eq 'ui') {
    python -m streamlit run ui/streamlit_app.py --server.address 127.0.0.1 --server.port 8501
} else {
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
}
