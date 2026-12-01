"""Double elimination tournament strategy with winners and losers brackets."""

import math

from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import ValidationError
from app.domain.strategies.bracket_strategy import (
    BracketStrategy,
    advance_round_one_byes,
    build_knockout_round_one,
)


class DoubleEliminationStrategy(BracketStrategy):
    """Generates double-elimination brackets with winners, losers, and grand final rounds."""

    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        if len(teams) < 2:
            raise ValidationError("double elimination needs at least 2 teams")

        team_ids = [t.id for t in teams]
        if len(team_ids) != len(set(team_ids)):
            raise ValidationError("duplicate teams found in tournament")

        total_teams = len(teams)
        bracket_size = 1 << (total_teams - 1).bit_length()
        wb_rounds = int(math.log2(bracket_size))

        rounds: list[RoundEntity] = []
        matches_in_round = bracket_size // 2

        for r_idx in range(wb_rounds):
            name = (
                "Winners Bracket Final"
                if r_idx == wb_rounds - 1
                else f"Winners Bracket - Round {r_idx + 1}"
            )
            has_next_wb = r_idx < wb_rounds - 1

            if r_idx == 0:
                wb_matches = build_knockout_round_one(
                    teams=teams,
                    bracket_size=bracket_size,
                    has_next_round=has_next_wb,
                )
            else:
                wb_matches = [
                    MatchEntity(
                        id=None,
                        round_number=r_idx + 1,
                        home_team_id=None,
                        away_team_id=None,
                        status=MatchStatus.SCHEDULED,
                        winner_id=None,
                        next_match_index=(m_idx // 2) if has_next_wb else None,
                        is_bye=False,
                    )
                    for m_idx in range(matches_in_round)
                ]

            rounds.append(
                RoundEntity(
                    round_number=r_idx + 1,
                    name=name,
                    matches=wb_matches,
                    bracket_side="winners",
                )
            )
            matches_in_round //= 2

        if wb_rounds > 1:
            advance_round_one_byes(rounds[:wb_rounds])

        if wb_rounds == 1:
            gf_round_idx = 1
            rounds[0].matches[0].next_winner_round_idx = gf_round_idx
            rounds[0].matches[0].next_match_index = 0
            rounds[0].matches[0].next_winner_slot = "home"
            rounds[0].matches[0].next_loser_round_idx = gf_round_idx
            rounds[0].matches[0].next_loser_match_idx = 0
            rounds[0].matches[0].next_loser_slot = "away"

            rounds.append(
                RoundEntity(
                    round_number=2,
                    name="Grand Final",
                    bracket_side="grand_final",
                    matches=[
                        MatchEntity(
                            id=None,
                            round_number=2,
                            home_team_id=None,
                            away_team_id=None,
                            status=MatchStatus.SCHEDULED,
                            bracket_side="grand_final",
                        )
                    ],
                )
            )
            return rounds

        lb_round_count = 2 * (wb_rounds - 1)
        gf_round_idx = wb_rounds + lb_round_count

        # Wire WB winner progression
        for r_idx in range(wb_rounds):
            for m_idx, match in enumerate(rounds[r_idx].matches):
                match.bracket_side = "winners"
                if r_idx < wb_rounds - 1:
                    match.next_winner_round_idx = r_idx + 1
                    match.next_match_index = m_idx // 2
                    match.next_winner_slot = "home" if m_idx % 2 == 0 else "away"
                else:
                    match.next_winner_round_idx = gf_round_idx
                    match.next_match_index = 0
                    match.next_winner_slot = "home"

        # Build Losers Bracket rounds
        lb_match_count = bracket_size // 4
        for lb_idx in range(lb_round_count):
            round_number = wb_rounds + lb_idx + 1
            is_lb_final = lb_idx == lb_round_count - 1
            name = (
                "Losers Bracket Final"
                if is_lb_final
                else f"Losers Bracket - Round {lb_idx + 1}"
            )
            is_drop_in = lb_idx % 2 == 1
            next_lb_round_idx = gf_round_idx if is_lb_final else (wb_rounds + lb_idx + 1)

            lb_matches: list[MatchEntity] = []
            for m_idx in range(lb_match_count):
                if is_lb_final:
                    next_m_idx = 0
                    next_slot: str = "away"
                elif not is_drop_in:
                    # Consolidation / R1 -> next drop-in round (same match index, home slot)
                    next_m_idx = m_idx
                    next_slot = "home"
                else:
                    # Drop-in -> next consolidation round (halving)
                    next_m_idx = m_idx // 2
                    next_slot = "home" if m_idx % 2 == 0 else "away"

                lb_matches.append(
                    MatchEntity(
                        id=None,
                        round_number=round_number,
                        home_team_id=None,
                        away_team_id=None,
                        status=MatchStatus.SCHEDULED,
                        bracket_side="losers",
                        next_winner_round_idx=next_lb_round_idx,
                        next_match_index=next_m_idx,
                        next_winner_slot=next_slot,  # type: ignore[arg-type]
                    )
                )

            rounds.append(
                RoundEntity(
                    round_number=round_number,
                    name=name,
                    matches=lb_matches,
                    bracket_side="losers",
                )
            )

            if is_drop_in:
                lb_match_count = max(1, lb_match_count // 2)

        # Wire WB loser drop-downs into LB
        for m_idx, match in enumerate(rounds[0].matches):
            match.next_loser_round_idx = wb_rounds
            match.next_loser_match_idx = m_idx // 2
            match.next_loser_slot = "home" if m_idx % 2 == 0 else "away"

        # Mark LB Round 1 matches whose two WB Round 1 feeders are both byes as completed byes
        for lb_m_idx, lb_match in enumerate(rounds[wb_rounds].matches):
            feeder_a = rounds[0].matches[2 * lb_m_idx]
            feeder_b = rounds[0].matches[2 * lb_m_idx + 1]
            if feeder_a.is_bye and feeder_b.is_bye:
                lb_match.is_bye = True
                lb_match.status = MatchStatus.COMPLETED

        for k in range(1, wb_rounds):
            lb_drop_round_idx = wb_rounds + (2 * k - 1)
            for m_idx, match in enumerate(rounds[k].matches):
                match.next_loser_round_idx = lb_drop_round_idx
                match.next_loser_match_idx = m_idx
                match.next_loser_slot = "away"

        # Grand Final
        rounds.append(
            RoundEntity(
                round_number=gf_round_idx + 1,
                name="Grand Final",
                bracket_side="grand_final",
                matches=[
                    MatchEntity(
                        id=None,
                        round_number=gf_round_idx + 1,
                        home_team_id=None,
                        away_team_id=None,
                        status=MatchStatus.SCHEDULED,
                        bracket_side="grand_final",
                    )
                ],
            )
        )

        return rounds
