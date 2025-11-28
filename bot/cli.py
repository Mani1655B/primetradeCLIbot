import argparse
from .config import load_config
from .basic_bot import BasicBot
from .logging_config import setup_logger

logger = setup_logger()

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="PrimeTrade Futures Testnet Trading Bot")
    sub = p.add_subparsers(dest="command", required=True)

    m = sub.add_parser("market", help="Place a market order")
    m.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    m.add_argument("--side", required=True, choices=["BUY", "SELL"], help="Order side")
    m.add_argument("--quantity", type=float, help="Order quantity")
    m.add_argument("--usdt", type=float, help="Target notional in USDT (compute quantity)")

    l = sub.add_parser("limit", help="Place a limit order")
    l.add_argument("--symbol", required=True)
    l.add_argument("--side", required=True, choices=["BUY", "SELL"])
    l.add_argument("--quantity", type=float)
    l.add_argument("--usdt", type=float, help="Target notional in USDT (compute quantity)")
    l.add_argument("--price", required=True, type=float)
    l.add_argument("--timeInForce", default="GTC", choices=["GTC", "IOC", "FOK"])

    s = sub.add_parser("stop-limit", help="Place a stop-limit order (STOP)")
    s.add_argument("--symbol", required=True)
    s.add_argument("--side", required=True, choices=["BUY", "SELL"])
    s.add_argument("--quantity", required=True, type=float)
    s.add_argument("--price", required=True, type=float, help="Limit price once triggered")
    s.add_argument("--stopPrice", required=True, type=float, help="Trigger price")
    s.add_argument("--timeInForce", default="GTC", choices=["GTC", "IOC", "FOK"])

    q = sub.add_parser("status", help="Query an order status")
    q.add_argument("--symbol", required=True)
    q.add_argument("--orderId", required=True, type=int)
    return p


def main():
    parser = build_parser()
    args = parser.parse_args()
    config = load_config()
    bot = BasicBot(config)

    if args.command == "market":
        qty = args.quantity
        if args.usdt is not None:
            qty_dec = bot.compute_qty_for_notional(args.symbol, args.usdt)
            qty = float(qty_dec)
            logger.info(f"Computed quantity from notional {args.usdt} USDT at market: {qty}")
        if qty is None:
            parser.error("Provide --quantity or --usdt for market order")
        res = bot.place_market_order(args.symbol, args.side, qty)
    elif args.command == "limit":
        qty = args.quantity
        if args.usdt is not None:
            qty_dec = bot.compute_qty_for_notional(args.symbol, args.usdt, price=args.price)
            qty = float(qty_dec)
            logger.info(f"Computed quantity from notional {args.usdt} USDT at price {args.price}: {qty}")
        if qty is None:
            parser.error("Provide --quantity or --usdt for limit order")
        res = bot.place_limit_order(args.symbol, args.side, qty, args.price, args.timeInForce)
    elif args.command == "stop-limit":
        res = bot.place_stop_limit_order(args.symbol, args.side, args.quantity, args.price, args.stopPrice, args.timeInForce)
    elif args.command == "status":
        data = bot.get_order(args.symbol, args.orderId)
        logger.info(f"Order Status: {data}")
        print(data)
        return
    else:
        parser.error("Unknown command")
        return

    logger.info(f"Order Placed: {res}")
    print(res)

if __name__ == "__main__":
    main()
