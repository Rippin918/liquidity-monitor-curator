# Linea Liquidity Monitor

Real-time Streamlit dashboard for monitoring liquidity patterns, micropulse transactions, and hidden liquidity on Linea L2.

## 🎯 Features

- **Live Transaction Monitoring** - Real-time Linea L2 transaction tracking
- **ZK Rollup Batch Tracking** - Monitor Linea's ZK rollup batches
- **Micropulse Detection** - Identify small frequent transactions (<$1000, <10s)
- **Liquidity Hole Algorithm** - Detect thin markets (spread >2%, depth <$10k)
- **Hidden Liquidity Detection** - Track large wallets and MEV patterns
- **Interactive Dashboard** - Filter by pair, token, and timeframe

## 🚀 Quick Start

### 1. Installation

```bash
cd liquidity-monitor

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Create `.env` file:

```bash
# Linea RPC
LINEA_RPC_URL=https://rpc.linea.build

# Optional: Alerts
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
```

### 3. Run Dashboard

```bash
streamlit run app.py
```

Dashboard opens at: http://localhost:8501

## 📊 Dashboard Features

### Tab 1: Live Dashboard

**Metrics**:
- Latest block number
- Total transactions tracked
- Micropulse transaction count
- Liquidity holes detected

**Features**:
- Real-time transaction feed
- Block-by-block monitoring
- Gas price trends
- Transaction value distribution

### Tab 2: Micropulse Detection

Identifies patterns indicative of:
- MEV bot activity
- Sandwich attacks
- Liquidity sniping
- Front-running

**Criteria**:
- Transaction value < $1,000
- Time interval < 10 seconds
- Same contract interaction
- Repeated patterns

**Visualization**:
- Value distribution histogram
- Temporal pattern analysis
- Address clustering

### Tab 3: Liquidity Holes

Detects thin markets using:

**Algorithm**:
```python
if spread_percentage > 2.0:
    liquidity_hole = True

if total_depth_usd < 10000:
    liquidity_hole = True
```

**Liquidity Score** (0-100):
- Spread tightness: 40%
- Order book depth: 40%
- Price continuity: 20%

**Alerts**:
- Wide spread warnings
- Low depth notifications
- Empty order book alerts

### Tab 4: Large Wallet Tracker

**Features**:
- Wallet activity analysis
- Volume tracking
- Transaction frequency
- Whale detection (>100 ETH)
- High-frequency trader identification

**Metrics**:
- Total transactions
- Total volume (ETH/USD)
- Average transaction size
- Trading frequency

## 🔧 Configuration

### Monitoring Settings

Adjust in sidebar:

```yaml
Micropulse Threshold: 1000 USD
Time Window: 10 seconds
Refresh Interval: 5 seconds
```

### Liquidity Hole Detection

```yaml
Spread Threshold: 2.0%
Depth Threshold: 10,000 USD
```

### RPC Endpoint

```yaml
Linea RPC URL: https://rpc.linea.build

# Alternatives:
# - https://linea-mainnet.infura.io/v3/YOUR_KEY
# - https://linea.blockpi.network/v1/rpc/public
```

## 📈 Use Cases

### 1. Market Making

Identify opportunities:
- Liquidity holes to fill
- Optimal spread sizing
- High-volume periods

### 2. MEV Protection

Detect potential attacks:
- Sandwich attack patterns
- Front-running attempts
- Liquidity sniping

### 3. Risk Management

Monitor market health:
- Liquidity depth trends
- Spread widening
- Whale movements

### 4. Research & Analysis

Study market microstructure:
- Transaction patterns
- Order flow dynamics
- Liquidity provision

## 🛠️ Development

### Project Structure

```
liquidity-monitor/
├── app.py                    # Main Streamlit app
├── requirements.txt          # Dependencies
├── .env.example             # Environment template
└── README.md
```

### Extending Functionality

#### Add New Metric

```python
def calculate_custom_metric(transactions):
    """Add your custom metric calculation"""
    return result

