from app.config import Config


def test_default_timers_are_within_the_ranges_hosts_can_choose() -> None:
    config = Config()
    timers, ranges = config.timers, config.timer_ranges

    assert all(ranges.round.contains(t) for t in (timers.round_1, timers.round_2, timers.round_3))
    assert all(
        ranges.standup.contains(t)
        for t in (timers.standup_1, timers.standup_2, timers.final_standup)
    )
    assert ranges.repair.contains(timers.repair)


def test_winning_needs_80_percent_of_orders() -> None:
    rules = Config().match

    assert rules.orders_to_win / rules.system_orders == 0.8


def test_room_codes_avoid_lookalike_characters() -> None:
    assert not set("ILO01") & set(Config().rooms.code_alphabet)
