// Trading Dashboard - JavaScript

let equityChart = null;
let availableSymbols = {
    stock: [],
    forex: []
};

// Inițializare
document.addEventListener('DOMContentLoaded', function() {
    setupEventListeners();
    loadAvailableSymbols();
    setDefaultDates();
});

// Setează datele default
function setDefaultDates() {
    const today = new Date();
    const oneYearAgo = new Date(today);
    oneYearAgo.setFullYear(today.getFullYear() - 1);
    
    document.getElementById('endDate').value = today.toISOString().split('T')[0];
    document.getElementById('startDate').value = oneYearAgo.toISOString().split('T')[0];
}

// Setup event listeners
function setupEventListeners() {
    document.getElementById('runBacktest').addEventListener('click', runBacktest);
    document.getElementById('marketType').addEventListener('change', onMarketTypeChange);
    document.getElementById('symbol').addEventListener('input', onSymbolInput);
    document.getElementById('symbol').addEventListener('focus', showSymbolSuggestions);
    document.getElementById('symbol').addEventListener('blur', function() {
        setTimeout(() => hideSymbolSuggestions(), 200);
    });
    
    // Trades table controls
    document.getElementById('tradesFilter').addEventListener('change', function() {
        currentPage = 1;
        applyTradesFilters();
    });
    document.getElementById('tradesSort').addEventListener('change', function() {
        currentPage = 1;
        applyTradesFilters();
    });
    document.getElementById('tradesPageSize').addEventListener('change', function() {
        currentPage = 1;
        applyTradesFilters();
    });
    document.getElementById('prevPage').addEventListener('click', function() {
        if (currentPage > 1) {
            currentPage--;
            renderTradesPage();
        }
    });
    document.getElementById('nextPage').addEventListener('click', function() {
        const totalPages = Math.ceil(filteredTrades.length / pageSize);
        if (currentPage < totalPages) {
            currentPage++;
            renderTradesPage();
        }
    });
}

// Încarcă simbolurile disponibile
async function loadAvailableSymbols() {
    try {
        const stockResponse = await fetch('/api/symbols/stock');
        const stockData = await stockResponse.json();
        if (stockData.status === 'success') {
            availableSymbols.stock = stockData.symbols;
        }

        const forexResponse = await fetch('/api/symbols/forex');
        const forexData = await forexResponse.json();
        if (forexData.status === 'success') {
            availableSymbols.forex = forexData.symbols;
        }
    } catch (error) {
        console.error('Error loading symbols:', error);
    }
}

// Când se schimbă tipul de piață
function onMarketTypeChange() {
    const marketType = document.getElementById('marketType').value;
    const symbolInput = document.getElementById('symbol');
    
    // Setează un simbol default
    if (marketType === 'stock') {
        symbolInput.value = 'AAPL';
        symbolInput.placeholder = 'AAPL';
    } else {
        symbolInput.value = 'EUR/USD';
        symbolInput.placeholder = 'EUR/USD';
    }
    
    hideSymbolSuggestions();
}

// Când se scrie în câmpul simbol
function onSymbolInput() {
    const symbol = document.getElementById('symbol').value.toUpperCase();
    const marketType = document.getElementById('marketType').value;
    
    if (symbol.length > 0) {
        showSymbolSuggestions();
    } else {
        hideSymbolSuggestions();
    }
}

// Arată sugestiile pentru simboluri
function showSymbolSuggestions() {
    const symbol = document.getElementById('symbol').value.toUpperCase();
    const marketType = document.getElementById('marketType').value;
    const suggestionsDiv = document.getElementById('symbolSuggestions');
    const symbols = availableSymbols[marketType] || [];
    
    if (symbol.length === 0) {
        // Arată primele 10 simboluri
        displaySuggestions(symbols.slice(0, 10));
        return;
    }
    
    // Filtrează simbolurile
    const filtered = symbols.filter(s => s.toUpperCase().includes(symbol)).slice(0, 10);
    displaySuggestions(filtered);
}

