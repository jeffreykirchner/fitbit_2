"""Daily sync status in the staff subject list."""
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from main.models import SessionPlayer


class SyncStatusTests(SimpleTestCase):
    def test_never_synced(self):
        self.assertFalse(SessionPlayer().fitbit_synced_today())

    @patch("main.models.session_player.datetime")
    def test_today_uses_the_players_local_date(self, clock):
        now = datetime(2026, 1, 2, 2, tzinfo=timezone.utc)
        clock.now.side_effect = now.astimezone
        player = SessionPlayer(
            fitbit_last_synced=datetime(2026, 1, 1, 23, tzinfo=timezone.utc),
            fitbit_time_zone="America/Los_Angeles",
        )
        self.assertTrue(player.fitbit_synced_today())
        player.fitbit_time_zone = "UTC"
        self.assertFalse(player.fitbit_synced_today())

    @patch("main.models.session_player.reverse", return_value="/")
    def test_staff_list_and_row_updates_include_sync_status(self, _reverse):
        player = Mock()
        player.get_todays_session_player_period.return_value = None
        player.get_yesterdays_session_player_period.return_value = None
        player.session.parameter_set.enable_chat = False
        player.session.parameter_set.show_history = False
        player.session.session_players.exclude.return_value.filter.return_value = []
        player.session_player_periods_b.select_related.return_value = []

        for serialize in (SessionPlayer.json_min, SessionPlayer.json_for_staff, SessionPlayer.json):
            for synced in (True, False):
                with self.subTest(serializer=serialize.__name__, synced=synced):
                    player.fitbit_synced_today.return_value = synced
                    self.assertIs(serialize(player)["fitbit_synced_today"], synced)
