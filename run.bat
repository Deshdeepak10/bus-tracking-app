@echo off
echo Installing dependencies...
pip install -r requirements.txt

echo Starting the Real-Time Bus Tracking System...
python app.py

pause