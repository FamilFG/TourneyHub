"""Idempotent database seed script creating demo users and realistic tournaments."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy.orm import Session

import app.infrastructure.database.models  # noqa: F401
from app.application.use_cases.generate_bracket import GenerateBracketUseCase
from app.application.use_cases.report_match_result import ReportMatchResultUseCase
from app.core.security import hash_password
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.database.session import get_session_factory
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.team_repository import TeamRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.infrastructure.repositories.user_repository import UserRepository
from app.schemas.match import MatchResultCreate

DEMO_PASSWORD = "demo12345"


def _get_or_create_user(
    db: Session,
    email: str,
    password: str,
    role: str,
) -> tuple[UserModel, bool]:
    repo = UserRepository(db)
    existing = repo.get_by_email(email)
    if existing is not None:
        if existing.role != role:
            existing.role = role
            db.commit()
            db.refresh(existing)
        return existing, False
    created = repo.create(
        email=email,
        password_hash=hash_password(password),
        role=role,
    )
    return created, True


def _create_open_tournament_with_teams(
    db: Session,
    *,
    name: str,
    description: str,
    tournament_format: str,
    organizer: UserModel,
    captains: list[UserModel],
    team_names: list[str],
) -> TournamentModel:
    t_repo = TournamentRepository(db)
    team_repo = TeamRepository(db)

    tournament = t_repo.create(
        name=name,
        description=description,
        tournament_format=tournament_format,
        organizer_id=organizer.id,
    )
    t_repo.update(tournament, {"status": "registration"})

    for idx, team_name in enumerate(team_names):
        captain = captains[idx % len(captains)]
        team = team_repo.create(name=team_name, captain_id=captain.id, commit=False)
        t_repo.add_team(tournament, team)

    return tournament


def seed_demo_data() -> None:
    """Populate demo accounts and sample tournaments idempotently."""
    session_local = get_session_factory()
    db = session_local()
    try:
        demo_users = [
            ("admin@tourneyhub.dev", "admin"),
            ("organizer@tourneyhub.dev", "organizer"),
            ("captain1@tourneyhub.dev", "captain"),
            ("captain2@tourneyhub.dev", "captain"),
        ]
        user_by_email: dict[str, UserModel] = {}
        created_users = 0
        for email, role in demo_users:
            user, created = _get_or_create_user(db, email, DEMO_PASSWORD, role)
            user_by_email[email] = user
            if created:
                created_users += 1

        organizer = user_by_email["organizer@tourneyhub.dev"]
        captains = [
            user_by_email["captain1@tourneyhub.dev"],
            user_by_email["captain2@tourneyhub.dev"],
        ]

        existing_names = {
            row[0] for row in db.query(TournamentModel.name).all()
        }
        created_tournaments: list[str] = []

        # 1. Champions Spring League (Round Robin, in_progress with partial results)
        name_1 = "Champions Spring League"
        if name_1 not in existing_names:
            t1 = _create_open_tournament_with_teams(
                db,
                name=name_1,
                description="4-team Round Robin showcase with standings, audit trail, and live Monte Carlo forecasts.",
                tournament_format="round_robin",
                organizer=organizer,
                captains=captains,
                team_names=["Nova Falcons", "Apex Wolves", "Iron Titans", "Pulse United"],
            )
            bracket1 = GenerateBracketUseCase(db).execute(t1.id, organizer)
            matches1 = [m for r in bracket1.rounds for m in r.matches]
            sample_scores_1 = [(3, 1), (2, 2), (1, 0)]
            for match, (hs, aws) in zip(matches1[:3], sample_scores_1, strict=True):
                ReportMatchResultUseCase(db).execute(
                    match.id,
                    MatchResultCreate(home_score=hs, away_score=aws, version=match.version),
                    organizer,
                )
            created_tournaments.append(name_1)

        # 2. Baku Esports Cup 2026 (8-team Single Elimination, in_progress after 3 quarterfinals)
        name_2 = "Baku Esports Cup 2026"
        if name_2 not in existing_names:
            t2 = _create_open_tournament_with_teams(
                db,
                name=name_2,
                description="8-team knockout bracket with 3 completed quarterfinals and open semifinal slots.",
                tournament_format="single_elimination",
                organizer=organizer,
                captains=captains,
                team_names=[
                    "Stormbreakers",
                    "Shadow Five",
                    "Cyber Lions",
                    "Vortex Crew",
                    "Crimson Hawks",
                    "Neon Knights",
                    "Solar Drift",
                    "FrostByte",
                ],
            )
            bracket2 = GenerateBracketUseCase(db).execute(t2.id, organizer)
            qf_matches = bracket2.rounds[0].matches
            qf_scores = [(2, 0), (1, 3), (4, 1)]
            for match, (hs, aws) in zip(qf_matches[:3], qf_scores, strict=True):
                ReportMatchResultUseCase(db).execute(
                    match.id,
                    MatchResultCreate(home_score=hs, away_score=aws, version=match.version),
                    organizer,
                )
            created_tournaments.append(name_2)

        # 3. Autumn Open Qualifiers (Round Robin still open in registration)
        name_3 = "Autumn Open Qualifiers"
        if name_3 not in existing_names:
            _create_open_tournament_with_teams(
                db,
                name=name_3,
                description="Open registration event — log in as a Captain to add a 4th team, or as Organizer to generate the bracket.",
                tournament_format="round_robin",
                organizer=organizer,
                captains=captains,
                team_names=["Aurora FC", "Caspian Stars", "Summit Squad"],
            )
            created_tournaments.append(name_3)

        # 4. Winter Invitational 2025 (4-team Single Elimination, finished champion)
        name_4 = "Winter Invitational 2025"
        if name_4 not in existing_names:
            t4 = _create_open_tournament_with_teams(
                db,
                name=name_4,
                description="Completed championship showcase demonstrating crowned winner, final standings, and 100% post-finish odds.",
                tournament_format="single_elimination",
                organizer=organizer,
                captains=captains,
                team_names=[
                    "Phoenix Guild",
                    "Obsidian Core",
                    "Glacier Five",
                    "Valkyrie Squad",
                ],
            )
            bracket4 = GenerateBracketUseCase(db).execute(t4.id, organizer)
            sf1, sf2 = bracket4.rounds[0].matches
            ReportMatchResultUseCase(db).execute(
                sf1.id,
                MatchResultCreate(home_score=3, away_score=1, version=sf1.version),
                organizer,
            )
            ReportMatchResultUseCase(db).execute(
                sf2.id,
                MatchResultCreate(home_score=0, away_score=2, version=sf2.version),
                organizer,
            )
            rounds4 = MatchRepository(db).list_rounds_with_matches(t4.id)
            final_match = rounds4[1].matches[0]
            ReportMatchResultUseCase(db).execute(
                final_match.id,
                MatchResultCreate(
                    home_score=2,
                    away_score=1,
                    version=final_match.version,
                ),
                organizer,
            )
            created_tournaments.append(name_4)

        print(
            f"Demo seed complete: {created_users} new user(s) created "
            f"(password: {DEMO_PASSWORD}); "
            f"{len(created_tournaments)} new tournament(s) seeded."
        )
        if created_tournaments:
            print("Seeded tournaments:", ", ".join(created_tournaments))
        else:
            print("All demo tournaments already exist (skipped idempotently).")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
