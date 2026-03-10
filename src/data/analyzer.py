"""
Analyze STS run data to extract winning patterns.

Computes:
- Card pick rates (picked when offered) and win rate deltas
- Deck size distributions for winning vs losing runs
- Relic correlations with wins
- Path analysis (elite frequency, rest decisions)
- Damage per enemy type
- Card removal impact
"""

import json
import os
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Optional

from .run_parser import RunData, load_runs


@dataclass
class CardStats:
    """Statistics for a single card."""
    name: str
    times_offered: int = 0
    times_picked: int = 0
    times_in_winning_deck: int = 0
    times_in_losing_deck: int = 0
    pick_rate: float = 0.0
    win_rate_with: float = 0.0
    win_rate_without: float = 0.0
    win_delta: float = 0.0  # win_rate_with - overall_win_rate


@dataclass
class EnemyStats:
    """Statistics for enemy fights."""
    name: str
    times_fought: int = 0
    total_damage_taken: int = 0
    total_turns: int = 0
    avg_damage: float = 0.0
    avg_turns: float = 0.0


@dataclass
class AnalysisResult:
    """Complete analysis of run data."""
    # Meta
    total_runs: int = 0
    wins: int = 0
    losses: int = 0
    win_rate: float = 0.0
    character: str = ""
    min_ascension: int = 0

    # Card analysis
    card_stats: dict[str, CardStats] = field(default_factory=dict)

    # Deck analysis
    avg_deck_size_win: float = 0.0
    avg_deck_size_loss: float = 0.0
    median_deck_size_win: float = 0.0

    # Relic analysis
    relic_win_rates: dict[str, tuple[float, int]] = field(default_factory=dict)

    # Path analysis
    avg_elites_win: float = 0.0
    avg_elites_loss: float = 0.0
    rest_vs_upgrade_win: dict[str, float] = field(default_factory=dict)

    # Enemy analysis
    enemy_stats: dict[str, EnemyStats] = field(default_factory=dict)

    # Card removal
    avg_removals_win: float = 0.0
    avg_removals_loss: float = 0.0

    def summary(self) -> str:
        """Generate human-readable summary."""
        lines = [
            f"=== Run Analysis: {self.character or 'ALL'} (A{self.min_ascension}+) ===",
            f"Runs: {self.total_runs} ({self.wins}W/{self.losses}L, {self.win_rate:.1%})",
            "",
        ]

        # Deck size
        lines.append(f"Deck Size — Win avg: {self.avg_deck_size_win:.1f}, "
                      f"Loss avg: {self.avg_deck_size_loss:.1f}")

        # Elites
        lines.append(f"Elites — Win avg: {self.avg_elites_win:.1f}, "
                      f"Loss avg: {self.avg_elites_loss:.1f}")

        # Removals
        lines.append(f"Card Removals — Win avg: {self.avg_removals_win:.1f}, "
                      f"Loss avg: {self.avg_removals_loss:.1f}")
        lines.append("")

        # Top cards by win delta
        sorted_cards = sorted(
            self.card_stats.values(),
            key=lambda c: c.win_delta,
            reverse=True,
        )

        lines.append("Top 15 Cards (by win rate delta):")
        for cs in sorted_cards[:15]:
            if cs.times_offered < 5:
                continue
            lines.append(
                f"  {cs.name}: pick={cs.pick_rate:.0%} "
                f"win_delta={cs.win_delta:+.1%} "
                f"(offered {cs.times_offered}x)"
            )

        lines.append("")
        lines.append("Worst 10 Cards (picked but lose more):")
        for cs in reversed(sorted_cards[-10:]):
            if cs.times_offered < 5:
                continue
            lines.append(
                f"  {cs.name}: pick={cs.pick_rate:.0%} "
                f"win_delta={cs.win_delta:+.1%}"
            )

        # Top relics
        if self.relic_win_rates:
            lines.append("")
            lines.append("Top 10 Relics (by win rate):")
            sorted_relics = sorted(
                self.relic_win_rates.items(),
                key=lambda r: r[1][0],
                reverse=True,
            )
            for name, (wr, count) in sorted_relics[:10]:
                if count < 3:
                    continue
                lines.append(f"  {name}: {wr:.0%} win rate ({count} runs)")

        # Hardest enemies
        if self.enemy_stats:
            lines.append("")
            lines.append("Hardest Enemies (by avg damage taken):")
            sorted_enemies = sorted(
                self.enemy_stats.values(),
                key=lambda e: e.avg_damage,
                reverse=True,
            )
            for es in sorted_enemies[:10]:
                if es.times_fought < 3:
                    continue
                lines.append(
                    f"  {es.name}: avg {es.avg_damage:.0f} dmg "
                    f"in {es.avg_turns:.1f} turns ({es.times_fought} fights)"
                )

        return "\n".join(lines)


