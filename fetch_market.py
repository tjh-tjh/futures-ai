
import akshare as ak
import pandas as pd
import json
import os
import time
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")

EXCHANGES = {
    "dce": "大商所",
    "czce": "郑商所",
    "shfe": "上期所",
    "ine": "上海国际能源交易中心",
    "gfex": "广期所",
    "cffex": "中金所",
}

def clean(value):
    try:
        if pd.isna(value):
            return None
        if hasattr(value, "item"):
            value = value.item()
        if isinstance(value, (int, float, str, bool)):
            return value
        return str(value)
    except Exception:
        return None

def get_api(*names):
    for name in names:
        func = getattr(ak, name, None)
        if callable(func):
            return func
    raise RuntimeError("AKShare接口不存在：" + "/".join(names))
def identify_main_contract(products):
    groups = {}

    for item in products:
        product = item.get("product")
        if not product:
            continue

        if product not in groups:
            groups[product] = []

        groups[product].append(item)

    main_contracts = {}

    for product, contracts in groups.items():
        valid = [
            x for x in contracts
            if x.get("last_price") is not None
        ]

        if not valid:
            continue

        valid.sort(
            key=lambda x: (
                float(x.get("volume") or 0),
                float(x.get("open_interest") or 0)
            ),
            reverse=True
        )

        main_contracts[product] = valid[0].get("contract")

    return main_contracts
def main():
    now = datetime.now(TZ).isoformat(timespec="seconds")

    results = []
    errors = []
    product_count = 0

    # 获取新浪公开期货品种代码表
    try:
        mark_api = get_api("futures_symbol_mark")
        mark_df = mark_api()

        if mark_df is None or mark_df.empty:
            raise RuntimeError("品种代码表为空")

        if "symbol" not in mark_df.columns:
            raise RuntimeError(
                "品种代码表没有symbol字段：" +
                str(list(mark_df.columns))
            )

    except Exception as e:
        raise RuntimeError("获取品种目录失败：" + str(e))

    # 兼容不同版本的AKShare接口名称
    realtime_api = get_api(
        "futures_zh_realtime",
        "futures_zh_realtime_sina"
    )

    symbols = mark_df["symbol"].dropna().astype(str).unique()

    print("发现品种数量：", len(symbols))

    for symbol in symbols:
        product_count += 1
        print("正在采集：", symbol)

        try:
            df = realtime_api(symbol=symbol)

            if df is None or df.empty:
                errors.append({
                    "product": symbol,
                    "error": "没有返回行情"
                })
                continue

            for _, row in df.iterrows():
                exchange_code = str(
                    row.get("exchange", "")
                ).lower().strip()

                if exchange_code not in EXCHANGES:
                    continue

                results.append({
                    "product": symbol,
                    "contract": clean(row.get("symbol")),
                    "name": clean(row.get("name")),
                    "exchange_code": exchange_code,
                    "exchange": EXCHANGES[exchange_code],
                    "last_price": clean(row.get("trade")),
                    "open": clean(row.get("open")),
                    "high": clean(row.get("high")),
                    "low": clean(row.get("low")),
                    "close": clean(row.get("close")),
                    "settlement": clean(row.get("settlement")),
                    "previous_settlement": clean(
                        row.get("presettlement")
                    ),
                    "bid": clean(row.get("bidprice1")),
                    "ask": clean(row.get("askprice1")),
                    "bid_volume": clean(row.get("bidvol1")),
                    "ask_volume": clean(row.get("askvol1")),
                    "volume": clean(row.get("volume")),
                    "open_interest": clean(row.get("position")),
                    "quote_time": clean(row.get("ticktime")),
                    "collected_at": now
                })

        except Exception as e:
            errors.append({
                "product": symbol,
                "error": str(e)[:300]
            })

        # 降低连续请求频率，减轻公开接口压力
        time.sleep(0.3)
main_contracts = identify_main_contract(results)
    exchange_summary = {}

    for code, name in EXCHANGES.items():
        exchange_summary[code] = {
            "name": name,
            "contract_count": sum(
                1 for item in results
                if item["exchange_code"] == code
            )
        }

    output = {
        "system": "期货智控 AI",
        "version": "2.2",
        "source": "AKShare / 新浪财经公开期货行情",
        "data_type": "公开行情测试，非交易所直连",
        "realtime_guaranteed": False,
        "generated_at": now,
        "timezone": "Asia/Shanghai",
        "exchange_count": len(EXCHANGES),
        "product_count": product_count,
        "contract_count": len(results),
        "error_count": len(errors),
        "exchanges": exchange_summary,
        "products": results,
        "errors": errors"main_contracts": main_contracts,
    }

    os.makedirs("data", exist_ok=True)

    with open(
        "data/market.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            output,
            file,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        )

    print("行情采集结束")
    print("品种数量：", product_count)
    print("合约数量：", len(results))
    print("异常数量：", len(errors))
    print("数据文件：data/market.json")

if __name__ == "__main__":
    main()
