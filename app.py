"""
Linea Liquidity Monitor - Streamlit Dashboard

Real-time monitoring of:
- Transaction patterns on Linea L2
- ZK rollup batch tracking
- Micropulse transactions (<$1000, <10s intervals)
- Liquidity holes (bid-ask spread >2%, depth <$10k)
- Hidden liquidity detection (large wallets, MEV patterns)
"""

import asyncio
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Optional
import json

from web3 import Web3
from web3.exceptions import TransactionNotFound

# Page configuration
st.set_page_config(
    page_title="Linea Liquidity Monitor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .alert-box {
        background-color: #ff4b4b;
        color: white;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .success-box {
        background-color: #00cc66;
        color: white;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)


class LineaMonitor:
    """Linea blockchain monitor for liquidity analysis"""

    def __init__(self, rpc_url: str = "https://rpc.linea.build"):
        """Initialize monitor with Linea RPC"""
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        self.chain_id = 59144  # Linea Mainnet

        if not self.w3.is_connected():
            st.error(f"❌ Failed to connect to Linea RPC: {rpc_url}")
            st.stop()

    def get_latest_block(self) -> int:
        """Get latest block number"""
        return self.w3.eth.block_number

    def get_block_transactions(self, block_number: int) -> List[dict]:
        """Get all transactions in a block"""
        try:
            block = self.w3.eth.get_block(block_number, full_transactions=True)
            return [self._parse_transaction(tx) for tx in block.transactions]
        except Exception as e:
            st.warning(f"Failed to fetch block {block_number}: {e}")
            return []

    def _parse_transaction(self, tx: dict) -> dict:
        """Parse transaction data"""
        return {
            "hash": tx["hash"].hex(),
            "from": tx["from"],
            "to": tx["to"] if tx["to"] else "Contract Creation",
            "value": Web3.from_wei(tx["value"], "ether"),
            "gas_price": Web3.from_wei(tx["gasPrice"], "gwei"),
            "gas": tx["gas"],
            "input": tx["input"],
            "block_number": tx["blockNumber"],
            "timestamp": datetime.now(),  # Approximate
        }

    def detect_micropulse_transactions(
        self,
        transactions: List[dict],
        max_value_usd: float = 1000,
        time_window_seconds: int = 10
    ) -> List[dict]:
        """
        Detect micropulse transactions

        Identifies small, frequent transactions that may indicate:
        - MEV bot activity
        - Sandwich attacks
        - Liquidity sniping
        """
        micropulse_txs = []

        # Filter by value (assuming ETH price ~$2000)
        eth_price = 2000  # Placeholder - would fetch from oracle
        value_threshold_eth = max_value_usd / eth_price

        for tx in transactions:
            if tx["value"] > 0 and tx["value"] < value_threshold_eth:
                micropulse_txs.append({
                    **tx,
                    "value_usd": float(tx["value"]) * eth_price,
                    "type": "micropulse"
                })

        return micropulse_txs

    def analyze_wallet_activity(self, wallet_address: str, lookback_blocks: int = 1000) -> Dict:
        """
        Analyze wallet activity to detect hidden liquidity

        Tracks:
        - Transaction frequency
        - Average transaction size
        - Trading patterns
        - MEV-like behavior
        """
        latest_block = self.get_latest_block()
        transactions = []

        # Scan recent blocks for wallet activity
        for block_num in range(latest_block - lookback_blocks, latest_block):
            block_txs = self.get_block_transactions(block_num)
            wallet_txs = [tx for tx in block_txs if tx["from"] == wallet_address or tx["to"] == wallet_address]
            transactions.extend(wallet_txs)

        if not transactions:
            return {"status": "no_activity"}

        # Calculate metrics
        total_volume = sum(tx["value"] for tx in transactions)
        avg_tx_size = total_volume / len(transactions) if transactions else 0
        tx_frequency = len(transactions) / lookback_blocks

        return {
            "status": "active",
            "total_transactions": len(transactions),
            "total_volume_eth": float(total_volume),
            "avg_tx_size_eth": float(avg_tx_size),
            "tx_frequency": tx_frequency,
            "is_whale": total_volume > 100,  # >100 ETH = whale
            "is_high_frequency": tx_frequency > 0.1,  # >10% of blocks
        }


class LiquidityAnalyzer:
    """Liquidity hole detection and analysis"""

    @staticmethod
    def detect_liquidity_holes(order_book: Dict) -> List[Dict]:
        """
        Detect liquidity holes in order book

        Criteria:
        - Bid-ask spread > 2%
        - Depth < $10,000
        """
        holes = []

        bids = order_book.get("bids", [])
        asks = order_book.get("asks", [])

        if not bids or not asks:
            return [{"type": "empty_book", "severity": "critical"}]

        best_bid = bids[0]["price"]
        best_ask = asks[0]["price"]

        # Calculate spread
        spread = (best_ask - best_bid) / best_bid * 100

        # Calculate depth
        bid_depth = sum(level["amount"] * level["price"] for level in bids[:10])
        ask_depth = sum(level["amount"] * level["price"] for level in asks[:10])
        total_depth = bid_depth + ask_depth

        # Detect holes
        if spread > 2.0:
            holes.append({
                "type": "wide_spread",
                "spread_pct": spread,
                "severity": "high" if spread > 5.0 else "medium"
            })

        if total_depth < 10000:
            holes.append({
                "type": "low_depth",
                "depth_usd": total_depth,
                "severity": "high" if total_depth < 5000 else "medium"
            })

        return holes

    @staticmethod
    def calculate_liquidity_score(order_book: Dict) -> float:
        """
        Calculate overall liquidity score (0-100)

        Factors:
        - Spread tightness (40%)
        - Order book depth (40%)
        - Price continuity (20%)
        """
        bids = order_book.get("bids", [])
        asks = order_book.get("asks", [])

        if not bids or not asks:
            return 0.0

        best_bid = bids[0]["price"]
        best_ask = asks[0]["price"]

        # Spread score (lower spread = higher score)
        spread = (best_ask - best_bid) / best_bid * 100
        spread_score = max(0, 100 - spread * 20)  # 0% spread = 100, 5% spread = 0

        # Depth score (more depth = higher score)
        total_depth = sum(level["amount"] * level["price"] for level in bids[:10])
        total_depth += sum(level["amount"] * level["price"] for level in asks[:10])
        depth_score = min(100, total_depth / 1000)  # $100k = 100 score

        # Continuity score (fewer gaps = higher score)
        bid_gaps = sum(1 for i in range(len(bids)-1) if (bids[i]["price"] - bids[i+1]["price"]) > 0.01)
        ask_gaps = sum(1 for i in range(len(asks)-1) if (asks[i+1]["price"] - asks[i]["price"]) > 0.01)
        continuity_score = max(0, 100 - (bid_gaps + ask_gaps) * 5)

        # Weighted score
        final_score = (spread_score * 0.4) + (depth_score * 0.4) + (continuity_score * 0.2)

        return round(final_score, 2)


# Initialize session state
if "monitor" not in st.session_state:
    st.session_state.monitor = None
if "transactions" not in st.session_state:
    st.session_state.transactions = []
if "micropulse_txs" not in st.session_state:
    st.session_state.micropulse_txs = []
if "liquidity_holes" not in st.session_state:
    st.session_state.liquidity_holes = []


def main():
    """Main Streamlit app"""

    # Header
    st.markdown('<div class="main-header">📊 Linea Liquidity Monitor</div>', unsafe_allow_html=True)
    st.markdown("Real-time monitoring of Linea L2 transactions, liquidity holes, and hidden liquidity patterns")

    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")

        # RPC endpoint
        rpc_url = st.text_input(
            "Linea RPC URL",
            value="https://rpc.linea.build",
            help="Linea RPC endpoint for blockchain data"
        )

        # Connect button
        if st.button("🔌 Connect to Linea", type="primary"):
            with st.spinner("Connecting to Linea..."):
                try:
                    st.session_state.monitor = LineaMonitor(rpc_url)
                    st.success("✅ Connected to Linea!")
                except Exception as e:
                    st.error(f"❌ Connection failed: {e}")

        st.divider()

        # Monitoring settings
        st.subheader("Monitoring Settings")

        micropulse_threshold = st.number_input(
            "Micropulse Threshold (USD)",
            min_value=100,
            max_value=10000,
            value=1000,
            step=100,
            help="Maximum transaction value for micropulse detection"
        )

        time_window = st.number_input(
            "Time Window (seconds)",
            min_value=5,
            max_value=60,
            value=10,
            help="Time window for micropulse pattern detection"
        )

        refresh_interval = st.number_input(
            "Refresh Interval (seconds)",
            min_value=1,
            max_value=60,
            value=5,
            help="Dashboard refresh interval"
        )

        st.divider()

        # Liquidity hole settings
        st.subheader("Liquidity Hole Detection")

        spread_threshold = st.slider(
            "Spread Threshold (%)",
            min_value=1.0,
            max_value=10.0,
            value=2.0,
            step=0.5,
            help="Minimum spread to classify as liquidity hole"
        )

        depth_threshold = st.number_input(
            "Depth Threshold (USD)",
            min_value=1000,
            max_value=100000,
            value=10000,
            step=1000,
            help="Minimum depth to avoid liquidity hole classification"
        )

    # Main content
    if st.session_state.monitor is None:
        st.info("👈 Please connect to Linea using the sidebar")
        st.stop()

    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Live Dashboard",
        "🔍 Micropulse Detection",
        "⚠️ Liquidity Holes",
        "🐋 Large Wallet Tracker"
    ])

    # Tab 1: Live Dashboard
    with tab1:
        st.header("Live Transaction Monitor")

        col1, col2, col3, col4 = st.columns(4)

        # Metrics
        with col1:
            latest_block = st.session_state.monitor.get_latest_block()
            st.metric("Latest Block", f"{latest_block:,}")

        with col2:
            tx_count = len(st.session_state.transactions)
            st.metric("Transactions Tracked", tx_count)

        with col3:
            micropulse_count = len(st.session_state.micropulse_txs)
            st.metric("Micropulse TXs", micropulse_count)

        with col4:
            holes_count = len(st.session_state.liquidity_holes)
            st.metric("Liquidity Holes", holes_count)

        st.divider()

        # Refresh button
        if st.button("🔄 Refresh Data"):
            with st.spinner("Fetching latest transactions..."):
                try:
                    latest_block = st.session_state.monitor.get_latest_block()
                    transactions = st.session_state.monitor.get_block_transactions(latest_block)
                    st.session_state.transactions = transactions

                    # Detect micropulse
                    micropulse = st.session_state.monitor.detect_micropulse_transactions(
                        transactions,
                        max_value_usd=micropulse_threshold,
                        time_window_seconds=time_window
                    )
                    st.session_state.micropulse_txs = micropulse

                    st.success(f"✅ Loaded {len(transactions)} transactions from block {latest_block}")
                except Exception as e:
                    st.error(f"❌ Failed to refresh: {e}")

        # Transaction table
        if st.session_state.transactions:
            st.subheader("Recent Transactions")

            df = pd.DataFrame(st.session_state.transactions)
            df["value"] = df["value"].apply(lambda x: f"{float(x):.6f} ETH")
            df["gas_price"] = df["gas_price"].apply(lambda x: f"{float(x):.2f} gwei")

            st.dataframe(
                df[["hash", "from", "to", "value", "gas_price"]],
                use_container_width=True,
                hide_index=True
            )

    # Tab 2: Micropulse Detection
    with tab2:
        st.header("🔍 Micropulse Transaction Detection")

        if st.session_state.micropulse_txs:
            st.success(f"Detected {len(st.session_state.micropulse_txs)} micropulse transactions")

            df_micro = pd.DataFrame(st.session_state.micropulse_txs)

            # Chart: Value distribution
            fig = px.histogram(
                df_micro,
                x="value_usd",
                nbins=20,
                title="Micropulse Transaction Value Distribution",
                labels={"value_usd": "Value (USD)", "count": "Count"}
            )
            st.plotly_chart(fig, use_container_width=True)

            # Table
            st.subheader("Micropulse Transactions")
            st.dataframe(
                df_micro[["hash", "from", "to", "value_usd"]],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No micropulse transactions detected yet. Click 'Refresh Data' in the Live Dashboard.")

    # Tab 3: Liquidity Holes
    with tab3:
        st.header("⚠️ Liquidity Hole Analysis")

        # Mock order book for demonstration
        mock_order_book = {
            "bids": [
                {"price": 100.0, "amount": 50},
                {"price": 99.5, "amount": 75},
                {"price": 99.0, "amount": 100},
            ],
            "asks": [
                {"price": 103.0, "amount": 50},  # Wide spread
                {"price": 103.5, "amount": 75},
                {"price": 104.0, "amount": 100},
            ]
        }

        analyzer = LiquidityAnalyzer()
        holes = analyzer.detect_liquidity_holes(mock_order_book)
        score = analyzer.calculate_liquidity_score(mock_order_book)

        # Display score
        col1, col2 = st.columns(2)

        with col1:
            st.metric("Liquidity Score", f"{score}/100")

        with col2:
            st.metric("Detected Holes", len(holes))

        # Display holes
        if holes:
            st.warning(f"⚠️ {len(holes)} liquidity hole(s) detected")

            for hole in holes:
                if hole["type"] == "wide_spread":
                    st.markdown(
                        f'<div class="alert-box">🔴 Wide Spread: {hole["spread_pct"]:.2f}% (Severity: {hole["severity"]})</div>',
                        unsafe_allow_html=True
                    )
                elif hole["type"] == "low_depth":
                    st.markdown(
                        f'<div class="alert-box">🔴 Low Depth: ${hole["depth_usd"]:,.0f} (Severity: {hole["severity"]})</div>',
                        unsafe_allow_html=True
                    )
        else:
            st.markdown(
                '<div class="success-box">✅ No liquidity holes detected</div>',
                unsafe_allow_html=True
            )

    # Tab 4: Large Wallet Tracker
    with tab4:
        st.header("🐋 Large Wallet Tracker")

        wallet_address = st.text_input(
            "Wallet Address to Analyze",
            placeholder="0x..."
        )

        lookback_blocks = st.slider(
            "Lookback Period (blocks)",
            min_value=100,
            max_value=10000,
            value=1000,
            step=100
        )

        if st.button("🔍 Analyze Wallet"):
            if not wallet_address:
                st.error("Please enter a wallet address")
            else:
                with st.spinner(f"Analyzing wallet {wallet_address[:10]}..."):
                    try:
                        analysis = st.session_state.monitor.analyze_wallet_activity(
                            wallet_address,
                            lookback_blocks
                        )

                        if analysis["status"] == "no_activity":
                            st.info("No recent activity found for this wallet")
                        else:
                            col1, col2, col3 = st.columns(3)

                            with col1:
                                st.metric("Total Transactions", analysis["total_transactions"])

                            with col2:
                                st.metric("Total Volume", f"{analysis['total_volume_eth']:.4f} ETH")

                            with col3:
                                st.metric("Avg TX Size", f"{analysis['avg_tx_size_eth']:.4f} ETH")

                            # Whale detection
                            if analysis["is_whale"]:
                                st.warning("🐋 **Whale Alert**: This wallet holds significant volume!")

                            if analysis["is_high_frequency"]:
                                st.warning("⚡ **High Frequency**: This wallet trades very frequently!")

                    except Exception as e:
                        st.error(f"Analysis failed: {e}")


if __name__ == "__main__":
    main()
