# Лаба 4 — Структурные и поведенческие шаблоны (Python)

Проект развивает RPG из лабораторной №3. Требуется Python 3.10+; внешние библиотеки не нужны.

## Запуск

```bash
python lab4_main.py
```

Предыдущая версия лабораторной №3 сохранена: `python main.py`.

Сохранения героев записываются в `saves/heroes.json`.

## Паттерны лабораторной №4

| Паттерн | Реализация |
|---|---|
| Decorator | `rpg/lab4.py`: `PowerfulEnemy`, `ArmoredEnemy`, `DoubleStrikeEnemy` |
| Proxy | `FileHeroRepository`, `CachingHeroRepository` — JSON-хранилище с кэшем |
| Adapter | `HauntedWeaponEnemy` — превращает оружие в противника |
| Facade | `GameFacade` — единый интерфейс ко всем подсистемам |
| Strategy | `Tactic`, `BalancedTactic`, `AggressiveTactic`, `CautiousTactic` |
| Observer | `EventPublisher`, `AchievementTracker`, `ExpeditionJournal` |
| Chain of Responsibility | `EvasionHandler`, `ArmorHandler`, `BarrierHandler` |

## Функциональность

- Четыре локации, включая проклятый особняк.
- Случайные усиления врагов.
- Сохранение и загрузка героев в JSON через кэширующий Proxy.
- Выбор тактики боя.
- Достижения и журнал экспедиций.
- Цепочка уклонения, брони и барьера применяется к входящему урону обеих сторон.
