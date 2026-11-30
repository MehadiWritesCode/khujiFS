# Setup

Requires Python 3.11+ (developed on Windows 11, Python 3.12).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
pip install pytest pypdf fonttools sentence-transformers faiss-cpu numpy send2trash fastapi uvicorn httpx pywebview
```

If `Activate.ps1` is blocked: `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.
The first dense run downloads the embedding model (several hundred MB). The desktop window needs Microsoft Edge WebView2.