function displaySuggestions(symbols) {
    const suggestionsDiv = document.getElementById('symbolSuggestions');
    suggestionsDiv.innerHTML = '';
    
    if (symbols.length === 0) {
        suggestionsDiv.classList.remove('show');
        return;
    }
    
    symbols.forEach(symbol => {
        const item = document.createElement('div');
        item.className = 'suggestion-item';
        item.textContent = symbol;
        item.addEventListener('click', () => {
            document.getElementById('symbol').value = symbol;
            hideSymbolSuggestions();
        });
        suggestionsDiv.appendChild(item);
    });
    
    suggestionsDiv.classList.add('show');
}

function hideSymbolSuggestions() {
    document.getElementById('symbolSuggestions').classList.remove('show');
}

// Rulează backtest-ul
async function runBacktest() {
    // Obține parametrii
    const marketType = document.getElementById('marketType').value;
    const symbol = document.getElementById('symbol').value.trim();
    const strategy = document.getElementById('strategy').value;
    const startDate = document.getElementById('startDate').value;
    const endDate = document.getElementById('endDate').value;
    const initialCapital = parseFloat(document.getElementById('initialCapital').value);
    const interval = document.getElementById('interval').value;
    
    // Validări
    if (!symbol) {
        showError('Te rugăm să introduci un simbol.');
        return;
    }
    
    if (!startDate || !endDate) {
        showError('Te rugăm să selectezi datele de început și sfârșit.');
        return;
    }
    
    if (startDate >= endDate) {
        showError('Data de început trebuie să fie înainte de data de sfârșit.');
        return;
    }
    
    if (initialCapital <= 0) {
        showError('Capitalul inițial trebuie să fie mai mare decât 0.');
        return;
    }
    
    // Arată loading
    showLoading();
    hideError();
    hideWarning();
    hideResults();
    
    // Pregătește request-ul
    const requestData = {
        market_type: marketType,
        symbol: symbol,
        strategy: strategy,
        start_date: startDate,
        end_date: endDate,
        initial_capital: initialCapital,
        interval: interval
    };
    
    try {
        const response = await fetch('/api/backtest', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestData)
        });
        
        const data = await response.json();
        
        if (data.status === 'error') {
            showError(data.message || 'Eroare la rularea backtest-ului.');
            hideLoading();
            return;
        }
        
        // Afișează rezultatele
        displayResults(data);
        
    } catch (error) {
        console.error('Error running backtest:', error);
        showError('Eroare de conexiune. Te rugăm să încerci din nou.');
    } finally {
        hideLoading();
    }
}

// Variabile globale pentru trades table
let allTrades = [];
let filteredTrades = [];
let currentPage = 1;
let pageSize = 50;
let sortBy = 'entry_time';

// Afișează rezultatele
function displayResults(data) {
    if (!data.results) {
        showError('Nu s-au primit rezultate.');
        return;
    }
    
    const results = data.results;
    
    // DEBUG - Salvează rezultatele pentru inspectare în console
    window.lastBacktestResults = results;
    console.log('Backtest Results:', results);
    
    // Afișează statistici
    displayStatistics(results.statistics, results.metadata);
    
    // Afișează diagnostics
    displayDiagnostics(results.diagnostics);
    
    // Afișează warning dacă există
    displayWarning(results.diagnostics, results.metadata);
    
    // Afișează price chart
    if (results.bars && results.bars.length > 0) {
        displayPriceChart(results.bars);
    }
    
    // Afișează graficul equity
    displayEquityChart(results.equity_curve, results.trades);
    
    // Afișează tabelul cu trade-uri (cu paginare și filtrare)
    allTrades = results.trades || [];
    currentPage = 1;
    applyTradesFilters();
    
    // Arată secțiunile
    showResults();
}

