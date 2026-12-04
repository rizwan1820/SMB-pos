from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=6)
    business_id: UUID | None = None
    role_id: UUID

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str):
        value = value.strip()

        if not value:
            raise ValueError("Name is required")

        return value

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class UserRoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role_id: UUID


class EmployeeInvite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=50)
    designation: str | None = Field(default=None, max_length=100)
    address: str | None = Field(default=None, max_length=500)
    role_id: UUID

    @field_validator("first_name", "last_name")
    @classmethod
    def nonblank_name(cls, value: str) -> str:
        result = value.strip()
        if not result:
            raise ValueError("Name is required")
        return result


class EmployeeInviteActivation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invitation_id: UUID
    access_token: str = Field(min_length=20, max_length=8192)
    refresh_token: str = Field(min_length=20, max_length=8192)
    password: str = Field(min_length=12, max_length=128)


class EmployeeInviteCompletion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invitation_id: UUID
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
