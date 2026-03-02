"""
Engine de Backtesting pentru strategii de trading
Simulează execuția tradeurilor și calculează statistici complete
"""
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, Optional
from strategies.base import BaseStrategy
from data_provider import DataProvider


class BacktestEngine:
    """
    Engine pentru backtesting strategii de trading
    """

    def __init__(
        self,
        symbol: str,
        strategy: BaseStrategy,
        start_date: str,
        end_date: str,
        initial_capital: float = 10000.0,
        market_type: str = 'stock',
        interval: str = '1d',
        commission_rate: float = 0.001,  # 0.1%
        slippage_rate: float = 0.0005,   # 0.05%
        position_size: float = 1.0,      # 100% din capital disponibil
        allow_short: bool = False
    ):
        self.symbol = symbol
        self.strategy = strategy
        self.start_date = start_date
        self.end_date = end_date
        self.initial_capital = initial_capital
        self.market_type = market_type
        self.interval = interval
        self.commission_rate = commission_rate
        self.slippage_rate = slippage_rate
        self.position_size = position_size
        self.allow_short = allow_short

        self.cash = initial_capital
        self.position = None
        self.trades = []
        self.equity_curve = []
        self.bar_returns = []

        # Diagnostics
        self.buy_signals_count = 0
        self.sell_signals_count = 0
        self.analyze_calls_count = 0
        self.entry_attempts = 0
        self.entry_success = 0
        self.exit_attempts = 0
        self.exit_success = 0
        self.ignored_sell_signals_when_flat = 0
        self.last_signals = []

        self.data = None
        self.data_meta = None

    def _get_bars_per_year(self, interval: str) -> int:
        """
        Returnează un număr aproximativ de bare pe an pentru annualizare Sharpe.
        """
        interval = (interval or "1d").lower()

        mapping = {
            "1m": 252 * 390,   # minute de trading/zi (US) * zile
            "5m": 252 * 78,
            "10m": 252 * 39,
            "15m": 252 * 26,
            "30m": 252 * 13,
            "1h": 252 * 6.5,   # aproximare
            "1d": 252,
            "1wk": 52,
            "1mo": 12,
        }

        if interval in mapping:
            return int(mapping[interval])

        # fallback safe
        return 252

    def _load_data(self):
        if self.market_type == 'stock':
            self.data, self.data_meta = DataProvider.get_stock_data(
                self.symbol, self.start_date, self.end_date, self.interval
            )
        elif self.market_type == 'forex':
            self.data, self.data_meta = DataProvider.get_forex_data(
                self.symbol, self.start_date, self.end_date, self.interval
            )
        else:
            return False, f"Invalid market type: {self.market_type}"

        if self.data is None:
            error_msg = self.data_meta.get('warning', 'No data loaded') if self.data_meta else 'No data loaded'
            return False, error_msg

        if self.data.empty:
            return False, "No data loaded"

        self.data = self.strategy.prepare_data(self.data)
        return True, None

    def _apply_slippage(self, price: float, direction: str) -> float:
        if direction == 'long':
            return price * (1 + self.slippage_rate)
        elif direction == 'short':
            return price * (1 - self.slippage_rate)
        return price

    def _calculate_commission(self, value: float) -> float:
        return value * self.commission_rate

    def _open_position(self, direction: str, entry_price: float, entry_time: datetime, reason: str) -> bool:
        """
        Deschide o poziție nouă.
        FIX: include comisionul în sizing ca să nu blocheze intrările când position_size=1.0
        """
        self.entry_attempts += 1

        if direction == 'short' and not self.allow_short:
            return False

        entry_price = self._apply_slippage(entry_price, direction)

        allocated_cash = self.cash * self.position_size
        if allocated_cash <= 0:
            return False

        # total_cost = shares*price*(1+commission_rate)
        shares = allocated_cash / (entry_price * (1 + self.commission_rate))
        if shares <= 0:
            return False

        entry_value = shares * entry_price
        entry_commission = self._calculate_commission(entry_value)
        total_cost = entry_value + entry_commission

        # guard numeric
        if total_cost > self.cash:
            return False

        self.cash -= total_cost

        stop_loss = self.strategy.get_stop_loss(entry_price, direction)
        take_profit = self.strategy.get_take_profit(entry_price, direction)

        self.position = {
            'type': direction,
            'entry_price': entry_price,
            'entry_time': entry_time,
            'shares': shares,
            'entry_value': entry_value,
            'entry_commission': entry_commission,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'entry_reason': reason
        }

        self.entry_success += 1
        return True

    def _close_position(self, exit_price: float, exit_time: datetime, reason: str) -> Optional[Dict]:
        if self.position is None:
            return None

        self.exit_attempts += 1

        exit_price = self._apply_slippage(exit_price, self.position['type'])

        exit_value = self.position['shares'] * exit_price
        exit_commission = self._calculate_commission(exit_value)

        self.cash += exit_value - exit_commission

        total_entry_cost = self.position['entry_value'] + self.position['entry_commission']
        pnl = (exit_value - exit_commission) - total_entry_cost
        pnl_percent = (pnl / total_entry_cost) * 100 if total_entry_cost > 0 else 0

        duration_delta = exit_time - self.position['entry_time']
        if self.interval in ['1m', '5m', '10m', '15m', '30m', '1h']:
            duration_days = duration_delta.total_seconds() / 86400
        else:
            duration_days = duration_delta.days

        stop_loss_hit = 'Stop Loss' in reason
        take_profit_hit = 'Take Profit' in reason

        trade = {
            'entry_time': self.position['entry_time'].strftime('%Y-%m-%d %H:%M:%S'),
            'exit_time': exit_time.strftime('%Y-%m-%d %H:%M:%S'),
            'duration_days': round(duration_days, 2),
            'type': self.position['type'].upper(),
            'entry_price': round(self.position['entry_price'], 4),
            'exit_price': round(exit_price, 4),
            'shares': round(self.position['shares'], 4),
            'pnl': round(pnl, 2),
            'pnl_percent': round(pnl_percent, 2),
            'entry_reason': self.position['entry_reason'],
            'exit_reason': reason,
            'stop_loss_hit': stop_loss_hit,
            'take_profit_hit': take_profit_hit,
            'commission': round(exit_commission, 2)
        }

        self.position = None
        self.exit_success += 1
        return trade

    def _check_stop_loss_take_profit(self, row: pd.Series) -> Optional[str]:
        if self.position is None:
            return None

        high = row['high']
        low = row['low']

        if self.position['type'] == 'long':
            if self.position['stop_loss'] and low <= self.position['stop_loss']:
                return 'Stop Loss Hit'
            if self.position['take_profit'] and high >= self.position['take_profit']:
                return 'Take Profit Hit'

        elif self.position['type'] == 'short':
            if self.position['stop_loss'] and high >= self.position['stop_loss']:
                return 'Stop Loss Hit'
            if self.position['take_profit'] and low <= self.position['take_profit']:
                return 'Take Profit Hit'

        return None

    def run(self) -> Dict:
        success, error_msg = self._load_data()
        if not success:
            return {'status': 'error', 'message': error_msg or 'Failed to load market data'}

        # Reset state
        self.cash = self.initial_capital
        self.position = None
        self.trades = []
        self.equity_curve = []
        self.bar_returns = []

        self.buy_signals_count = 0
        self.sell_signals_count = 0
        self.analyze_calls_count = 0
        self.entry_attempts = 0
        self.entry_success = 0
        self.exit_attempts = 0
        self.exit_success = 0
        self.ignored_sell_signals_when_flat = 0
        self.last_signals = []

        for i in range(len(self.data)):
            row = self.data.iloc[i]
            current_time = pd.to_datetime(row['timestamp'])
            current_price = row['close']

            # SL/TP check first
            if self.position:
                sl_tp_reason = self._check_stop_loss_take_profit(row)
                if sl_tp_reason:
                    if 'Stop Loss' in sl_tp_reason:
                        exec_price = self.position['stop_loss']
                    elif 'Take Profit' in sl_tp_reason:
                        exec_price = self.position['take_profit']
                    else:
                        exec_price = current_price

                    trade = self._close_position(exec_price, current_time, sl_tp_reason)
                    if trade:
                        self.trades.append(trade)

            # strategy signal
            signal = self.strategy.analyze(self.data, i)
            self.analyze_calls_count += 1

            self.last_signals.append({
                'index': i,
                'action': signal.get('action', 'hold'),
                'reason': signal.get('reason', '')
            })
            if len(self.last_signals) > 20:
                self.last_signals.pop(0)

            if self.position is None:
                if signal.get('action') == 'buy':
                    self.buy_signals_count += 1
                    self._open_position('long', current_price, current_time, signal.get('reason', 'Buy signal'))

                elif signal.get('action') == 'sell' and self.allow_short:
                    self.sell_signals_count += 1
                    self._open_position('short', current_price, current_time, signal.get('reason', 'Sell signal'))

                elif signal.get('action') == 'sell':
                    self.sell_signals_count += 1
                    self.ignored_sell_signals_when_flat += 1

            else:
                if self.position['type'] == 'long' and signal.get('action') == 'sell':
                    self.sell_signals_count += 1
                    trade = self._close_position(current_price, current_time, signal.get('reason', 'Exit signal'))
                    if trade:
                        self.trades.append(trade)

                elif self.position['type'] == 'short' and signal.get('action') == 'buy' and self.allow_short:
                    self.buy_signals_count += 1
                    trade = self._close_position(current_price, current_time, signal.get('reason', 'Exit signal'))
                    if trade:
                        self.trades.append(trade)

            # equity
            current_equity = self.cash
            if self.position:
                if self.position['type'] == 'long':
                    current_equity += self.position['shares'] * current_price
                else:
                    current_equity += self.position['shares'] * (self.position['entry_price'] - current_price)

            if self.interval in ['1m', '5m', '10m', '15m', '30m', '1h']:
                timestamp_str = current_time.strftime('%Y-%m-%d %H:%M:%S')
            else:
                timestamp_str = current_time.strftime('%Y-%m-%d')

            self.equity_curve.append({
                'timestamp': timestamp_str,
                'equity': round(current_equity, 2),
                'cash': round(self.cash, 2)
            })

            if i > 0:
                prev_equity = self.equity_curve[-2]['equity']
                bar_return = ((current_equity - prev_equity) / prev_equity) * 100 if prev_equity > 0 else 0
                self.bar_returns.append(bar_return)

        # Close final position if any
        if self.position:
            last_row = self.data.iloc[-1]
            last_time = pd.to_datetime(last_row['timestamp'])
            last_price = last_row['close']
            trade = self._close_position(last_price, last_time, 'End of backtest period')
            if trade:
                self.trades.append(trade)

        statistics = self._calculate_statistics()

        bars_for_chart = []
        last_bars = self.data.tail(500) if len(self.data) > 0 else self.data
        for _, bar in last_bars.iterrows():
            bars_for_chart.append({
                'timestamp': pd.to_datetime(bar['timestamp']).strftime('%Y-%m-%d %H:%M:%S'),
                'open': float(bar['open']),
                'high': float(bar['high']),
                'low': float(bar['low']),
                'close': float(bar['close']),
                'volume': float(bar.get('volume', 0))
            })

        used_start = self.data_meta.get('used_start_date', self.start_date) if self.data_meta else self.start_date
        used_end = self.data_meta.get('used_end_date', self.end_date) if self.data_meta else self.end_date
        warning = self.data_meta.get('warning') if self.data_meta else None

        return {
            'status': 'success',
            'results': {
                'trades': self.trades,
                'equity_curve': self.equity_curve,
                'bars': bars_for_chart,
                'statistics': statistics,
                'diagnostics': {
                    'total_bars': len(self.data),
                    'analyze_calls_count': self.analyze_calls_count,
                    'buy_signals_count': self.buy_signals_count,
                    'sell_signals_count': self.sell_signals_count,
                    'entry_attempts': self.entry_attempts,
                    'entry_success': self.entry_success,
                    'entry_failed': self.entry_attempts - self.entry_success,
                    'exit_attempts': self.exit_attempts,
                    'exit_success': self.exit_success,
                    'ignored_sell_signals_when_flat': self.ignored_sell_signals_when_flat,
                    'executed_trades_count': len(self.trades),
                    'provider': 'yfinance',
                    'interval': self.interval,
                    'warning': warning,
                    'last_signals': self.last_signals[-20:] if self.last_signals else []
                },
                'metadata': {
                    'symbol': self.symbol,
                    'strategy': self.strategy.name,
                    'start_date': self.start_date,
                    'end_date': self.end_date,
                    'used_start_date': used_start,
                    'used_end_date': used_end,
                    'period': f"{used_start} to {used_end}",
                    'total_bars': len(self.data),
                    'initial_capital': self.initial_capital,
                    'final_equity': round(self.equity_curve[-1]['equity'], 2) if self.equity_curve else self.initial_capital,
                    'final_cash': round(self.cash, 2)
                }
            }
        }

    def _calculate_statistics(self) -> Dict:
        if not self.trades:
            return {
                'total_return': 0,
                'total_return_percent': 0,
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'average_win': 0,
                'average_loss': 0,
                'largest_win': 0,
                'largest_loss': 0,
                'profit_factor': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'max_drawdown_duration': 0,
                'average_trade_duration': 0,
                'total_commissions': 0,
                'best_bar_return': 0,
                'worst_bar_return': 0,
                'max_consecutive_wins': 0,
                'max_consecutive_losses': 0
            }

        final_equity = self.equity_curve[-1]['equity'] if self.equity_curve else self.initial_capital
        total_return = final_equity - self.initial_capital
        total_return_percent = (total_return / self.initial_capital) * 100 if self.initial_capital > 0 else 0

        winning_trades = [t for t in self.trades if t['pnl'] > 0]
        losing_trades = [t for t in self.trades if t['pnl'] < 0]

        total_trades = len(self.trades)
        winning_count = len(winning_trades)
        losing_count = len(losing_trades)
        win_rate = (winning_count / total_trades) * 100 if total_trades > 0 else 0

        average_win = np.mean([t['pnl'] for t in winning_trades]) if winning_trades else 0
        average_loss = np.mean([t['pnl'] for t in losing_trades]) if losing_trades else 0

        largest_win = max([t['pnl'] for t in winning_trades], default=0)
        largest_loss = min([t['pnl'] for t in losing_trades], default=0)

        gross_profit = sum([t['pnl'] for t in winning_trades]) if winning_trades else 0
        gross_loss = abs(sum([t['pnl'] for t in losing_trades])) if losing_trades else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else (gross_profit if gross_profit > 0 else 0)

        # Sharpe ratio annualizat
        if len(self.bar_returns) > 1:
            returns_array = np.array(self.bar_returns)
            mean_return = np.mean(returns_array)
            std_return = np.std(returns_array)
            bars_per_year = self._get_bars_per_year(self.interval)
            sharpe_ratio = (mean_return / std_return) * np.sqrt(bars_per_year) if std_return > 0 else 0
        else:
            sharpe_ratio = 0

        # Max drawdown
        equity_values = [e['equity'] for e in self.equity_curve]
        peak = equity_values[0]
        max_drawdown = 0
        max_drawdown_duration = 0
        drawdown_start = None

        for i, equity in enumerate(equity_values):
            if equity > peak:
                peak = equity
                drawdown_start = None
            else:
                drawdown = ((peak - equity) / peak) * 100 if peak > 0 else 0
                if drawdown > max_drawdown:
                    max_drawdown = drawdown
                if drawdown_start is None:
                    drawdown_start = i
                if drawdown_start is not None:
                    max_drawdown_duration = max(max_drawdown_duration, i - drawdown_start)

        avg_duration = np.mean([t['duration_days'] for t in self.trades]) if self.trades else 0
        total_commissions = sum([t['commission'] for t in self.trades])

        best_bar = max(self.bar_returns) if self.bar_returns else 0
        worst_bar = min(self.bar_returns) if self.bar_returns else 0

        max_consecutive_wins = 0
        max_consecutive_losses = 0
        current_wins = 0
        current_losses = 0

        for trade in self.trades:
            if trade['pnl'] > 0:
                current_wins += 1
                current_losses = 0
                max_consecutive_wins = max(max_consecutive_wins, current_wins)
            elif trade['pnl'] < 0:
                current_losses += 1
                current_wins = 0
                max_consecutive_losses = max(max_consecutive_losses, current_losses)

        return {
            'total_return': round(total_return, 2),
            'total_return_percent': round(total_return_percent, 2),
            'total_trades': total_trades,
            'winning_trades': winning_count,
            'losing_trades': losing_count,
            'win_rate': round(win_rate, 2),
            'average_win': round(average_win, 2),
            'average_loss': round(average_loss, 2),
            'largest_win': round(largest_win, 2),
            'largest_loss': round(largest_loss, 2),
            'profit_factor': round(profit_factor, 2),
            'sharpe_ratio': round(sharpe_ratio, 2),
            'max_drawdown': round(max_drawdown, 2),
            'max_drawdown_duration': int(max_drawdown_duration),
            'average_trade_duration': round(avg_duration, 2),
            'total_commissions': round(total_commissions, 2),
            'best_bar_return': round(best_bar, 4),
            'worst_bar_return': round(worst_bar, 4),
            'max_consecutive_wins': int(max_consecutive_wins),
            'max_consecutive_losses': int(max_consecutive_losses)
        }
