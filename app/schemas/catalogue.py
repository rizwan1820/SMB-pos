from pydantic import BaseModel, ConfigDict, Field, field_validator


class CatalogueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):
        return value.strip() if isinstance(value, str) else value


class CatalogueUpdate(CatalogueCreate):
    pass
