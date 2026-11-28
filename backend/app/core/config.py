"""Application settings.

Every value can be overridden with an environment variable (prefix ``T2T_``)
or a ``.env`` file in the project root, e.g.::

    T2T_PORT=9000
    T2T_FEES__BITPIN_SELL_PCT=0.25
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class FeeDefaults(BaseModel):
    """Default fees for each hop of the transfer route.

    Percentages are expressed in percent (0.10 means 0.10 %), network fees in TRX.
    """

    coinjar_trade_pct: float = Field(0.10, ge=0, le=100, description="CoinJar Exchange trading fee")
    coinjar_withdrawal_trx: float = Field(
        1.5, ge=0, description="CoinJar TRX withdrawal fee (dynamic, check the quote in the app)"
    )
    wallet_transfer_trx: float = Field(
        0.3, ge=0, description="Your Trust Wallet -> father's Trust Wallet network fee"
    )
    bitpin_deposit_trx: float = Field(
        0.3, ge=0, description="Father's Trust Wallet -> BitPin deposit network fee"
    )
    bitpin_sell_pct: float = Field(0.35, ge=0, le=100, description="BitPin trading fee when selling")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="T2T_",
        env_nested_delimiter="__",
        env_file=PROJECT_ROOT / ".env",
        extra="ignore",
    )

    host: str = "127.0.0.1"
    port: int = 8000
    cache_ttl_seconds: int = 60
    http_timeout_seconds: float = 12.0
    user_agent: str = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    )
    frontend_dist: Path = PROJECT_ROOT / "frontend" / "dist"
    fees: FeeDefaults = FeeDefaults()


@lru_cache
def get_settings() -> Settings:
    return Settings()
