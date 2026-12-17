# Lab 6 — REST API для RPG (Python)

REST API добавлено отдельным слоем поверх существующего `GameFacade`. Старая игра не удалена и продолжает запускаться из Terminal.

## Установка

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## Запуск старой игры

```bash
python main.py
```

Игра Lab 4:

```bash
python lab4_main.py
```

## Запуск REST API

```bash
python run_api.py
```

Откройте Swagger UI: <http://127.0.0.1:8000/docs>

OpenAPI schema: <http://127.0.0.1:8000/openapi>

## Реализованные операции

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/api/v1/hero-classes` | Классы и стартовое снаряжение |
| GET | `/api/v1/locations` | Локации |
| GET | `/api/v1/tactics` | Тактики |
| GET | `/api/v1/shop/items` | Ассортимент магазина |
| GET | `/api/v1/heroes` | Список героев |
| POST | `/api/v1/heroes` | Создание героя |
| GET | `/api/v1/heroes/{hero_name}` | Состояние героя, инвентарь, экипировка и достижения |
| POST | `/api/v1/heroes/{hero_name}/purchases` | Покупка предмета |
| POST | `/api/v1/heroes/{hero_name}/sales` | Продажа предмета из инвентаря |
| POST | `/api/v1/heroes/{hero_name}/equipment-changes` | Экипировка предмета |
| POST | `/api/v1/heroes/{hero_name}/expeditions` | Экспедиция |
| GET | `/api/v1/heroes/{hero_name}/expeditions` | Журнал экспедиций с момента запуска API |

## Примеры JSON

Создать героя:

```json
{
  "name": "Arthur",
  "heroClassCode": "warrior"
}
```

Купить предмет:

```json
{
  "itemCode": "chainmail"
}
```

Продать или экипировать предмет по индексу в инвентаре (индексация начинается с нуля):

```json
{
  "inventoryIndex": 0
}
```

Начать экспедицию:

```json
{
  "locationCode": "forest",
  "tacticCode": "balanced",
  "seed": 7
}
```

## Тесты

```bash
python -m pytest -q
```

Ошибки API возвращаются в едином формате `{ "code": "...", "message": "..." }`.