// Afișează warning banner
function displayWarning(diagnostics, metadata) {
    const warningBanner = document.getElementById('warningBanner');
    const warningText = document.getElementById('warningText');
    
    if (diagnostics && diagnostics.warning) {
        let warningMsg = diagnostics.warning;
        
        // Adaugă informații despre datele folosite
        if (metadata && metadata.used_start_date && metadata.used_end_date) {
            if (metadata.start_date !== metadata.used_start_date || metadata.end_date !== metadata.used_end_date) {
                warningMsg += ` Using date range: ${metadata.used_start_date} to ${metadata.used_end_date}.`;
            }
        }
        
        warningText.textContent = warningMsg;
        warningBanner.style.display = 'block';
    } else {
        warningBanner.style.display = 'none';
    }
}

// Afișează diagnostics
function displayDiagnostics(diagnostics) {
    if (!diagnostics) return;
    
    document.getElementById('diagProvider').textContent = diagnostics.provider || 'yfinance';
    document.getElementById('diagTotalBars').textContent = diagnostics.total_bars || 0;
    document.getElementById('diagBuySignals').textContent = diagnostics.buy_signals_count || 0;
    document.getElementById('diagSellSignals').textContent = diagnostics.sell_signals_count || 0;
    document.getElementById('diagExecutedTrades').textContent = diagnostics.executed_trades_count || 0;
    document.getElementById('diagInterval').textContent = diagnostics.interval || '-';
}

// Afișează statisticile
function displayStatistics(stats, metadata) {
    // Formatează valorile cu safe access
    const formatCurrency = (value) => {
        const num = parseFloat(value) || 0;
        if (num >= 0) {
            return `+$${num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
        }
        return `-$${Math.abs(num).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    };
    
    const formatPercent = (value) => {
        const num = parseFloat(value) || 0;
        if (num >= 0) {
            return `+${num.toFixed(2)}%`;
        }
        return `${num.toFixed(2)}%`;
    };
    
    // SAFE ACCESS cu defaults
    const totalReturn = parseFloat(stats?.total_return_percent) || 0;
    const finalEquity = parseFloat(metadata?.final_equity) || 0;
    const totalTrades = parseInt(stats?.total_trades) || 0;
    const winRate = parseFloat(stats?.win_rate) || 0;
    const avgWin = parseFloat(stats?.average_win) || 0;
    const avgLoss = parseFloat(stats?.average_loss) || 0;
    const profitFactor = parseFloat(stats?.profit_factor) || 0;
    const maxDrawdown = parseFloat(stats?.max_drawdown) || 0;
    const sharpeRatio = parseFloat(stats?.sharpe_ratio) || 0;
    const largestWin = parseFloat(stats?.largest_win) || 0;
    const largestLoss = parseFloat(stats?.largest_loss) || 0;
    const avgDuration = parseFloat(stats?.average_trade_duration) || 0;
    
    setStatValue('statTotalReturn', formatPercent(totalReturn), totalReturn >= 0);
    setStatValue('statFinalEquity', formatCurrency(finalEquity));
    setStatValue('statTotalTrades', totalTrades.toString());
    setStatValue('statWinRate', `${winRate.toFixed(2)}%`);
    setStatValue('statAvgWin', formatCurrency(avgWin));
    setStatValue('statAvgLoss', formatCurrency(avgLoss));
    setStatValue('statProfitFactor', profitFactor.toFixed(2));
    setStatValue('statMaxDrawdown', formatPercent(-maxDrawdown));
    setStatValue('statSharpeRatio', sharpeRatio.toFixed(2));
    setStatValue('statLargestWin', formatCurrency(largestWin));
    setStatValue('statLargestLoss', formatCurrency(largestLoss));
    setStatValue('statAvgDuration', `${avgDuration.toFixed(1)} zile`);
}

function setStatValue(id, value, isPositive = null) {
    const element = document.getElementById(id);
    element.textContent = value;
    
    if (isPositive !== null) {
        element.classList.remove('positive', 'negative');
        element.classList.add(isPositive ? 'positive' : 'negative');
    }
}

// Afișează graficul equity curve
function displayEquityChart(equityCurve, trades) {
    const ctx = document.getElementById('equityChart').getContext('2d');
    
    // SAFE ACCESS - verifică dacă există date
    if (!equityCurve || equityCurve.length === 0) {
        console.warn('No equity curve data available');
        return;
    }
    
    // Pregătește datele
    const labels = equityCurve.map(e => e?.timestamp || '');
    const equityData = equityCurve.map(e => parseFloat(e?.equity) || 0);
    
    // Creează markeri pentru trade-uri
    const buyData = new Array(labels.length).fill(null);
    const sellData = new Array(labels.length).fill(null);
    
    if (trades && trades.length > 0) {
        trades.forEach(trade => {
            if (!trade.entry_time || !trade.exit_time) return;
            
            const entryDate = trade.entry_time.split(' ')[0];
            const exitDate = trade.exit_time.split(' ')[0];
            
            const entryIndex = labels.findIndex(l => l === entryDate);
            const exitIndex = labels.findIndex(l => l === exitDate);
            
            if (entryIndex !== -1 && equityData[entryIndex] !== undefined) {
                buyData[entryIndex] = equityData[entryIndex];
            }
            
            if (exitIndex !== -1 && equityData[exitIndex] !== undefined) {
                sellData[exitIndex] = equityData[exitIndex];
            }
        });
    }
    
    // Distruge graficul anterior dacă există
    if (equityChart) {
        equityChart.destroy();
    }
    
    // Creează noul grafic
    equityChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Equity',
                    data: equityData,
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                },
                {
                    label: 'Buy Signals',
                    data: buyData,
                    pointRadius: 6,
                    pointBackgroundColor: '#28a745',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    showLine: false
                },
                {
                    label: 'Sell Signals',
                    data: sellData,
                    pointRadius: 6,
                    pointBackgroundColor: '#dc3545',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    showLine: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            },
            scales: {
                x: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Data'
                    }
                },
                y: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Equity ($)'
                    },
                    ticks: {
                        callback: function(value) {
                            return '$' + value.toLocaleString();
                        }
                    }
                }
            }
        }
    });
}

