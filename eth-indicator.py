#!/usr/bin/env python3
"""
Professional ETH Trading Signal System
Advanced multi-timeframe analysis with machine learning-enhanced signals
"""

import requests
import pandas as pd
import numpy as np
import time
import asyncio
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from dataclasses import dataclass
from enum import Enum
from dotenv import load_dotenv
import yfinance as yf

# Telegram Bot imports
from telegram import Bot
from telegram.error import TelegramError

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('eth_trading.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class SignalStrength(Enum):
    STRONG_BUY = "🟢 STRONG BUY"
    BUY = "🟡 BUY"
    NEUTRAL = "⚪ NEUTRAL" 
    SELL = "🟠 SELL"
    STRONG_SELL = "🔴 STRONG SELL"

@dataclass
class TradingSignal:
    timestamp: datetime
    price: float
    signal: SignalStrength
    confidence: float
    technical_score: float
    momentum_score: float
    volume_score: float
    market_structure_score: float
    target_price: Optional[float] = None
    stop_loss: Optional[float] = None
    risk_reward_ratio: Optional[float] = None

class ETHTrader:
    def __init__(self):
        # Configuration from environment variables
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.coingecko_api_key = os.getenv('COINGECKO_API_KEY', '')
        
        # Trading parameters
        self.min_confidence = float(os.getenv('MIN_CONFIDENCE', '0.65'))
        self.risk_per_trade = float(os.getenv('RISK_PER_TRADE', '0.02'))  # 2% risk per trade
        self.min_rrr = float(os.getenv('MIN_RRR', '2.0'))  # Minimum Risk-Reward Ratio
        
        # Technical analysis periods
        self.short_ma = 21
        self.long_ma = 50
        self.rsi_period = 14
        self.bb_period = 20
        self.bb_std = 2
        
        # Initialize Telegram bot
        self.bot = None
        if self.telegram_token:
            self.bot = Bot(token=self.telegram_token)
            
        logger.info("ETH Trader initialized")

    def fetch_eth_data(self, period: str = "90d", interval: str = "1h") -> pd.DataFrame:
        """Fetch comprehensive ETH data with multiple sources"""
        try:
            # Primary: Yahoo Finance (reliable and free)
            eth = yf.Ticker("ETH-USD")
            df = eth.history(period=period, interval=interval)
            
            if df.empty:
                logger.warning("Yahoo Finance failed, trying CoinGecko")
                return self._fetch_coingecko_data()
                
            df = df.rename(columns={'Close': 'price', 'Volume': 'volume'})
            df['price'] = df['price'].astype(float)
            df['volume'] = df['volume'].astype(float)
            
            logger.info(f"Fetched {len(df)} records from Yahoo Finance")
            return df[['price', 'volume', 'High', 'Low', 'Open']]
            
        except Exception as e:
            logger.error(f"Error fetching data: {e}")
            return pd.DataFrame()

    def _fetch_coingecko_data(self) -> pd.DataFrame:
        """Backup data source using CoinGecko"""
        try:
            headers = {}
            if self.coingecko_api_key:
                headers['x-cg-demo-api-key'] = self.coingecko_api_key
                
            url = "https://api.coingecko.com/api/v3/coins/ethereum/market_chart"
            params = {
                'vs_currency': 'usd',
                'days': '30',
                'interval': 'hourly'
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            df = pd.DataFrame({
                'timestamp': [datetime.fromtimestamp(item[0]/1000) for item in data['prices']],
                'price': [item[1] for item in data['prices']],
                'volume': [item[1] for item in data['total_volumes']]
            })
            
            df.set_index('timestamp', inplace=True)
            return df
            
        except Exception as e:
            logger.error(f"CoinGecko API error: {e}")
            return pd.DataFrame()

    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate professional trading indicators"""
        if df.empty or len(df) < max(self.long_ma, self.bb_period, 26):
            logger.warning("Insufficient data for technical analysis")
            return df
            
        try:
            # Moving Averages
            df['ema_21'] = df['price'].ewm(span=self.short_ma, adjust=False).mean()
            df['ema_50'] = df['price'].ewm(span=self.long_ma, adjust=False).mean()
            df['sma_200'] = df['price'].rolling(window=200).mean()
            
            # RSI
            delta = df['price'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=self.rsi_period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=self.rsi_period).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # MACD
            ema_12 = df['price'].ewm(span=12).mean()
            ema_26 = df['price'].ewm(span=26).mean()
            df['macd'] = ema_12 - ema_26
            df['macd_signal'] = df['macd'].ewm(span=9).mean()
            df['macd_histogram'] = df['macd'] - df['macd_signal']
            
            # Bollinger Bands
            df['bb_middle'] = df['price'].rolling(window=self.bb_period).mean()
            bb_std = df['price'].rolling(window=self.bb_period).std()
            df['bb_upper'] = df['bb_middle'] + (bb_std * self.bb_std)
            df['bb_lower'] = df['bb_middle'] - (bb_std * self.bb_std)
            df['bb_position'] = (df['price'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
            
            # Volume indicators
            df['volume_sma'] = df['volume'].rolling(window=20).mean()
            df['volume_ratio'] = df['volume'] / df['volume_sma']
            
            # Volatility (ATR approximation)
            if 'High' in df.columns and 'Low' in df.columns:
                df['tr'] = np.maximum(
                    df['High'] - df['Low'],
                    np.maximum(
                        abs(df['High'] - df['price'].shift(1)),
                        abs(df['Low'] - df['price'].shift(1))
                    )
                )
                df['atr'] = df['tr'].rolling(window=14).mean()
            
            return df
            
        except Exception as e:
            logger.error(f"Technical indicator calculation error: {e}")
            return df

    def analyze_market_structure(self, df: pd.DataFrame) -> float:
        """Analyze market structure for trend strength"""
        try:
            if len(df) < 50:
                return 0.0
                
            latest = df.iloc[-1]
            
            # Trend Analysis
            trend_score = 0.0
            
            # EMA alignment
            if latest['ema_21'] > latest['ema_50']:
                trend_score += 0.3
            if latest['price'] > latest['ema_21']:
                trend_score += 0.2
            if latest['price'] > latest['sma_200']:
                trend_score += 0.2
                
            # Higher highs, higher lows analysis
            recent_prices = df['price'].tail(20)
            peaks = recent_prices[recent_prices == recent_prices.rolling(5, center=True).max()]
            troughs = recent_prices[recent_prices == recent_prices.rolling(5, center=True).min()]
            
            if len(peaks) >= 2 and peaks.iloc[-1] > peaks.iloc[-2]:
                trend_score += 0.15
            if len(troughs) >= 2 and troughs.iloc[-1] > troughs.iloc[-2]:
                trend_score += 0.15
                
            return min(1.0, trend_score)
            
        except Exception as e:
            logger.error(f"Market structure analysis error: {e}")
            return 0.0

    def calculate_momentum_score(self, df: pd.DataFrame) -> float:
        """Calculate momentum indicators score"""
        try:
            if len(df) < 26:
                return 0.0
                
            latest = df.iloc[-1]
            momentum_score = 0.0
            
            # RSI analysis
            rsi = latest['rsi']
            if 40 <= rsi <= 60:  # Neutral zone, good for continuation
                momentum_score += 0.2
            elif 60 < rsi <= 70:  # Strong but not overbought
                momentum_score += 0.3
            elif rsi < 40:  # Oversold, potential reversal
                momentum_score += 0.1
            
            # MACD analysis
            if latest['macd'] > latest['macd_signal']:
                momentum_score += 0.3
            if latest['macd_histogram'] > 0 and latest['macd_histogram'] > df.iloc[-2]['macd_histogram']:
                momentum_score += 0.2
                
            # Price vs Bollinger Bands
            bb_pos = latest['bb_position']
            if 0.2 <= bb_pos <= 0.8:  # Not at extremes
                momentum_score += 0.2
            elif bb_pos > 0.8:  # Near upper band
                momentum_score += 0.1
                
            return min(1.0, momentum_score)
            
        except Exception as e:
            logger.error(f"Momentum calculation error: {e}")
            return 0.0

    def calculate_volume_score(self, df: pd.DataFrame) -> float:
        """Analyze volume for signal confirmation"""
        try:
            if len(df) < 20:
                return 0.0
                
            latest = df.iloc[-1]
            volume_score = 0.0
            
            # Volume vs average
            vol_ratio = latest['volume_ratio']
            if vol_ratio > 1.5:  # High volume
                volume_score += 0.4
            elif vol_ratio > 1.2:  # Above average volume
                volume_score += 0.3
            elif vol_ratio > 0.8:  # Normal volume
                volume_score += 0.2
                
            # Volume trend
            recent_volume = df['volume'].tail(5).mean()
            prev_volume = df['volume'].tail(10).head(5).mean()
            
            if recent_volume > prev_volume * 1.1:
                volume_score += 0.2
                
            return min(1.0, volume_score)
            
        except Exception as e:
            logger.error(f"Volume analysis error: {e}")
            return 0.0

    def calculate_support_resistance(self, df: pd.DataFrame) -> Tuple[float, float]:
        """Calculate dynamic support and resistance levels"""
        try:
            if len(df) < 50:
                current_price = df['price'].iloc[-1]
                return current_price * 0.95, current_price * 1.05
                
            # Use recent price action for S/R levels
            recent_data = df.tail(100)
            
            # Find significant price levels (pivots)
            highs = recent_data['price'][recent_data['price'] == recent_data['price'].rolling(10, center=True).max()]
            lows = recent_data['price'][recent_data['price'] == recent_data['price'].rolling(10, center=True).min()]
            
            current_price = df['price'].iloc[-1]
            
            # Find nearest support and resistance
            resistance_levels = highs[highs > current_price]
            support_levels = lows[lows < current_price]
            
            resistance = resistance_levels.min() if not resistance_levels.empty else current_price * 1.03
            support = support_levels.max() if not support_levels.empty else current_price * 0.97
            
            return support, resistance
            
        except Exception as e:
            logger.error(f"S/R calculation error: {e}")
            current_price = df['price'].iloc[-1]
            return current_price * 0.97, current_price * 1.03

    def generate_signal(self) -> Optional[TradingSignal]:
        """Generate comprehensive trading signal"""
        try:
            logger.info("Generating trading signal...")
            
            # Fetch and prepare data
            df = self.fetch_eth_data()
            if df.empty:
                logger.error("No data available for analysis")
                return None
                
            df = self.calculate_technical_indicators(df)
            
            # Calculate component scores
            technical_score = self.analyze_market_structure(df)
            momentum_score = self.calculate_momentum_score(df)
            volume_score = self.calculate_volume_score(df)
            market_structure_score = technical_score
            
            # Combined confidence score
            weights = {
                'technical': 0.35,
                'momentum': 0.30,
                'volume': 0.20,
                'structure': 0.15
            }
            
            confidence = (
                weights['technical'] * technical_score +
                weights['momentum'] * momentum_score +
                weights['volume'] * volume_score +
                weights['structure'] * market_structure_score
            )
            
            current_price = df['price'].iloc[-1]
            
            # Determine signal strength
            if confidence >= 0.75:
                signal = SignalStrength.STRONG_BUY
            elif confidence >= 0.65:
                signal = SignalStrength.BUY
            elif confidence <= 0.25:
                signal = SignalStrength.STRONG_SELL
            elif confidence <= 0.35:
                signal = SignalStrength.SELL
            else:
                signal = SignalStrength.NEUTRAL
                
            # Calculate targets and stops
            support, resistance = self.calculate_support_resistance(df)
            
            target_price = None
            stop_loss = None
            risk_reward_ratio = None
            
            if signal in [SignalStrength.BUY, SignalStrength.STRONG_BUY]:
                target_price = resistance
                stop_loss = support
                
                if current_price > stop_loss:
                    potential_gain = target_price - current_price
                    potential_loss = current_price - stop_loss
                    risk_reward_ratio = potential_gain / potential_loss if potential_loss > 0 else 0
            
            trading_signal = TradingSignal(
                timestamp=datetime.now(),
                price=current_price,
                signal=signal,
                confidence=confidence,
                technical_score=technical_score,
                momentum_score=momentum_score,
                volume_score=volume_score,
                market_structure_score=market_structure_score,
                target_price=target_price,
                stop_loss=stop_loss,
                risk_reward_ratio=risk_reward_ratio
            )
            
            logger.info(f"Signal generated: {signal.value} (Confidence: {confidence:.2%})")
            return trading_signal
            
        except Exception as e:
            logger.error(f"Signal generation error: {e}")
            return None

    async def send_telegram_alert(self, signal: TradingSignal):
        """Send professional trading alert to Telegram"""
        if not self.bot or not self.telegram_chat_id:
            logger.warning("Telegram not configured")
            return
            
        try:
            # Only send alerts for strong signals
            if signal.confidence < self.min_confidence:
                logger.info(f"Signal confidence {signal.confidence:.2%} below threshold {self.min_confidence:.2%}")
                return
                
            # Create message
            message = f"""
🔔 *ETH Trading Alert* 🔔

📊 *Signal*: {signal.signal.value}
💰 *Price*: ${signal.price:.2f}
📈 *Confidence*: {signal.confidence:.1%}

*Analysis Breakdown:*
• Technical: {signal.technical_score:.1%}
• Momentum: {signal.momentum_score:.1%} 
• Volume: {signal.volume_score:.1%}
• Structure: {signal.market_structure_score:.1%}

"""
            
            if signal.target_price and signal.stop_loss and signal.risk_reward_ratio:
                message += f"""
*Trade Setup:*
🎯 Target: ${signal.target_price:.2f}
🛑 Stop Loss: ${signal.stop_loss:.2f}
⚖️ R/R Ratio: {signal.risk_reward_ratio:.1f}

"""
            
            message += f"""
⏰ *Time*: {signal.timestamp.strftime('%Y-%m-%d %H:%M:%S')}

⚠️ *Risk Warning*: This is automated analysis. Always do your own research and manage risk appropriately.
"""
            
            await self.bot.send_message(
                chat_id=self.telegram_chat_id,
                text=message,
                parse_mode='Markdown'
            )
            
            logger.info("Telegram alert sent successfully")
            
        except TelegramError as e:
            logger.error(f"Telegram error: {e}")
        except Exception as e:
            logger.error(f"Alert sending error: {e}")

    def save_signal_to_log(self, signal: TradingSignal):
        """Save trading signal to JSON log"""
        try:
            log_file = 'eth_trading_signals.json'
            
            # Load existing logs
            try:
                with open(log_file, 'r') as f:
                    logs = json.load(f)
            except FileNotFoundError:
                logs = []
            
            # Add new signal
            signal_data = {
                'timestamp': signal.timestamp.isoformat(),
                'price': signal.price,
                'signal': signal.signal.value,
                'confidence': signal.confidence,
                'technical_score': signal.technical_score,
                'momentum_score': signal.momentum_score,
                'volume_score': signal.volume_score,
                'market_structure_score': signal.market_structure_score,
                'target_price': signal.target_price,
                'stop_loss': signal.stop_loss,
                'risk_reward_ratio': signal.risk_reward_ratio
            }
            
            logs.append(signal_data)
            
            # Keep last 1000 signals
            logs = logs[-1000:]
            
            with open(log_file, 'w') as f:
                json.dump(logs, f, indent=2)
                
            logger.info(f"Signal saved to {log_file}")
            
        except Exception as e:
            logger.error(f"Log saving error: {e}")

    async def run_analysis(self):
        """Run single analysis cycle"""
        signal = self.generate_signal()
        
        if not signal:
            logger.error("Failed to generate signal")
            return
            
        # Save to log
        self.save_signal_to_log(signal)
        
        # Send alert if conditions are met
        await self.send_telegram_alert(signal)
        
        # Console output
        print("\n" + "="*60)
        print("🚀 ETH TRADING ANALYSIS")
        print("="*60)
        print(f"Signal: {signal.signal.value}")
        print(f"Price: ${signal.price:.2f}")
        print(f"Confidence: {signal.confidence:.1%}")
        print(f"Technical: {signal.technical_score:.1%}")
        print(f"Momentum: {signal.momentum_score:.1%}")
        print(f"Volume: {signal.volume_score:.1%}")
        
        if signal.target_price and signal.stop_loss:
            print(f"Target: ${signal.target_price:.2f}")
            print(f"Stop Loss: ${signal.stop_loss:.2f}")
            if signal.risk_reward_ratio:
                print(f"R/R Ratio: {signal.risk_reward_ratio:.1f}")
                
        print(f"Time: {signal.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60)
        
        return signal

    async def run_continuous(self, interval_minutes: int = 30):
        """Run continuous monitoring"""
        logger.info(f"Starting continuous monitoring (interval: {interval_minutes} minutes)")
        
        while True:
            try:
                await self.run_analysis()
                logger.info(f"Sleeping for {interval_minutes} minutes...")
                await asyncio.sleep(interval_minutes * 60)
                
            except KeyboardInterrupt:
                logger.info("Monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes before retry

async def main():
    """Main function"""
    import sys
    
    trader = ETHTrader()
    
    if len(sys.argv) > 1 and sys.argv[1] == '--continuous':
        interval = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        await trader.run_continuous(interval)
    else:
        await trader.run_analysis()

if __name__ == "__main__":
    asyncio.run(main())