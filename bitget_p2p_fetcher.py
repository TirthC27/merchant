#!/usr/bin/env python3
"""
Bitget P2P Ads Fetcher - Clean Version
Uses official Bitget P2P API with authentication
Filters ads for ₹5,000 trading amount - TOP 5 ONLY
"""

import requests
import time
import hmac
import hashlib
import base64


def test_bitget_connectivity():
    """Test basic connectivity to Bitget"""
    print("🔍 Testing Bitget API connectivity...")

    test_endpoints = [
        "/api/v2/public/time",
        "/api/v1/public/time",
        "/api/spot/v1/public/time"
    ]

    base_url = "https://api.bitget.com"

    for endpoint in test_endpoints:
        try:
            response = requests.get(base_url + endpoint, timeout=5)
            if response.status_code == 200:
                print(f"✅ {endpoint} - Working")
                return True
            else:
                print(f"❌ {endpoint} - Failed ({response.status_code})")
        except Exception as e:
            print(f"❌ {endpoint} - Error: {e}")

    print("❌ Unable to connect to Bitget API")
    return False


class BitgetP2PClient:
    """Bitget P2P API Client with authentication"""

    def __init__(self, api_key, secret_key, passphrase):
        self.api_key = api_key
        self.secret_key = secret_key
        self.passphrase = passphrase
        self.base_url = "https://api.bitget.com"

    def _generate_signature(self, timestamp, method, request_path, body=""):
        """Generate HMAC SHA256 signature"""
        message = timestamp + method.upper() + request_path + body
        signature = base64.b64encode(
            hmac.new(
                self.secret_key.encode('utf-8'),
                message.encode('utf-8'),
                hashlib.sha256
            ).digest()
        ).decode('utf-8')
        return signature

    def _get_auth_headers(self, method, request_path, body=""):
        """Generate auth headers"""
        timestamp = str(int(time.time() * 1000))
        signature = self._generate_signature(timestamp, method, request_path, body)

        return {
            'ACCESS-KEY': self.api_key,
            'ACCESS-SIGN': signature,
            'ACCESS-TIMESTAMP': timestamp,
            'ACCESS-PASSPHRASE': self.passphrase,
            'Content-Type': 'application/json',
            'locale': 'en-US'
        }

    def get_p2p_advertisements(self, side="buy", coin="USDT", fiat="INR", status="online", limit=20):
        """Fetch P2P advertisements"""
        endpoint = "/api/v2/p2p/advList"

        end_time = int(time.time() * 1000)
        start_time = end_time - (7 * 24 * 60 * 60 * 1000)

        params = {
            "startTime": str(start_time),
            "endTime": str(end_time),
            "side": side.lower(),
            "coin": coin.upper(),
            "fiat": fiat.upper(),
            "status": status.lower(),
            "limit": str(min(limit, 20)),
            "sourceType": "competitior"
        }

        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        request_path = f"{endpoint}?{query_string}"

        try:
            print(f"🔄 Fetching {side.upper()} {coin}/{fiat} advertisements...")
            print(f"📅 Time range: {self._format_timestamp(start_time)} to {self._format_timestamp(end_time)}")

            headers = self._get_auth_headers("GET", request_path)
            url = self.base_url + endpoint
            response = requests.get(url, params=params, headers=headers, timeout=15)

            if response.status_code == 200:
                data = response.json()
                if data.get("code") == "00000":
                    print("✅ Successfully fetched P2P advertisements!")
                    return data.get("data", {})
                else:
                    print(f"❌ API Error: {data.get('msg', 'Unknown error')}")
                    return None
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                print(f"Response: {response.text[:300]}")
                return None

        except Exception as e:
            print(f"❌ Request failed: {e}")
            return None

    def _format_timestamp(self, timestamp_ms):
        """Convert timestamp to readable format"""
        return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(timestamp_ms / 1000))


