# Trading Dashboard - Backtest pentru Stocks & Forex

Aplicație Python simplă cu dashboard web pentru backtesting strategii de trading pe stocks și forex.

## 🚀 Quick Start

### Instalare (Windows PowerShell)

#### Opțiunea 1: Python Standard Windows (RECOMANDAT)

```powershell
cd trading_dashboard

# Creează virtual environment
python -m venv venv

# Activează venv-ul
.\venv\Scripts\Activate.ps1

# Instalează dependențele
pip install -r requirements.txt

# Rulează aplicația
python app.py
```

#### Opțiunea 2: Folosind Scripturi Automate

```powershell
cd trading_dashboard

# Creează venv (dacă nu există)
python -m venv venv

# Rulează scriptul de instalare
.\install_deps.ps1

# Pornește aplicația
.\start.ps1
```

#### Opțiunea 3: MSYS2 Python (dacă folosești MSYS2)

**PROBLEMĂ:** MSYS2 Python poate avea probleme SSL la instalarea numpy/pandas.

**SOLUȚII:**

1. **Instalează numpy/pandas din MSYS2 pacman:**
   ```bash
   # În MSYS2 UCRT64 terminal
   pacman -S mingw-w64-ucrt-x86_64-python-numpy
   pacman -S mingw-w64-ucrt-x86_64-python-pandas
   pacman -S mingw-w64-ucrt-x86_64-python-pip
   
   # Apoi instalează restul din venv
   .\venv\bin\python.exe -m pip install Flask flask-cors yfinance requests python-dotenv
   ```

2. **Configurează SSL pentru MSYS2:**
   ```bash
   pacman -S ca-certificates
   # Sau configurează manual certificatele SSL
   ```

3. **Folosește Python standard Windows** (cea mai simplă soluție)

Deschide browser-ul la: **http://localhost:5000**

### Dacă întâmpini erori la instalare:

1. **Eroare "Cannot import 'setuptools.build_meta'":**
   ```powershell
   python -m pip install --upgrade setuptools wheel pip
   python -m pip install -r requirements.txt
   ```

2. **Eroare SSL cu numpy/pandas în MSYS2:**
   - Vezi soluțiile de mai sus pentru MSYS2
   - SAU folosește Python standard Windows (recomandat)

3. **Eroare "ModuleNotFoundError: No module named 'pandas'":**
   - Rulează `.\install_deps.ps1` pentru diagnosticare
   - Sau instalează manual: `pip install numpy pandas yfinance`

## 📋 Funcționalități

- ✅ Dashboard web simplu (HTML/CSS/JS)
- ✅ Suport pentru Stocks & Forex
- ✅ Încărcare date istorice gratuite (yfinance)
- ✅ Testare strategii multiple
- ✅ Rezultate complete cu statistici financiare
- ✅ Vizualizare grafică cu equity curve și trade signals
- ✅ Tabel detaliat cu toate trade-urile

## 📊 Strategii Disponibile

1. **SMA Crossover** - Golden Cross / Death Cross
2. **RSI Strategy** - Oversold/Overbought signals
3. **MACD Strategy** - MACD line crossover

## 🎯 Utilizare

1. Selectează tipul de piață (Stock sau Forex)
2. Introdu simbolul (ex: AAPL pentru stocks, EUR/USD pentru forex)
3. Alege strategia
4. Setează perioada de testare
5. Click pe "Rulează Backtest"
6. Vezi rezultatele complete!

## 📈 Statistici Calculate

- Total Return ($ și %)
- Final Equity
- Total Trades
- Win Rate
- Average Win / Average Loss
- Largest Win / Largest Loss
- Profit Factor
- Sharpe Ratio
- Max Drawdown
- Average Trade Duration
- Și multe altele...

## 🔧 Structură Aplicație

```
trading_dashboard/
├── app.py                  # Flask server principal
├── backtest.py            # Engine de backtesting
├── data_provider.py       # Încărcare date (stocks + forex)
├── strategies/            # Folder cu strategii
│   ├── __init__.py
│   ├── base.py           # Clasa de bază
│   ├── sma_cross.py      # SMA crossover
│   ├── rsi.py            # RSI
│   └── macd.py           # MACD
├── templates/
│   └── dashboard.html    # UI principal
├── static/
│   ├── style.css
│   └── app.js
└── requirements.txt
```

## 📝 Adăugare Strategie Nouă

1. Creează un fișier nou în `strategies/` (ex: `my_strategy.py`)
2. Moștenește din `BaseStrategy`
3. Implementează metodele:
   - `analyze(df, current_index)` - returnează acțiunea (buy/sell/hold)
   - `get_stop_loss(entry_price, direction)` - opțional
   - `get_take_profit(entry_price, direction)` - opțional
4. Adaugă strategia în `app.py` în `AVAILABLE_STRATEGIES`

## 🌐 Date Gratuite

- **Stocks**: Yahoo Finance (yfinance) - unlimited, gratuit
- **Forex**: Yahoo Finance (yfinance) - format: EUR/USD → EURUSD=X

## ⚙️ Parametri Backtest

- **Commission Rate**: 0.1% (default)
- **Slippage Rate**: 0.05% (default)
- **Position Size**: 100% din capital disponibil

## 📦 Dependențe

- Flask 3.0.0
- yfinance 0.2.32
- pandas 2.0.3
- numpy 1.24.3

## 🐛 Troubleshooting

**Eroare la încărcarea datelor:**
- Verifică că simbolul este corect
- Verifică conexiunea la internet
- Pentru forex, folosește formatul corect (EUR/USD)

**Backtest-ul nu rulează:**
- Verifică că datele de început și sfârșit sunt corecte
- Verifică că capitalul inițial > 0
- Verifică console-ul browser-ului pentru erori

## 📄 Licență

Această aplicație este creată pentru scopuri educaționale.

## 🎓 Note

- Rezultatele sunt pentru analiză istorică, nu garantează performanțe viitoare
- Comisioanele și slippage-ul sunt simulate
- Datele istorice pot avea diferențe față de datele reale de tranzacționare

