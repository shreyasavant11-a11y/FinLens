from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class Holding(BaseModel):
    symbol: str
    quantity: float = Field(gt=0)

    @field_validator("symbol")
    @classmethod
    def clean_symbol(cls, v: str) -> str:
        v = v.strip().upper()
        if not v:
            raise ValueError("symbol cannot be empty")
        return v


class RiskRequest(BaseModel):
    holdings: List[Holding] = Field(min_length=1)
    investment_amount: Optional[float] = Field(default=None, gt=0)
    risk_preference: Literal["conservative", "moderate", "aggressive"] = "moderate"
    period: str = "1y"
    benchmark: str = "^NSEI"

    @field_validator("risk_preference", mode="before")
    @classmethod
    def lower_pref(cls, v):
        return v.strip().lower() if isinstance(v, str) else v


class RiskContributor(BaseModel):
    symbol: str
    contribution: float          # share of total portfolio risk, e.g. 0.60 = 60%


class RiskResponse(BaseModel):
    risk_level: Literal["Low", "Medium", "High"]
    portfolio_value: float
    annualized_volatility: float  # 0.20 means 20%
    max_drawdown: float           # -0.15 means a 15% drawdown
    sharpe_ratio: float
    risk_contributors: List[RiskContributor] = Field(default_factory=list)
    explanation: List[str] = Field(default_factory=list)