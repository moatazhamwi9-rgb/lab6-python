"""Цепочка обязанностей (поведенческий паттерн): rpg/lab4.py -> DamageHandler и наследники.

Источник случайности (rng) передаётся в обработчик параметром, поэтому его легко подменить моком.
"""
from unittest.mock import Mock, call

import pytest

from rpg.lab4 import (
    ArmorHandler, BarrierHandler, Damage, DamageHandler, EvasionHandler, default_defense_chain,
)


@pytest.fixture
def rng():
    """Мок генератора: random() по умолчанию возвращает 0.99 (уклонение не срабатывает)."""
    mock = Mock()
    mock.random.return_value = 0.99
    return mock


# ---------- BarrierHandler: классы эквивалентности и границы ----------
@pytest.mark.parametrize(
    "incoming, absorbed, remaining",
    [
        (0, 0, 0),    # нулевой урон
        (10, 10, 0),  # урон меньше прочности
        (29, 29, 0),  # граница снизу
        (30, 30, 0),  # равен прочности
        (31, 30, 1),  # граница сверху
        (40, 30, 10), # урон больше прочности
    ],
)
def test_barrier_damage_boundaries(rng, incoming, absorbed, remaining):
    barrier = BarrierHandler(30)
    damage = Damage(incoming)

    barrier.handle(damage, rng)

    assert damage.absorbed == absorbed
    assert damage.amount == remaining


@pytest.mark.xfail(
    strict=True,
    reason="Известное расхождение: BarrierHandler не уменьшает capacity, барьер не расходуется. "
           "Лечится строкой `self.capacity -= absorbed` в BarrierHandler.apply.",
)
def test_barrier_capacity_is_spent_across_hits(rng):
    barrier = BarrierHandler(30)
    first, second, third = Damage(20), Damage(20), Damage(20)

    for damage in (first, second, third):
        barrier.handle(damage, rng)

    assert (first.absorbed, first.amount) == (20, 0)
    assert (second.absorbed, second.amount) == (10, 10)
    assert (third.absorbed, third.amount) == (0, 20)


# ---------- ArmorHandler ----------
def test_armor_reduces_damage_and_counts_absorbed(rng):
    armor = ArmorHandler(0.2)
    damage = Damage(10)

    armor.handle(damage, rng)

    assert damage.amount == 8
    assert damage.absorbed == 2


# ---------- EvasionHandler (rng — мок) ----------
def test_evasion_success_zeroes_damage_and_stops_chain(rng):
    rng.random.return_value = 0.05  # 0.05 < 0.3 -> уклонился
    handler = EvasionHandler(0.3)
    next_handler = Mock(spec=DamageHandler)
    handler.set_next(next_handler)
    damage = Damage(40)

    handler.handle(damage, rng)

    assert damage.amount == 0
    assert damage.evaded is True
    rng.random.assert_called_once()
    next_handler.handle.assert_not_called()


def test_evasion_failure_forwards_same_damage_to_next(rng):
    rng.random.return_value = 0.9  # 0.9 >= 0.3 -> не уклонился
    handler = EvasionHandler(0.3)
    next_handler = Mock(spec=DamageHandler)
    handler.set_next(next_handler)
    damage = Damage(40)

    handler.handle(damage, rng)

    assert damage.amount == 40
    assert damage.evaded is False
    next_handler.handle.assert_called_once_with(damage, rng)


# ---------- Логика самой цепочки ----------
def test_set_next_returns_next_handler_for_fluent_linking():
    first, second = DamageHandler(), DamageHandler()

    assert first.set_next(second) is second


def test_request_passes_through_every_handler_in_order(rng):
    """Запрос должен пройти через ВСЕХ обработчиков, в порядке звеньев цепочки."""
    calls = Mock()
    evade, armor, barrier = EvasionHandler(0.1), ArmorHandler(0.2), BarrierHandler(5)
    # шпионы: настоящая логика работает (wraps), но вызовы записываются
    evade.apply = calls.evade_apply = Mock(wraps=evade.apply)
    armor.apply = calls.armor_apply = Mock(wraps=armor.apply)
    barrier.apply = calls.barrier_apply = Mock(wraps=barrier.apply)
    evade.set_next(armor).set_next(barrier)
    damage = Damage(20)

    evade.handle(damage, rng)

    evade.apply.assert_called_once_with(damage, rng)
    armor.apply.assert_called_once_with(damage, rng)
    barrier.apply.assert_called_once_with(damage, rng)
    names = [c[0] for c in calls.mock_calls if c[0].endswith("_apply")]
    assert names == ["evade_apply", "armor_apply", "barrier_apply"]


def test_chain_stops_when_damage_becomes_zero(rng):
    armor = ArmorHandler(1.0)  # срезает весь урон
    tail = Mock(spec=DamageHandler)
    armor.set_next(tail)

    armor.handle(Damage(10), rng)

    tail.handle.assert_not_called()


def test_default_chain_combines_all_handlers(rng):
    chain = default_defense_chain()  # уклонение 10% -> броня 20% -> барьер 5
    damage = Damage(20)

    chain.handle(damage, rng)  # rng.random() = 0.99, уклонения нет

    # броня: 20 -> 16 (поглощено 4); барьер: 16 -> 11 (поглощено 5)
    assert damage.amount == 11
    assert damage.absorbed == 9
    assert damage.evaded is False


def test_default_chain_evasion_skips_everything_else(rng):
    rng.random.return_value = 0.01
    chain = default_defense_chain()
    damage = Damage(20)

    chain.handle(damage, rng)

    assert damage.evaded is True
    assert damage.amount == 0
    assert damage.absorbed == 0  # броня и барьер не вызывались