def analyze_runs(runs: list[RunData]) -> AnalysisResult:
    """Run complete analysis on a set of parsed runs."""
    result = AnalysisResult()
    result.total_runs = len(runs)
    if not runs:
        return result

    result.character = runs[0].character
    result.min_ascension = min(r.ascension for r in runs)

    wins = [r for r in runs if r.victory]
    losses = [r for r in runs if not r.victory]
    result.wins = len(wins)
    result.losses = len(losses)
    result.win_rate = result.wins / result.total_runs if result.total_runs else 0

    # ── Card Analysis ──
    _analyze_cards(runs, result)

    # ── Deck Size ──
    win_sizes = [len(r.master_deck) for r in wins]
    loss_sizes = [len(r.master_deck) for r in losses]
    result.avg_deck_size_win = sum(win_sizes) / len(win_sizes) if win_sizes else 0
    result.avg_deck_size_loss = sum(loss_sizes) / len(loss_sizes) if loss_sizes else 0
    if win_sizes:
        sorted_ws = sorted(win_sizes)
        result.median_deck_size_win = sorted_ws[len(sorted_ws) // 2]

    # ── Relic Analysis ──
    _analyze_relics(runs, result)

    # ── Path Analysis ──
    _analyze_paths(runs, result)

    # ── Enemy Analysis ──
    _analyze_enemies(runs, result)

    # ── Card Removal ──
    win_removals = [len(r.items_purged) for r in wins]
    loss_removals = [len(r.items_purged) for r in losses]
    result.avg_removals_win = sum(win_removals) / len(win_removals) if win_removals else 0
    result.avg_removals_loss = sum(loss_removals) / len(loss_removals) if loss_removals else 0

    return result


def _analyze_cards(runs: list[RunData], result: AnalysisResult):
    """Compute card pick rates and win rate deltas."""
    overall_win_rate = result.win_rate
    card_data: dict[str, dict] = defaultdict(lambda: {
        "offered": 0, "picked": 0, "in_win": 0, "in_loss": 0,
    })

    # Track card choices (offered & picked)
    for run in runs:
        for cc in run.card_choices:
            # All offered cards
            all_offered = [cc.picked] + cc.not_picked if cc.picked != "SKIP" else cc.not_picked
            for card in all_offered:
                card_data[card]["offered"] += 1
            if cc.picked != "SKIP":
                card_data[cc.picked]["picked"] += 1

        # Track cards in winning/losing decks
        for card in set(run.master_deck):  # Use set to count once per run
            if run.victory:
                card_data[card]["in_win"] += 1
            else:
                card_data[card]["in_loss"] += 1

    # Compute stats
    for name, data in card_data.items():
        cs = CardStats(name=name)
        cs.times_offered = data["offered"]
        cs.times_picked = data["picked"]
        cs.times_in_winning_deck = data["in_win"]
        cs.times_in_losing_deck = data["in_loss"]

        cs.pick_rate = cs.times_picked / cs.times_offered if cs.times_offered > 0 else 0

        total_with = cs.times_in_winning_deck + cs.times_in_losing_deck
        cs.win_rate_with = cs.times_in_winning_deck / total_with if total_with > 0 else 0
        cs.win_delta = cs.win_rate_with - overall_win_rate

        result.card_stats[name] = cs


def _analyze_relics(runs: list[RunData], result: AnalysisResult):
    """Compute relic win rates."""
    relic_counts: dict[str, dict] = defaultdict(lambda: {"wins": 0, "total": 0})

    for run in runs:
        for relic in run.relics:
            relic_counts[relic]["total"] += 1
            if run.victory:
                relic_counts[relic]["wins"] += 1

    for name, data in relic_counts.items():
        wr = data["wins"] / data["total"] if data["total"] > 0 else 0
        result.relic_win_rates[name] = (wr, data["total"])


def _analyze_paths(runs: list[RunData], result: AnalysisResult):
    """Analyze pathing choices in winning vs losing runs."""
    wins = [r for r in runs if r.victory]
    losses = [r for r in runs if not r.victory]

    def count_elites(run: RunData) -> int:
        return sum(1 for p in run.path_taken if p == "E")

    win_elites = [count_elites(r) for r in wins]
    loss_elites = [count_elites(r) for r in losses]
    result.avg_elites_win = sum(win_elites) / len(win_elites) if win_elites else 0
    result.avg_elites_loss = sum(loss_elites) / len(loss_elites) if loss_elites else 0

    # Rest vs upgrade analysis
    rest_counts = {"REST_win": 0, "SMITH_win": 0, "REST_loss": 0, "SMITH_loss": 0}
    for run in runs:
        suffix = "win" if run.victory else "loss"
        for cf in run.campfire_choices:
            key = f"{cf.action}_{suffix}"
            if key in rest_counts:
                rest_counts[key] += 1

    result.rest_vs_upgrade_win = {
        "rest_in_wins": rest_counts["REST_win"],
        "smith_in_wins": rest_counts["SMITH_win"],
        "rest_in_losses": rest_counts["REST_loss"],
        "smith_in_losses": rest_counts["SMITH_loss"],
    }


def _analyze_enemies(runs: list[RunData], result: AnalysisResult):
    """Analyze damage taken per enemy type."""
    enemy_data: dict[str, dict] = defaultdict(lambda: {
        "fights": 0, "total_dmg": 0, "total_turns": 0,
    })

    for run in runs:
        for dt in run.damage_taken:
            name = dt.enemies
            enemy_data[name]["fights"] += 1
            enemy_data[name]["total_dmg"] += dt.damage
            enemy_data[name]["total_turns"] += dt.turns

    for name, data in enemy_data.items():
        es = EnemyStats(name=name)
        es.times_fought = data["fights"]
        es.total_damage_taken = data["total_dmg"]
        es.total_turns = data["total_turns"]
        es.avg_damage = data["total_dmg"] / data["fights"] if data["fights"] > 0 else 0
        es.avg_turns = data["total_turns"] / data["fights"] if data["fights"] > 0 else 0
        result.enemy_stats[name] = es


def save_analysis(result: AnalysisResult, output_path: str):
    """Save analysis result to JSON file for knowledge pipeline."""
    data = {
        "meta": {
            "total_runs": result.total_runs,
            "wins": result.wins,
            "losses": result.losses,
            "win_rate": result.win_rate,
            "character": result.character,
            "min_ascension": result.min_ascension,
        },
        "deck_stats": {
            "avg_size_win": result.avg_deck_size_win,
            "avg_size_loss": result.avg_deck_size_loss,
            "median_size_win": result.median_deck_size_win,
        },
        "removal_stats": {
            "avg_removals_win": result.avg_removals_win,
            "avg_removals_loss": result.avg_removals_loss,
        },
        "path_stats": {
            "avg_elites_win": result.avg_elites_win,
            "avg_elites_loss": result.avg_elites_loss,
            "campfire": result.rest_vs_upgrade_win,
        },
        "card_tiers": {
            cs.name: {
                "pick_rate": round(cs.pick_rate, 3),
                "win_delta": round(cs.win_delta, 3),
                "offered": cs.times_offered,
                "picked": cs.times_picked,
            }
            for cs in sorted(
                result.card_stats.values(),
                key=lambda c: c.win_delta,
                reverse=True,
            )
            if cs.times_offered >= 3
        },
        "relic_win_rates": {
            name: {"win_rate": round(wr, 3), "count": count}
            for name, (wr, count) in sorted(
                result.relic_win_rates.items(),
                key=lambda r: r[1][0],
                reverse=True,
            )
            if count >= 3
        },
        "enemy_damage": {
            es.name: {
                "avg_damage": round(es.avg_damage, 1),
                "avg_turns": round(es.avg_turns, 1),
                "fights": es.times_fought,
            }
            for es in sorted(
                result.enemy_stats.values(),
                key=lambda e: e.avg_damage,
                reverse=True,
            )
            if es.times_fought >= 2
        },
    }

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
