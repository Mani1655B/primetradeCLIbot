import time
import hmac
import hashlib
import requests
from decimal import Decimal, ROUND_UP, getcontext
from urllib.parse import urlencode
getcontext().prec = 28
from dataclasses import dataclass
from typing import Optional, Dict, Any
from .config import AppConfig
from .logging_config import setup_logger

@dataclass
class OrderResult:
    symbol: str
    side: str
    type: str
    status: str
    orderId: int
    price: str
    origQty: str
    executedQty: str
    cumQuote: str
    clientOrderId: str

class BasicBot:
    def __init__(self, config: AppConfig):
        self.config = config
        self.logger = setup_logger()
        self.base_url = config.base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": config.api_key})

    def _sign_query(self, query: str) -> str:
        return hmac.new(self.config.api_secret.encode(), query.encode(), hashlib.sha256).hexdigest()

    def _request(self, method: str, path: str, params: Optional[Any] = None, signed: bool = False) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        # Convert params to ordered list of tuples to preserve order consistently
        if params is None:
            param_items = []
        elif isinstance(params, list):
            param_items = params[:]  # already ordered
        else:
            # dict-like; rely on insertion order
            param_items = list(params.items())

        if signed:
            param_items.append(("timestamp", str(int(time.time() * 1000))))
            param_items.append(("recvWindow", "5000"))
            query = urlencode(param_items, doseq=True)
            signature = self._sign_query(query)
            param_items.append(("signature", signature))
        self.logger.info(f"REQUEST {method} {path} params={param_items}")
        try:
            resp = self.session.request(method, url, params=param_items, timeout=15)
            if resp.status_code != 200:
                self.logger.error(f"API ERROR {resp.status_code}: {resp.text}")
                raise RuntimeError(f"Binance API error {resp.status_code}: {resp.text}")
            data = resp.json()
            self.logger.info(f"RESPONSE {data}")
            return data
        except requests.RequestException as e:
            self.logger.error(f"NETWORK ERROR: {e}")
            raise

    def get_price(self, symbol: str) -> Decimal:
        data = self._request("GET", "/fapi/v1/ticker/price", params=[("symbol", symbol)], signed=False)
        return Decimal(data["price"])  # type: ignore[index]

    def _get_symbol_info(self, symbol: str) -> Dict[str, Any]:
        info = self._request("GET", "/fapi/v1/exchangeInfo", signed=False)
        for s in info.get("symbols", []):
            if s.get("symbol") == symbol:
                return s
        raise ValueError(f"Symbol not found in exchangeInfo: {symbol}")

    def _get_step_size(self, symbol: str) -> Decimal:
        s = self._get_symbol_info(symbol)
        step = None
        for f in s.get("filters", []):
            if f.get("filterType") in ("MARKET_LOT_SIZE", "LOT_SIZE"):
                step = f.get("stepSize")
                if step and Decimal(step) > 0:
                    return Decimal(step)
        # Fallback step
        return Decimal("0.000001")

    def compute_qty_for_notional(self, symbol: str, notional_usdt: float, price: Optional[float] = None) -> Decimal:
        p = Decimal(str(price)) if price is not None else self.get_price(symbol)
        step = self._get_step_size(symbol)
        raw_qty = Decimal(str(notional_usdt)) / p
        # Round up to the nearest step size to ensure notional >= target
        q_steps = (raw_qty / step).to_integral_value(rounding=ROUND_UP)
        return (q_steps * step).normalize()

    def _validate_side(self, side: str):
        if side not in ("BUY", "SELL"):
            raise ValueError("side must be BUY or SELL")

    def _validate_positive(self, name: str, value: float):
        if value <= 0:
            raise ValueError(f"{name} must be > 0")

    def _place_order(self, symbol: str, side: str, type_: str, quantity: float, price: Optional[float] = None,
                     time_in_force: Optional[str] = None, stop_price: Optional[float] = None) -> OrderResult:
        self._validate_side(side)
        self._validate_positive("quantity", quantity)
        if price is not None:
            self._validate_positive("price", price)
        if stop_price is not None:
            self._validate_positive("stop_price", stop_price)
        params_list = [
            ("symbol", symbol),
            ("side", side),
            ("type", type_),
            ("quantity", str(quantity)),
        ]
        if price is not None:
            params_list.append(("price", str(price)))
        if time_in_force:
            params_list.append(("timeInForce", time_in_force))
        if stop_price is not None:
            params_list.append(("stopPrice", str(stop_price)))

        # Log the intended order parameters
        self.logger.info(f"NEW_ORDER params={params_list}")
        data = self._request("POST", "/fapi/v1/order", params=params_list, signed=True)
        return OrderResult(
            symbol=data.get("symbol"),
            side=data.get("side"),
            type=data.get("type"),
            status=data.get("status"),
            orderId=data.get("orderId"),
            price=str(data.get("price")),
            origQty=str(data.get("origQty")),
            executedQty=str(data.get("executedQty")),
            cumQuote=str(data.get("cumQuote")),
            clientOrderId=data.get("clientOrderId"),
        )

    def place_market_order(self, symbol: str, side: str, quantity: float) -> OrderResult:
        return self._place_order(symbol=symbol, side=side, type_="MARKET", quantity=quantity)

    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float, time_in_force: str = "GTC") -> OrderResult:
        return self._place_order(symbol=symbol, side=side, type_="LIMIT", quantity=quantity, price=price, time_in_force=time_in_force)

    def place_stop_limit_order(self, symbol: str, side: str, quantity: float, price: float, stop_price: float, time_in_force: str = "GTC") -> OrderResult:
        # Futures stop-limit: type STOP requires price + stopPrice
        return self._place_order(symbol=symbol, side=side, type_="STOP", quantity=quantity, price=price, stop_price=stop_price, time_in_force=time_in_force)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        self.logger.info(f"QUERY_ORDER symbol={symbol} orderId={order_id}")
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params, signed=True)
