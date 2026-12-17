"""Декоратор (структурный паттерн): rpg/lab4.py -> PowerfulEnemy, ArmoredEnemy, DoubleStrikeEnemy.

Оборачиваемый враг — мок, чтобы не зависеть от Dice и реальных врагов.
"""
from unittest.mock import Mock

import pytest

from rpg.combat import Hit
from rpg.enemies import Enemy
from rpg.lab4 import ArmoredEnemy, DoubleStrikeEnemy, PowerfulEnemy


@pytest.fixture
def base():
    enemy = Mock(spec=Enemy)
    enemy.name = "Гоблин"
    enemy.code = "goblin"
    enemy.health = 50
    enemy.max_health = 50
    enemy.experience_reward = 40
    enemy.roll_damage.return_value = Hit(10, False)
    enemy.receive_hit.return_value = 7
    enemy.roll_gold_reward.return_value = 25
    enemy.is_alive.return_value = True
    return enemy


def test_powerful_multiplies_damage_by_1_5(base):
    assert PowerfulEnemy(base).roll_damage() == Hit(15, False)
    base.roll_damage.assert_called_once()


def test_powerful_keeps_critical_flag(base):
    base.roll_damage.return_value = Hit(10, True)

    assert PowerfulEnemy(base).roll_damage().critical is True


def test_armored_reduces_incoming_damage_before_delegating(base):
    enemy = ArmoredEnemy(base)

    dealt = enemy.receive_hit(10)  # 10 * 0.7 = 7

    base.receive_hit.assert_called_once_with(7)
    assert dealt == 7


def test_armored_lets_at_least_one_damage_through(base):
    ArmoredEnemy(base).receive_hit(1)

    base.receive_hit.assert_called_once_with(1)


def test_double_strike_has_two_attacks_per_turn(base):
    assert DoubleStrikeEnemy(base).attacks_per_turn == 2


@pytest.mark.parametrize("cls, prefix", [
    (PowerfulEnemy, "قوي "), (ArmoredEnemy, "مدرع "), (DoubleStrikeEnemy, "مزدوج الهجوم "),
])
def test_decorators_prefix_the_name(base, cls, prefix):
    assert cls(base).name == prefix + "Гоблин"


def test_plain_properties_are_delegated(base):
    enemy = PowerfulEnemy(base)

    assert enemy.code == "goblin"
    assert enemy.health == 50
    assert enemy.max_health == 50
    assert enemy.experience_reward == 40
    assert enemy.roll_gold_reward() == 25
    assert enemy.is_alive() is True


def test_stacked_decorators_all_apply_behavior(base):
    """Поведение вызывается у ВСЕХ декораторов, обёрнутых над объектом."""
    enemy = PowerfulEnemy(ArmoredEnemy(DoubleStrikeEnemy(base)))

    hit = enemy.roll_damage()      # Powerful x1.5 -> Armored/Double пропускают вниз
    enemy.receive_hit(10)          # Powerful пропускает -> Armored 10 -> 7 -> Double -> base

    assert hit == Hit(15, False)
    base.receive_hit.assert_called_once_with(7)
    assert enemy.name == "قوي مدرع مزدوج الهجوم Гоблин"