// Price Chart
let priceChart = null;

function displayPriceChart(bars) {
    const ctx = document.getElementById('priceChart').getContext('2d');
    
    if (priceChart) {
        priceChart.destroy();
    }
    
    const labels = bars.map(b => b.timestamp);
    const closeData = bars.map(b => b.close);
    
    priceChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Close Price',
                data: closeData,
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                borderWidth: 2,
                fill: false,
                tension: 0.1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                x: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Time'
                    }
                },
                y: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Price ($)'
                    }
                }
            }
        }
    });
}

// Aplică filtre și sortare pentru trades
function applyTradesFilters() {
    // Filtrare
    const filter = document.getElementById('tradesFilter').value;
    filteredTrades = [...allTrades];
    
    if (filter === 'winners') {
        filteredTrades = filteredTrades.filter(t => parseFloat(t.pnl) > 0);
    } else if (filter === 'losers') {
        filteredTrades = filteredTrades.filter(t => parseFloat(t.pnl) < 0);
    } else if (filter === 'stop_loss') {
        filteredTrades = filteredTrades.filter(t => t.stop_loss_hit === true);
    } else if (filter === 'take_profit') {
        filteredTrades = filteredTrades.filter(t => t.take_profit_hit === true);
    }
    
    // Sortare
    sortBy = document.getElementById('tradesSort').value;
    filteredTrades.sort((a, b) => {
        if (sortBy === 'pnl') {
            return parseFloat(b.pnl) - parseFloat(a.pnl);
        } else if (sortBy === 'duration') {
            return parseFloat(b.duration_days) - parseFloat(a.duration_days);
        } else { // entry_time
            return new Date(a.entry_time) - new Date(b.entry_time);
        }
    });
    
    // Paginare
    pageSize = document.getElementById('tradesPageSize').value === 'all' ? filteredTrades.length : parseInt(document.getElementById('tradesPageSize').value);
    renderTradesPage();
}

