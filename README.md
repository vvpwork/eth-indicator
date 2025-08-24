# Professional ETH Trading Signal System 🚀

Advanced multi-timeframe Ethereum trading signal generator with Telegram alerts.

## Features ✨

- **Professional Technical Analysis**: RSI, MACD, Bollinger Bands, EMA/SMA crossovers
- **Market Structure Analysis**: Support/Resistance levels, trend strength
- **Volume Confirmation**: Volume-based signal validation
- **Risk Management**: Target prices, stop losses, risk/reward ratios
- **Telegram Alerts**: Real-time notifications for high-confidence signals
- **Configurable Parameters**: Customizable confidence thresholds and risk settings
- **Data Redundancy**: Multiple data sources (Yahoo Finance, CoinGecko)

## Quick Setup 🚀

1. **Install Dependencies**
   ```bash
   pipenv install
   ```

2. **Configure Telegram Bot** (Required for alerts)
   - Message @BotFather on Telegram
   - Use `/newbot` command to create a bot
   - Copy your bot token

3. **Get Your Chat ID**
   - Start chat with your bot
   - Send any message
   - Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
   - Find your chat ID in the response

4. **Configure Environment**
   ```bash
   cp .env.template .env
   # Edit .env with your Telegram credentials
   ```

5. **Run Single Analysis**
   ```bash
   pipenv run python eth-indicator.py
   ```

6. **Run Continuous Monitoring**
   ```bash
   pipenv run python eth-indicator.py --continuous 30
   ```

## Signal Interpretation 📊

### Signal Strength
- 🟢 **STRONG BUY**: Confidence ≥ 75% - High conviction buy signal
- 🟡 **BUY**: Confidence ≥ 65% - Good buy opportunity
- ⚪ **NEUTRAL**: 35% < Confidence < 65% - Wait for better setup
- 🟠 **SELL**: Confidence ≤ 35% - Consider selling
- 🔴 **STRONG SELL**: Confidence ≤ 25% - Strong sell signal

### Analysis Components
- **Technical Score**: Moving averages, trend alignment
- **Momentum Score**: RSI, MACD signals
- **Volume Score**: Volume confirmation and trends
- **Structure Score**: Market structure and S/R levels

## Configuration Options 🔧

Edit `.env` file:

```env
# Alert threshold (0.65 = only send alerts for 65%+ confidence)
MIN_CONFIDENCE=0.65

# Risk per trade (0.02 = 2% of portfolio)
RISK_PER_TRADE=0.02

# Minimum risk/reward ratio
MIN_RRR=2.0

# Check interval for continuous mode (minutes)
CHECK_INTERVAL_MINUTES=30
```

## Risk Warning ⚠️

This is an automated analysis tool. **Always**:
- Do your own research
- Never risk more than you can afford to lose
- Use proper position sizing
- Set stop losses
- Consider market conditions

## Example Telegram Alert 📱

```
🔔 ETH Trading Alert 🔔

📊 Signal: 🟢 STRONG BUY
💰 Price: $2,456.78
📈 Confidence: 78.5%

Analysis Breakdown:
• Technical: 82.3%
• Momentum: 76.8%
• Volume: 71.2%
• Structure: 84.1%

Trade Setup:
🎯 Target: $2,587.45
🛑 Stop Loss: $2,398.12
⚖️ R/R Ratio: 2.2

⚠️ Risk Warning: This is automated analysis. Always do your own research.
```

## Logs and Data 📁

- `eth_trading.log`: System logs
- `eth_trading_signals.json`: Signal history (last 1000 signals)

## Troubleshooting 🔧

**No data fetched:**
- Check internet connection
- Verify API endpoints are accessible

**Telegram alerts not working:**
- Verify bot token and chat ID in `.env`
- Ensure bot has permission to send messages
- Check logs for error details

**Dependencies issues:**
```bash
pipenv clean
pipenv install
```

## Advanced Usage 💡

**Custom confidence threshold:**
```bash
# Only get alerts for 80%+ confidence signals
MIN_CONFIDENCE=0.80 pipenv run python eth-indicator.py --continuous 15
```

**Debug mode:**
```bash
LOG_LEVEL=DEBUG pipenv run python eth-indicator.py
```

## Docker Deployment 🐳

### Quick Docker Setup

1. **Build and Run with Docker Compose**
   ```bash
   docker-compose up -d
   ```

2. **View Logs**
   ```bash
   docker-compose logs -f eth-trading-bot
   ```

3. **Stop the Bot**
   ```bash
   docker-compose down
   ```

### Manual Docker Build

1. **Build Image**
   ```bash
   docker build -t eth-trading-bot .
   ```

2. **Run Container**
   ```bash
   docker run -d \
     --name eth-trading-bot \
     --env-file .env \
     -v $(pwd)/logs:/app/logs \
     -v $(pwd)/data:/app/data \
     --restart unless-stopped \
     eth-trading-bot
   ```

### Docker Features ⚙️

- **Automatic Restart**: Container restarts if it crashes
- **Health Checks**: Monitors bot status every 60 seconds  
- **Volume Persistence**: Logs and data persist between restarts
- **Security**: Runs as non-root user
- **Log Monitoring**: Optional web-based log viewer on port 8080

### Enable Log Viewer (Optional)
```bash
docker-compose --profile monitoring up -d
```
Access logs at: http://localhost:8080

## Support 💬

For issues or questions, check the logs first:
```bash
# Local deployment
tail -f eth_trading.log

# Docker deployment  
docker-compose logs -f eth-trading-bot
```

Built with professional trading principles and risk management in mind. Happy trading! 🎯

Done! Congratulations on your new bot. You will find it at t.me/eth_indicator_33_bot. You can now add a description, about section and profile picture for your bot, see /help for a list of commands. By the way, when you've finished creating your cool bot, ping our Bot Support if you want a better username for it. Just make sure the bot is fully operational before you do this.

Use this token to access the HTTP API:
8488292400:AAH2gZDphjJWMDf_h028bt2nlO-ZR0LbX3g
Keep your token secure and store it safely, it can be used by anyone to control your bot.

For a description of the Bot API, see this page: https://core.telegram.org/bots/api