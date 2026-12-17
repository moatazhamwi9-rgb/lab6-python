"""Одиночка (порождающий паттерн): rpg/core.py -> Dice. Модульные тесты, зависимостей нет."""
import pytest

from rpg.core import Dice


@pytest.fixture
def dice():
    d = Dice.get_instance()
    d.reseed(2026)  # одинаковое начальное состояние для каждого теста
    return d


def test_repeated_access_returns_same_instance():
    first = Dice.get_instance()
    second = Dice.get_instance()

    assert first is second


def test_constructor_also_returns_same_instance():
    assert Dice() is Dice.get_instance()


def test_rolls_stay_within_bounds(dice):
    low, high = 1, 6

    for _ in range(100):
        result = dice.roll(low, high)

        assert low <= result <= high, f"Бросок {result} вне диапазона [{low}, {high}]"


def test_roll_with_equal_bounds_returns_single_value(dice):
    assert dice.roll(7, 7) == 7


def test_chance_extremes_are_deterministic(dice):
    for _ in range(100):
        assert dice.chance(0.0) is False, "При вероятности 0 ожидается False"
        assert dice.chance(1.0) is True, "При вероятности 1 ожидается True"


def test_pick_single_element_returns_it(dice):
    item = object()

    assert dice.pick([item]) is item


def test_pick_returns_element_of_given_list(dice):
    items = ["меч", "щит", "посох"]

    for _ in range(100):
        assert dice.pick(items) in items


def test_reseed_reproduces_sequence(dice):
    dice.reseed(42)
    first = [dice.roll(1, 100) for _ in range(10)]

    dice.reseed(42)
    repeated = [dice.roll(1, 100) for _ in range(10)]

    assert first == repeated


def test_different_seeds_give_different_sequences(dice):
    dice.reseed(1)
    a = [dice.roll(1, 1000) for _ in range(10)]
    dice.reseed(2)
    b = [dice.roll(1, 1000) for _ in range(10)]

    assert a != b