// Render pagină trades
function renderTradesPage() {
    const tbody = document.getElementById('tradesTableBody');
    tbody.innerHTML = '';
    
    if (!filteredTrades || filteredTrades.length === 0) {
        const row = document.createElement('tr');
        row.innerHTML = '<td colspan="9" style="text-align: center; padding: 20px;">Nu s-au executat trade-uri.</td>';
        tbody.appendChild(row);
        document.getElementById('tradesInfo').textContent = 'Showing 0 of 0 trades';
        document.getElementById('tradesPagination').style.display = 'none';
        return;
    }
    
    const totalPages = Math.ceil(filteredTrades.length / pageSize);
    const start = (currentPage - 1) * pageSize;
    const end = start + pageSize;
    const pageTrades = filteredTrades.slice(start, end);
    
    pageTrades.forEach(trade => {
        const row = document.createElement('tr');
        
        const pnl = parseFloat(trade.pnl) || 0;
        const pnlPercent = parseFloat(trade.pnl_percent) || 0;
        const entryPrice = parseFloat(trade.entry_price) || 0;
        const exitPrice = parseFloat(trade.exit_price) || 0;
        const durationDays = parseFloat(trade.duration_days) || 0;
        
        const pnlClass = pnl >= 0 ? 'profit' : 'loss';
        const pnlSign = pnl >= 0 ? '+' : '';
        
        const durationText = durationDays < 1 ? `${(durationDays * 24).toFixed(1)}h` : `${durationDays.toFixed(1)}d`;
        
        row.innerHTML = `
            <td>${trade.entry_time || 'N/A'}</td>
            <td>${trade.exit_time || 'N/A'}</td>
            <td>${durationText}</td>
            <td>${trade.type || 'LONG'}</td>
            <td>$${entryPrice.toFixed(2)}</td>
            <td>$${exitPrice.toFixed(2)}</td>
            <td class="${pnlClass}">${pnlSign}$${pnl.toFixed(2)}</td>
            <td class="${pnlClass}">${pnlSign}${pnlPercent.toFixed(2)}%</td>
            <td>${trade.exit_reason || 'N/A'}</td>
        `;
        
        tbody.appendChild(row);
    });
    
    // Update info și paginare
    document.getElementById('tradesInfo').textContent = `Showing ${start + 1}-${Math.min(end, filteredTrades.length)} of ${filteredTrades.length} trades`;
    
    if (totalPages > 1) {
        document.getElementById('tradesPagination').style.display = 'flex';
        document.getElementById('pageInfo').textContent = `Page ${currentPage} of ${totalPages}`;
        document.getElementById('prevPage').disabled = currentPage === 1;
        document.getElementById('nextPage').disabled = currentPage === totalPages;
    } else {
        document.getElementById('tradesPagination').style.display = 'none';
    }
}

// Funcții helper pentru UI
function showLoading() {
    document.getElementById('loadingIndicator').style.display = 'block';
    document.getElementById('runBacktest').disabled = true;
}

function hideLoading() {
    document.getElementById('loadingIndicator').style.display = 'none';
    document.getElementById('runBacktest').disabled = false;
}

function showError(message) {
    const errorDiv = document.getElementById('errorMessage');
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
}

function hideError() {
    document.getElementById('errorMessage').style.display = 'none';
}

function hideWarning() {
    document.getElementById('warningBanner').style.display = 'none';
}

function showResults() {
    document.getElementById('statsSection').style.display = 'block';
    document.getElementById('diagnosticsSection').style.display = 'block';
    document.getElementById('priceChartSection').style.display = 'block';
    document.getElementById('chartSection').style.display = 'block';
    document.getElementById('tradesSection').style.display = 'block';
}

function hideResults() {
    document.getElementById('statsSection').style.display = 'none';
    document.getElementById('diagnosticsSection').style.display = 'none';
    document.getElementById('priceChartSection').style.display = 'none';
    document.getElementById('chartSection').style.display = 'none';
    document.getElementById('tradesSection').style.display = 'none';
}

