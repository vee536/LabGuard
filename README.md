# LabGuard - MySQL Edition

1. Start MySQL Server.
2. Open `schema.sql` in MySQL Workbench and execute it. It creates database `labguard_db` and three tables.
3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and enter your actual MySQL password. Never upload `secrets.toml` to GitHub.
4. In PowerShell, run:

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

The application provides equipment registration/deletion, monitoring readings, a trend chart, rule-based risk screening, maintenance history, and CSV exports. Reading data is manually entered; it is not a physical sensor feed or a validated machine-learning predictor.
