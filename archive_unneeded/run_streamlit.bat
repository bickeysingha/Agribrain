@echo off
"D:\Agri Brain\.venv\Scripts\python.exe" -m streamlit run "D:\Agri Brain\frontend_agri_brain.py" --server.port 8501 > "D:\Agri Brain\streamlit.log" 2> "D:\Agri Brain\streamlit_err.log"
