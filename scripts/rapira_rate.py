#!/usr/bin/env python3
"""Курс USDT/RUB с биржи Рапира → rate.json (ветка rates, читает приложение «Бюджет»).

Браузер с github.io сам спросить Рапиру не может: её API отвечает с
Access-Control-Allow-Origin: https://rapira.net. Поэтому курс раз в 5 минут забирает
GitHub Actions (.github/workflows/rapira-rate.yml) и кладёт файлом, который отдаётся с
raw.githubusercontent.com (там CORS открыт).

  bid  — цена, по которой USDT покупают: по ней Костя продаёт USDT за рубли (основной курс);
  ask  — цена продажи; history — дневные закрытия за ~400 дней (курс на дату бонуса).

Запуск:  python3 scripts/rapira_rate.py [куда положить rate.json]
"""
import json
import os
import sys
import time
import urllib.request

API = "https://api.rapira.net"
UA = {"User-Agent": "Mozilla/5.0 (budget-rate-fetch)", "Accept": "application/json"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def main(out):
    pair = next(x for x in get(API + "/open/market/rates")["data"] if x.get("symbol") == "USDT/RUB")
    bid, ask = float(pair["bidPrice"]), float(pair["askPrice"])
    if not (20 < bid < 500):                      # мусор вместо курса не публикуем
        raise SystemExit(f"подозрительный курс: {bid}")
    now = int(time.time())
    history = {}
    try:
        rows = get(f"{API}/market/history?symbol=USDT/RUB&from={(now - 400 * 86400) * 1000}"
                   f"&to={now * 1000}&resolution=1D")
        for ts, _o, _h, _l, close, *_ in rows:
            history[time.strftime("%Y-%m-%d", time.gmtime(ts / 1000))] = round(float(close), 2)
    except Exception as e:  # noqa: BLE001 — без истории текущий курс всё равно полезен
        print("history: не удалось:", repr(e), file=sys.stderr)
    data = {"source": "rapira", "symbol": "USDT/RUB", "bid": round(bid, 2), "ask": round(ask, 2),
            "ts": now, "run": os.environ.get("GITHUB_RUN_ID", "local"), "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
            "history": history}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"USDT/RUB bid {bid} ask {ask} · история {len(history)} дн. → {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "rate.json")
