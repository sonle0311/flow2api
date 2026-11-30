"""Accounts switched off by repeated errors rest and come back; Flow or network trouble does not count against them."""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from types import SimpleNamespace

from src.core.database import Database
from src.core.models import Token
from src.services.generation_handler import GenerationHandler
from src.services.token_manager import ERROR_BAN_REASON, TokenManager


class CountingRuleTests(unittest.TestCase):
    def count(self, message):
        return GenerationHandler.__new__(GenerationHandler)._should_count_token_error(message)

    def test_connection_resets_and_timeouts_towards_flow_do_not_count(self):
        for message in (
            "生成失败: Failed to perform, curl: (35) Recv failure: Connection reset by peer. See https://curl.se/libcurl/c/libcurl-errors.html",
            "生成失败: Flow API text request failed: Failed to perform, curl: (28) Operation timed out after 90001 milliseconds with 0 bytes received.",
            "Failed to perform, curl: (6) Could not resolve host: aisandbox-pa.googleapis.com",
        ):
            self.assertFalse(self.count(message), message)

    def test_risk_control_still_does_not_count_and_a_real_account_fault_still_does(self):
        self.assertFalse(self.count("Flow frontend RPC rejected: rpc=ogiZ0b, error=PUBLIC_ERROR_UNUSUAL_ACTIVITY_TOO_MUCH_TRAFFIC"))
        self.assertTrue(self.count("Flow frontend RPC rejected: rpc=ogiZ0b, error=PUBLIC_ERROR_SOMETHING_NEW"))
        self.assertTrue(self.count("401 Unauthorized: the session is no longer valid"))


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Database(str(Path(self.temp.name) / "flow.db"))
        await self.db.init_db()
        self.manager = TokenManager(self.db, MagicMock())
        # The error threshold lives in admin_config, which a fresh database does not have yet.
        self.db.get_admin_config = AsyncMock(return_value=SimpleNamespace(error_ban_threshold=3))
        # Revalidating a session needs Flow; these accounts use the legacy path that checks the expiry only.
        self.token_id = await self.db.add_token(Token(
            st="synthetic-session", email="a@example.test", at="at", at_expires=datetime.now(timezone.utc) + timedelta(days=1),
        ))

    async def fail_until_switched_off(self):
        for _ in range(5):
            await self.manager.record_error(self.token_id)
            if not (await self.db.get_token(self.token_id)).is_active:
                break

    async def age_the_ban(self, minutes):
        old = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        await self.db.update_token(self.token_id, banned_at=old)

    async def test_repeated_errors_switch_the_account_off_with_a_reason(self):
        await self.fail_until_switched_off()
        token = await self.db.get_token(self.token_id)
        self.assertEqual((False, ERROR_BAN_REASON), (token.is_active, token.ban_reason))
        self.assertIsNotNone(token.banned_at)

    async def test_it_comes_back_after_the_rest_with_its_error_count_cleared(self):
        await self.fail_until_switched_off()
        await self.manager.auto_recover_error_bans()
        self.assertFalse((await self.db.get_token(self.token_id)).is_active)  # still resting
        await self.age_the_ban(31)
        await self.manager.auto_recover_error_bans()
        token = await self.db.get_token(self.token_id)
        self.assertEqual((True, None, None), (token.is_active, token.ban_reason, token.banned_at))
        self.assertEqual(0, (await self.db.get_token_stats(self.token_id)).consecutive_error_count)

    async def test_an_account_that_fails_again_is_switched_off_again(self):
        await self.fail_until_switched_off()
        await self.age_the_ban(31)
        await self.manager.auto_recover_error_bans()
        await self.fail_until_switched_off()
        self.assertFalse((await self.db.get_token(self.token_id)).is_active)

    async def test_an_account_switched_off_by_hand_stays_off(self):
        await self.manager.disable_token(self.token_id)
        await self.age_the_ban(24 * 60)
        await self.manager.auto_recover_error_bans()
        self.assertFalse((await self.db.get_token(self.token_id)).is_active)

    async def test_the_rest_can_be_changed_or_turned_off(self):
        await self.fail_until_switched_off()
        await self.age_the_ban(45)
        with patch.dict("os.environ", {"FLOW2API_ERROR_BAN_REST_MINUTES": "60"}):
            await self.manager.auto_recover_error_bans()
        self.assertFalse((await self.db.get_token(self.token_id)).is_active)
        with patch.dict("os.environ", {"FLOW2API_ERROR_BAN_REST_MINUTES": "0"}):
            await self.manager.auto_recover_error_bans()
        self.assertFalse((await self.db.get_token(self.token_id)).is_active)
        with patch.dict("os.environ", {"FLOW2API_ERROR_BAN_REST_MINUTES": "30"}):
            await self.manager.auto_recover_error_bans()
        self.assertTrue((await self.db.get_token(self.token_id)).is_active)

    async def test_an_account_whose_session_is_gone_stays_off(self):
        await self.fail_until_switched_off()
        await self.db.update_token(self.token_id, at_expires=datetime.now(timezone.utc) - timedelta(hours=1))
        await self.age_the_ban(31)
        await self.manager.auto_recover_error_bans()
        self.assertFalse((await self.db.get_token(self.token_id)).is_active)

    async def test_a_429_ban_keeps_its_own_longer_rest(self):
        await self.db.update_token(self.token_id, is_active=False, ban_reason="429_rate_limit", banned_at=datetime.now(timezone.utc) - timedelta(hours=2))
        await self.manager.auto_recover_error_bans()
        await self.manager.auto_unban_429_tokens()
        self.assertFalse((await self.db.get_token(self.token_id)).is_active)
        await self.db.update_token(self.token_id, banned_at=datetime.now(timezone.utc) - timedelta(hours=13))
        await self.manager.auto_unban_429_tokens()
        self.assertTrue((await self.db.get_token(self.token_id)).is_active)


if __name__ == "__main__":
    unittest.main()