def display_p2p_advertisements(data, side, coin, fiat, target_amount=5000):
    """Display TOP 5 ads only where target_amount can be traded"""
    if not data or "advList" not in data:
        print("❌ No advertisement data found")
        return

    adv_list = data["advList"]

    if not adv_list:
        print(f"❌ No {side.upper()} advertisements found for {coin}/{fiat}")
        return

    # 🎯 Filter ads where target_amount (₹5000) falls within min-max range
    filtered_ads = []
    for adv in adv_list:
        min_amount = float(adv.get("minTradeAmount", 0))
        max_amount = float(adv.get("maxTradeAmount", 0))
        
        if min_amount <= target_amount <= max_amount:
            filtered_ads.append(adv)

    if not filtered_ads:
        print(f"❌ No {side.upper()} advertisements found for ₹{target_amount:,} trading amount")
        return

    # ✅ Sort by best price
    if side.lower() == "buy":
        filtered_ads.sort(key=lambda x: float(x.get("price", 0)), reverse=True)
    else:
        filtered_ads.sort(key=lambda x: float(x.get("price", float('inf'))))

    # 🎯 GET ONLY TOP 5 ADS
    top_5_ads = filtered_ads[:5]

    print(f"\n🎯 TOP 5 {side.upper()} Ads for {coin}/{fiat} (₹{target_amount:,} tradeable)")
    print("📊 Sorted by BEST PRICE")
    print("=" * 85)

    # 🔥 LOOP THROUGH TOP 5 ONLY
    for i, adv in enumerate(top_5_ads, 1):
        price = float(adv.get("price", 0))
        min_amount = float(adv.get("minTradeAmount", 0))
        max_amount = float(adv.get("maxTradeAmount", 0))
        completion_rate = float(adv.get("turnoverRate", 0)) * 100
        total_trades = adv.get("turnoverNum", "0")
        fiat_symbol = adv.get("fiatSymbol", "₹")

        # Calculate USDT amount for ₹5000
        usdt_amount = target_amount / price

        best_indicator = "🌟 BEST PRICE" if i == 1 else ""

        print(f"\n🏪 Ad #{i} {best_indicator}")
        print(f"   💰 Price: {fiat_symbol}{price:,.4f} per {coin}")
        print(f"   🎯 For ₹{target_amount:,}: Get {usdt_amount:.4f} {coin}")
        print(f"   📊 Range: {fiat_symbol}{min_amount:,.0f} - {fiat_symbol}{max_amount:,.0f}")
        print(f"   ⭐ Success Rate: {completion_rate:.1f}% ({total_trades} trades)")
        print("-" * 85)


def main():
    """Main function"""
    print("🚀 Bitget P2P Ads Fetcher (TOP 5 - ₹5,000 Filter)")
    print("=" * 50)

    if not test_bitget_connectivity():
        print("❌ Cannot connect to Bitget. Exiting.")
        return

    try:
        from bitget_keys import API_KEY, SECRET_KEY, PASSPHRASE
        print("✅ API credentials loaded successfully")
    except ImportError:
        print("❌ Missing bitget_keys.py file!")
        return
    except Exception as e:
        print(f"❌ Error loading credentials: {e}")
        return

    client = BitgetP2PClient(API_KEY, SECRET_KEY, PASSPHRASE)
    target_amount = 5000  # ₹5,000

    print(f"\n📈 Fetching TOP 5 BUY advertisements for USDT/INR (₹{target_amount:,} filter)...")
    buy_data = client.get_p2p_advertisements("buy", "USDT", "INR")
    if buy_data:
        display_p2p_advertisements(buy_data, "buy", "USDT", "INR", target_amount)

    print(f"\n📉 Fetching TOP 5 SELL advertisements for USDT/INR (₹{target_amount:,} filter)...")
    sell_data = client.get_p2p_advertisements("sell", "USDT", "INR")
    if sell_data:
        display_p2p_advertisements(sell_data, "sell", "USDT", "INR", target_amount)

    print("\n🎉 P2P data fetch completed!")


if __name__ == "__main__":
    main()