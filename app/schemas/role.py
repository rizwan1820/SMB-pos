from pydantic import BaseModel, ConfigDict, Field


class RoleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    permission_names: list[str] = Field(default_factory=list, max_length=50)


class RoleUpdate(RoleCreate):
    expected_name: str = Field(min_length=1, max_length=100)
    expected_permission_names: list[str] = Field(default_factory=list, max_length=50)
