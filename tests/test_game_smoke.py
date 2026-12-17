"""Smoke- и сквозной сценарий через фасад: игра в целом работает. Observer проверяется на моках."""
from unittest.mock import Mock

import pytest

from rpg.lab4 import EventPublisher, GameEvent, GameFacade, AchievementTracker


def test_smoke_create_hero_and_explore(tmp_path):
    game = GameFacade(save_path=tmp_path / "heroes.json")
    game.create_hero("Артур", "warrior")

    report = game.explore("Артур", "forest", seed=123)

    assert report.location_code == "forest"
    assert report.battle.events  # бой состоялся
    assert game.get_hero("Артур").name == "Артур"


def test_create_hero_with_duplicate_name_is_rejected(tmp_path):
    game = GameFacade(save_path=tmp_path / "heroes.json")
    game.create_hero("Артур", "warrior")

    with pytest.raises(ValueError):
        game.create_hero("Артур", "mage")


def test_get_unknown_hero_raises(tmp_path):
    game = GameFacade(save_path=tmp_path / "heroes.json")

    with pytest.raises(ValueError):
        game.get_hero("Никто")


def test_publisher_notifies_every_subscriber_once():
    publisher = EventPublisher()
    a, b = Mock(), Mock()
    publisher.subscribe(a)
    publisher.subscribe(b)
    publisher.subscribe(a)  # дубликат игнорируется
    event = GameEvent("victory", "Артур", {})

    publisher.publish(event)

    a.on_event.assert_called_once_with(event)
    b.on_event.assert_called_once_with(event)


def test_achievement_tracker_awards_dragon_slayer():
    tracker = AchievementTracker()

    tracker.on_event(GameEvent("victory", "Артур", {"enemy_code": "dragon"}))

    assert tracker.achievements["Артур"] == {"أول انتصار", "قاتل التنين"}
