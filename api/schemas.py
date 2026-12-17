from pydantic import BaseModel, ConfigDict, Field, field_validator


class HeroCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str = Field(min_length=1, max_length=20, pattern=r"^[\wА-Яа-яЁё -]+$")
    heroClassCode: str = Field(min_length=1, max_length=30)

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value):
        if not value.strip():
            raise ValueError("Имя героя не может быть пустым")
        return value


class PurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    itemCode: str = Field(min_length=1, max_length=80)


class InventoryActionRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    inventoryIndex: int = Field(ge=0)


class ExpeditionRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    locationCode: str = Field(min_length=1, max_length=80)
    tacticCode: str = Field(default="balanced", min_length=1, max_length=40)
    seed: int | None = None


class ApiError(BaseModel):
    code: str
    message: str
