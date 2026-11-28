
import akshare as ak
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

OUTPUT = "market.json"
TZ = ZoneInfo("Asia/Shanghai")

# 第一轮测试品种
TEST_PRODUCTS = [
    {"name": "甲醇", "code": "MA", "exchange": "CZCE"},
    {"name": "黄金", "code": "AU", "exchange": "SHFE"},
    {"name": "沪深300股指", "code": "IF", "exchange": "CFFEX"},
]

def clean_value(value):
    if value is None:
        return None
    try:
        if str(value).lower() in ("nan", "none", "nat", ""):
            return None
        return value.item() if hasattr(value, "item") else value
    except Exception:
        return str(value)

def fetch_product(product):
    try:
        df = ak.futures_zh_realtime(symbol=product["name"])

        if df is None or df.empty:
            raise ValueError("接口没有返回数据")

        records = []

        for _, row in df.iterrows():
            records.append({
                "contract": str(row.get("symbol", "")),
                "name": str(row.get("name", product["name"])),
                "exchange": product["exchange"],
                "product_code": product["code"],
                "last_price": clean_value(row.get("trade")),
                "open": clean_value(row.get("open")),
                "high": clean_value(row.get("high")),
                "low": clean_value(row.get("low")),
                "bid": clean_value(row.get("bidprice1")),
                "ask": clean_value(row.get("askprice1")),
                "volume": clean_value(row.get("volume")),
                "open_interest": clean_value(row.get("position")),
                "quote_time": str(row.get("ticktime", "")),
                "trade_date": str(row.get("tradedate", ""))
            })

        return {
            "product": product,
            "status": "success",
            "records": records
        }

    except Exception as error:
        return {
            "product": product,
            "status": "error",
            "error": str(error),
            "records": []
        }

def main():
    now = datetime.now(TZ).isoformat(timespec="seconds")
    results = []

    for product in TEST_PRODUCTS:
        print("正在获取：", product["name"])
        results.append(fetch_product(product))

    success_count = sum(
        1 for item in results if item["status"] == "success"
    )

    output = {
        "system": "期货智控 AI",
        "version": "2.1",
        "source": "AKShare / 新浪财经公开期货行情",
        "data_type": "公开行情接口采集，非交易所直连",
        "generated_at": now,
        "timezone": "Asia/Shanghai",
        "success_count": success_count,
        "total_products": len(TEST_PRODUCTS),
        "products": results
    }

    os.makedirs("data", exist_ok=True)

    with open("data/market.json", "w", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2)

    print("行情采集完成：", success_count, "/", len(TEST_PRODUCTS))
    print("数据保存位置：data/market.json")

if __name__ == "__main__":
    main()
