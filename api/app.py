from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from rpg.core import UnknownCodeError
from rpg.lab4 import GameFacade

from .mapper import expedition_to_dict, hero_to_dict, item_to_dict
from .service import GameApiService
from .schemas import (
    ApiError, ExpeditionRequest, HeroCreate, InventoryActionRequest,
    PurchaseRequest,
)


class ApiProblem(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message


def create_app(save_path="saves/api_heroes.json"):
    app = FastAPI(
        title="RPG Game API",
        description="REST API for the RPG game. The original Terminal game remains available.",
        version="1.0.0",
        docs_url="/docs",
        openapi_url="/openapi",
    )
    facade = GameFacade(save_path=save_path)
    service = GameApiService(facade)
    app.state.game = facade
    app.state.api_service = service

    @app.exception_handler(ApiProblem)
    async def api_problem_handler(request: Request, exc: ApiProblem):
        return JSONResponse(
            status_code=exc.status_code,
            content=ApiError(code=exc.code, message=exc.message).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        message = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        )
        return JSONResponse(
            status_code=400,
            content=ApiError(code="VALIDATION_ERROR", message=message).model_dump(),
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception):
        # Do not expose implementation details or tracebacks to API clients.
        return JSONResponse(
            status_code=500,
            content=ApiError(code="INTERNAL_ERROR", message="Внутренняя ошибка сервера").model_dump(),
        )

    def get_hero_or_404(name):
        try:
            return service.get_hero(name)
        except ValueError as exc:
            raise ApiProblem(404, "HERO_NOT_FOUND", str(exc)) from exc

    @app.get("/api/v1/hero-classes", tags=["Catalog"])
    def hero_classes():
        result = []
        for hero_class in service.get_hero_classes():
            kit = service.get_starter_kit(hero_class)
            result.append({
                "code": hero_class.code,
                "name": hero_class.display_name,
                "baseHealth": hero_class.base_health,
                "starterKit": {
                    "weapon": item_to_dict(kit.create_weapon()),
                    "armor": item_to_dict(kit.create_armor()),
                },
            })
        return result

    @app.get("/api/v1/locations", tags=["Catalog"])
    def locations():
        return [{"code": x.code, "name": x.display_name,
                 "recommendedLevel": x.recommended_level}
                for x in service.get_locations()]

    @app.get("/api/v1/tactics", tags=["Catalog"])
    def tactics():
        return [{"code": code, "name": tactic.display_name,
                 "description": {
                     "balanced": "Обычная атака каждый раунд",
                     "aggressive": "Периодически наносит усиленный удар",
                     "cautious": "Защищается при низком здоровье",
                 }.get(code, "")}
                for code, tactic in service.get_tactics()]

    @app.get("/api/v1/shop/items", tags=["Shop"])
    def shop_items():
        return [item_to_dict(item) for item in service.get_shop_items()]

    @app.get("/api/v1/heroes", tags=["Heroes"])
    def heroes():
        return [hero_to_dict(hero, service) for hero in service.get_heroes()]

    @app.post("/api/v1/heroes", status_code=status.HTTP_201_CREATED, tags=["Heroes"])
    def create_hero(body: HeroCreate, request: Request):
        try:
            hero = service.create_hero(body.name, body.heroClassCode)
        except ValueError as exc:
            raise ApiProblem(409, "HERO_ALREADY_EXISTS", str(exc)) from exc
        except UnknownCodeError as exc:
            raise ApiProblem(400, "UNKNOWN_HERO_CLASS", str(exc)) from exc
        from urllib.parse import quote
        location = str(request.base_url).rstrip("/") + f"/api/v1/heroes/{quote(hero.name, safe='')}"
        return JSONResponse(
            status_code=201,
            headers={"Location": location},
            content=hero_to_dict(hero, service),
        )

    @app.get("/api/v1/heroes/{hero_name}", tags=["Heroes"])
    def get_hero(hero_name: str):
        return hero_to_dict(get_hero_or_404(hero_name), service)

    @app.post("/api/v1/heroes/{hero_name}/purchases", tags=["Game actions"])
    def purchase(hero_name: str, body: PurchaseRequest):
        get_hero_or_404(hero_name)
        try:
            item = service.purchase(hero_name, body.itemCode)
        except RuntimeError as exc:
            raise ApiProblem(409, "INSUFFICIENT_GOLD", str(exc)) from exc
        except UnknownCodeError as exc:
            raise ApiProblem(404, "ITEM_NOT_FOUND", str(exc)) from exc
        hero = service.get_hero(hero_name)
        return {"item": item_to_dict(item), "hero": hero_to_dict(hero, service)}

    @app.post("/api/v1/heroes/{hero_name}/sales", tags=["Game actions"])
    def sale(hero_name: str, body: InventoryActionRequest):
        get_hero_or_404(hero_name)
        try:
            item, price = service.sale(hero_name, body.inventoryIndex)
        except IndexError as exc:
            raise ApiProblem(400, "INVALID_INVENTORY_INDEX", str(exc)) from exc
        hero = service.get_hero(hero_name)
        return {"item": item_to_dict(item), "price": price,
                "hero": hero_to_dict(hero, service)}

    @app.post("/api/v1/heroes/{hero_name}/equipment-changes", tags=["Game actions"])
    def equipment_change(hero_name: str, body: InventoryActionRequest):
        get_hero_or_404(hero_name)
        try:
            item = service.equipment_change(hero_name, body.inventoryIndex)
        except IndexError as exc:
            raise ApiProblem(400, "INVALID_INVENTORY_INDEX", str(exc)) from exc
        except ValueError as exc:
            raise ApiProblem(409, "ITEM_CANNOT_BE_EQUIPPED", str(exc)) from exc
        hero = service.get_hero(hero_name)
        return {"item": item_to_dict(item), "hero": hero_to_dict(hero, service)}

    @app.post("/api/v1/heroes/{hero_name}/expeditions", tags=["Game actions"])
    def expedition(hero_name: str, body: ExpeditionRequest):
        get_hero_or_404(hero_name)
        try:
            report = service.expedition(hero_name, body.locationCode, body.tacticCode, body.seed)
        except UnknownCodeError as exc:
            raise ApiProblem(404, "UNKNOWN_GAME_CODE", str(exc)) from exc
        except KeyError as exc:
            raise ApiProblem(404, "UNKNOWN_TACTIC", f"Неизвестная тактика: {exc.args[0]}") from exc
        hero = service.get_hero(hero_name)
        return expedition_to_dict(report, hero, service)

    @app.get("/api/v1/heroes/{hero_name}/expeditions", tags=["Game actions"])
    def expedition_journal(hero_name: str):
        try:
            return service.get_journal(hero_name)
        except ValueError as exc:
            raise ApiProblem(404, "HERO_NOT_FOUND", str(exc)) from exc

    return app


app = create_app()
