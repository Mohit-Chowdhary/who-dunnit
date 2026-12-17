"""Every timer, limit and chance in the game.

Never type these numbers into other files. Times are in seconds and sizes in bytes.
The rules behind them are in docs/01-game-design.md, docs/02-task-packs.md,
docs/04-game-state.md, docs/06-security-hosting.md and docs/09-pm-messages.md.
"""

from dataclasses import dataclass, field

KB = 1024
MB = 1024 * KB


@dataclass(frozen=True)
class Range:
    low: int
    high: int

    def contains(self, value: int) -> bool:
        return self.low <= value <= self.high


@dataclass(frozen=True)
class DefaultTimers:
    """How long each phase lasts unless the host changes it."""

    briefing: int = 20  # The host can't change this one
    round_1: int = 240
    standup_1: int = 90
    round_2: int = 240
    standup_2: int = 150
    round_3: int = 240
    final_standup: int = 90  # Also used for an early final vote
    repair: int = 180


@dataclass(frozen=True)
class TimerRanges:
    """What the host may choose.

    UNDECIDED: these are temporary. The user will choose them after playtesting.
    See the open questions in state.md.
    """

    round: Range = Range(120, 600)
    standup: Range = Range(30, 300)
    repair: Range = Range(60, 300)


@dataclass(frozen=True)
class RoomRules:
    min_players: int = 4
    max_players: int = 6
    code_length: int = 6
    code_alphabet: str = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # No I, L, O, 0 or 1
    lobby_expires_after: int = 600
    empty_lobby_deleted_after: int = 60
    results_deleted_after: int = 600
    abandoned_match_deleted_after: int = 120
    match_overrun_limit: int = 900


@dataclass(frozen=True)
class MatchRules:
    reconnect_time: int = 120
    too_few_players: int = 2  # The imposter wins with this many active players or fewer
    early_vote_players: int = 3  # With this many left early on, vote straight away
    tests_per_task: int = 10
    visible_tests: int = 2
    system_orders: int = 20
    orders_to_win: int = 16
    orders_per_twist: Range = Range(3, 4)
    halfway: float = 0.5  # imwong unlocks, and the secret edit closes
    order_candidates: int = 1500  # Random orders made, to pick the system orders from
    scoring_time: int = 30  # Then anything unfinished counts as failed
    system_tests_time: int = 60  # The same, for the whole of the system tests
    closer_deadline: float = 0.75  # How much time is left when the PM moves the deadline
    secret_edit_max_length: int = 80
    imwong_correct_chance: float = 0.15


@dataclass(frozen=True)
class PmChances:
    """How often optional PM messages appear."""

    results_comment: float = 0.5
    repair_line: float = 1 / 3
    coding_callout: float = 1 / 3
    missing_interns: float = 0.1
    bad_results_below: float = 0.5  # Share of tests that correct code could pass by now


@dataclass(frozen=True)
class WebLimits:
    join_cooldown: int = 2
    wrong_codes_per_minute: int = 10
    active_rooms_per_ip: int = 10
    total_rooms: int = 50
    run_tests_cooldown: int = 3
    nickname_length: int = 12
    code_size: int = 10 * KB
    code_history: int = 256 * KB  # The code, plus everything typed and deleted on the way
    websocket_message_size: int = 32 * KB
    websocket_ping_every: int = 30
    websocket_outbox: int = 100  # Unsent messages before a slow connection is dropped
    old_tab_grace: float = 0.5  # For a replaced tab's last edits to arrive
    tick_every: float = 0.1  # How often matches check their timers and results
    tidy_every: float = 1  # How often to look for rooms to delete


@dataclass(frozen=True)
class SandboxLimits:
    """Limits for each run of player code. The sandbox module sends these with every job."""

    time: int = 3
    memory: int = 128 * MB
    cpus: float = 0.5
    processes: int = 16  # With 64, a fork bomb gets too slow for Docker to kill
    printed_output: int = 10 * KB
    startup_time: int = 10  # For the container to start, before the code's own time begins
    answer_within: int = 20  # Longest the game waits for one run, including its queue
    requests_at_once: int = 32


@dataclass(frozen=True)
class Config:
    timers: DefaultTimers = field(default_factory=DefaultTimers)
    timer_ranges: TimerRanges = field(default_factory=TimerRanges)
    rooms: RoomRules = field(default_factory=RoomRules)
    match: MatchRules = field(default_factory=MatchRules)
    pm: PmChances = field(default_factory=PmChances)
    web: WebLimits = field(default_factory=WebLimits)
    sandbox: SandboxLimits = field(default_factory=SandboxLimits)
