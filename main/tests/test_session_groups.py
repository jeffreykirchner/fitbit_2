from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from main.models import (
    InstructionSet, ParameterSet, ParameterSetPlayer, Session,
    SessionPeriod, SessionPlayer, SessionPlayerPeriod,
)


class TestStudyAverageGroups(TestCase):
    def test_disabled_player_sorts_as_zero_but_keeps_study_average(self):
        today = date(2026, 3, 20)
        params = ParameterSet.objects.create(
            instruction_set=InstructionSet.objects.create(), group_size=2,
        )
        session = Session.objects.create(
            parameter_set=params, started=True,
            creator=get_user_model().objects.create(username="staff"),
        )
        yesterday = SessionPeriod.objects.create(
            session=session, period_number=1, period_date=today - timedelta(days=1),
        )
        SessionPeriod.objects.create(session=session, period_number=2, period_date=today)

        for number, minutes in enumerate([90, 40, 0, 20, 0], start=1):
            player = SessionPlayer.objects.create(
                session=session, player_number=number, disabled=(number == 1),
                parameter_set_player=ParameterSetPlayer.objects.create(parameter_set=params),
            )
            SessionPlayerPeriod.objects.create(
                session_player=player, session_period=yesterday,
                zone_minutes=minutes, check_in=True,
            )

        with patch("main.models.session.todays_date", return_value=today):
            session.average_azm_assign_groups(False, None)

            # Players 2 and 4 rank first. Player 1 ties with the other zeros in player order.
            players = session.session_players.order_by("player_number")
            self.assertEqual([p.group_number for p in players], [2, 1, 2, 1, 3])
            self.assertEqual(players[0].cal_current_study_average_zone_minutes(), 90)
