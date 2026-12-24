# HemoLink 360

HemoLink 360 is an educational blood-bank management demonstration built with Streamlit.
It uses fictional data only and does not perform medical compatibility calculations.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit.

## Deploy on Streamlit Community Cloud

1. Upload this project to a GitHub repository.
2. Open Streamlit Community Cloud and choose **Create app**.
3. Select the repository and set the main file path to `app.py`.
4. Deploy.

The project should contain these important files:

- `app.py` - Streamlit application entry point
- `requirements.txt` - Python dependencies
- `.streamlit/config.toml` - Theme and server configuration
- `hemolink_data.json` - Optional starting JSON data
