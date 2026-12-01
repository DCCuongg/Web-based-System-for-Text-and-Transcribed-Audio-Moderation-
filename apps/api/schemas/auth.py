from datetime import datetime
from decimal import Decimal
from typing import Optional
import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=120)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    budget_limit_usd: Optional[Decimal]
    budget_used_usd: Decimal
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class AdminUserUpdateRequest(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(USER|ADMIN)$")
    is_active: Optional[bool] = None
    budget_limit_usd: Optional[Decimal] = Field(default=None, ge=0)
    reset_budget_used: bool = False