# In app.py main():
metric_value = calculate_custom_metric(st.session_state.transactions)
st.metric("Custom Metric", metric_value)
```

#### Add New Visualization

```python
import plotly.graph_objects as go

fig = go.Figure()
fig.add_trace(go.Scatter(x=x_data, y=y_data))
st.plotly_chart(fig)
```

### Database Integration (Optional)

For historical data storage:

```python
# Install PostgreSQL adapter
pip install psycopg2-binary sqlalchemy

# Configure connection
DB_URL = "postgresql://user:pass@localhost/linea_monitor"

# Store transactions
from sqlalchemy import create_engine
engine = create_engine(DB_URL)
df.to_sql('transactions', engine, if_exists='append')
```

## 📊 API Reference

### LineaMonitor

Main monitoring class.

**Methods**:
```python
monitor = LineaMonitor(rpc_url="https://rpc.linea.build")

# Get latest block
block_num = monitor.get_latest_block()

# Get block transactions
txs = monitor.get_block_transactions(block_num)

# Detect micropulse
micropulse = monitor.detect_micropulse_transactions(
    txs,
    max_value_usd=1000,
    time_window_seconds=10
)

# Analyze wallet
analysis = monitor.analyze_wallet_activity(
    wallet_address="0x...",
    lookback_blocks=1000
)
```

### LiquidityAnalyzer

Liquidity analysis tools.

**Methods**:
```python
analyzer = LiquidityAnalyzer()

# Detect holes
holes = analyzer.detect_liquidity_holes(order_book)

# Calculate score
score = analyzer.calculate_liquidity_score(order_book)
```

## 🐛 Troubleshooting

### Connection Issues

```bash
# Test RPC
curl -X POST https://rpc.linea.build \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'
```

### Slow Performance

```bash
# Reduce refresh interval
Refresh Interval: 10-30 seconds

# Limit block lookback
lookback_blocks = 100  # Reduce for faster queries
```

### WebSocket Issues

```bash
# Use HTTP RPC instead of WebSocket
LINEA_RPC_URL=https://rpc.linea.build  # Not wss://
```

### Memory Issues

```bash
# Clear session state periodically
if len(st.session_state.transactions) > 10000:
    st.session_state.transactions = st.session_state.transactions[-1000:]
```

## 📚 Resources

- [Streamlit Documentation](https://docs.streamlit.io/)
- [Linea Developer Docs](https://docs.linea.build/)
- [Web3.py Documentation](https://web3py.readthedocs.io/)
- [Plotly Documentation](https://plotly.com/python/)

## 🔮 Future Enhancements

- [ ] Historical data storage (PostgreSQL/TimescaleDB)
- [ ] Advanced MEV detection algorithms
- [ ] Multi-chain support (Arbitrum, Optimism)
- [ ] Alert system (Discord, Telegram, Email)
- [ ] Machine learning price prediction
- [ ] Order book reconstruction
- [ ] Gas optimization recommendations
- [ ] API endpoints for programmatic access

## 🤝 Contributing

Contributions welcome!

1. Fork repository
2. Create feature branch
3. Add tests
4. Submit PR

### Development Setup

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest tests/

# Code formatting
black app.py
```

## 📜 License

MIT License - See [LICENSE](LICENSE)

## 🆘 Support

- GitHub Issues: [Create Issue](https://github.com/Rippin918/liquidity-monitor/issues)
- Discord: [Your Discord]
- Twitter: [@YourTwitter]

## ⚠️ Disclaimer

This tool is for informational and educational purposes only. It does not constitute financial advice. Cryptocurrency trading involves substantial risk of loss.

---

**Repository**: [liquidity-monitor](https://github.com/Rippin918/liquidity-monitor)
**Maintained by**: Rippin918
**Version**: 1.0.0

**Built with**: 🐍 Python • ⚡ Streamlit • 📊 Plotly • 🌐 Web3.py
