from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4
import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.providers.mock_provider import MockAIProvider
from app.notifications.base import BaseNotificationProvider
from app.notifications.providers.mock import MockNotificationProvider
from app.notifications.providers.telegram import TelegramNotificationProvider
from app.notifications.schemas import NotificationDeliveryResult, NotificationPayload
from app.notifications.service import NotificationService

TEST_USER_ID = UUID("704ff98d-3d04-4a05-9f74-fa9b8a82a214")
TEST_OPPORTUNITY_ID = UUID("816bda60-5616-46e3-966a-88820ea43f09")


# ==========================================
# 1. Unit Tests: Telegram & Mock Providers
# ==========================================

def test_telegram_message_formatting():
    payload = NotificationPayload(
        opportunity_id=uuid4(),
        opportunity_title="Machine Learning Engineer Intern",
        company="Test AI Labs",
        location="Bangalore",
        opportunity_type="internship",
        url="https://example.com/apply/1",
        stage1_score=92.7,
        stage2_score=94,
        recommendation="strong_match",
        urgency="high",
        skills=["Python", "PyTorch", "Docker"],
        why_matched="Strong alignment with your ML engineering target.",
    )
    provider = TelegramNotificationProvider(bot_token="test_token", default_chat_id="12345")
    message = provider.format_message(payload)

    assert "Machine Learning Engineer Intern" in message
    assert "Test AI Labs" in message
    assert "92.7/100" in message
    assert "94/100" in message
    assert "Strong Match" in message
    assert "HIGH" in message
    assert "Python · PyTorch · Docker" in message
    assert "https://example.com/apply/1" in message


@pytest.mark.asyncio
async def test_telegram_provider_mocked_success():
    mock_resp = httpx.Response(
        status_code=200,
        json={"ok": True, "result": {"message_id": 999}},
        request=httpx.Request("POST", "https://api.telegram.org"),
    )
    payload = NotificationPayload(
        opportunity_id=uuid4(),
        opportunity_title="SWE Intern",
        url="https://example.com",
        stage1_score=85.0,
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_resp):
        provider = TelegramNotificationProvider(bot_token="valid_token", default_chat_id="12345")
        res = await provider.send_notification("12345", payload)
        assert res.success is True
        assert res.message_id == "999"
        assert res.channel == "telegram"


@pytest.mark.asyncio
async def test_telegram_provider_missing_token_or_chat():
    payload = NotificationPayload(
        opportunity_id=uuid4(),
        opportunity_title="SWE Intern",
        url="https://example.com",
        stage1_score=85.0,
    )
    # No bot token
    provider_no_token = TelegramNotificationProvider(bot_token=None)
    res = await provider_no_token.send_notification("12345", payload)
    assert res.success is False
    assert "TELEGRAM_BOT_TOKEN is not configured" in res.error

    # No recipient
    provider_no_chat = TelegramNotificationProvider(bot_token="valid_token", default_chat_id=None)
    res = await provider_no_chat.send_notification("", payload)
    assert res.success is False
    assert "chat_id is missing" in res.error


@pytest.mark.asyncio
async def test_mock_provider_offline():
    provider = MockNotificationProvider()
    payload = NotificationPayload(
        opportunity_id=uuid4(),
        opportunity_title="Data Scientist",
        url="https://example.com",
        stage1_score=80.0,
    )
    res = await provider.send_notification("user-1", payload)
    assert res.success is True
    assert len(provider.sent_messages) == 1
    assert provider.sent_messages[0]["title"] == "Data Scientist"


# ==========================================
# 2. Integration Tests: Notification Service & Idempotency
# ==========================================

@pytest.mark.asyncio
async def test_dispatch_user_notifications_success_and_idempotency(db_session: AsyncSession):
    mock_provider = MockNotificationProvider(channel_name="email")

    # 1. First Dispatch -> should send 1 notification for eligible test opportunity
    # Use email channel to avoid collision with live telegram/whatsapp records in test DB
    summary = await NotificationService.dispatch_user_notifications(
        db=db_session,
        user_id=TEST_USER_ID,
        opportunity_id=TEST_OPPORTUNITY_ID,
        include_ai=False,
        channel="email",
        provider_override=mock_provider,
    )

    assert summary.user_id == TEST_USER_ID
    assert summary.qualified_count == 1
    assert summary.sent_count == 1
    assert summary.skipped_duplicate_count == 0
    assert summary.failed_count == 0
    assert len(summary.notifications) == 1
    assert summary.notifications[0].status == "sent"

    # 2. Second Dispatch for SAME opportunity -> should be skipped as duplicate
    summary_second = await NotificationService.dispatch_user_notifications(
        db=db_session,
        user_id=TEST_USER_ID,
        opportunity_id=TEST_OPPORTUNITY_ID,
        include_ai=False,
        channel="email",
        provider_override=mock_provider,
    )

    assert summary_second.sent_count == 0
    assert summary_second.skipped_duplicate_count == 1
    assert summary_second.failed_count == 0


@pytest.mark.asyncio
async def test_dispatch_failed_provider_marks_failed(db_session: AsyncSession):
    failing_provider = MockNotificationProvider(should_fail=True, channel_name="telegram")

    # Use discord channel to avoid collision with telegram unique key in this test session
    summary = await NotificationService.dispatch_user_notifications(
        db=db_session,
        user_id=TEST_USER_ID,
        opportunity_id=TEST_OPPORTUNITY_ID,
        include_ai=False,
        channel="discord",
        provider_override=failing_provider,
    )

    assert summary.sent_count == 0
    assert summary.failed_count == 1
    assert len(summary.notifications) == 1
    assert summary.notifications[0].status == "failed"


@pytest.mark.asyncio
async def test_dispatch_with_ai_enrichment_and_ai_failure_resilience(db_session: AsyncSession):
    mock_provider = MockNotificationProvider(channel_name="email")
    failing_ai = MockAIProvider(should_fail=True)

    with patch("app.ai.service.AIService.get_provider", return_value=failing_ai):
        # Dispatch with AI enabled but AI failing -> Stage-1 notification should still succeed!
        summary = await NotificationService.dispatch_user_notifications(
            db=db_session,
            user_id=TEST_USER_ID,
            opportunity_id=TEST_OPPORTUNITY_ID,
            include_ai=True,
            channel="email",
            provider_override=mock_provider,
        )

        assert summary.qualified_count == 1
        assert summary.sent_count == 1
        assert summary.notifications[0].status == "sent"


# ==========================================
# 3. API Route Tests: /api/notifications
# ==========================================

@pytest.mark.asyncio
async def test_api_list_notifications(client: AsyncClient):
    resp = await client.get("/api/notifications")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_api_dispatch_notifications_endpoint(client: AsyncClient):
    mock_provider = MockNotificationProvider(channel_name="whatsapp")

    with patch("app.notifications.service.NotificationService.get_provider", return_value=mock_provider):
        resp = await client.post(
            f"/api/notifications/dispatch?user_id={TEST_USER_ID}&opportunity_id={TEST_OPPORTUNITY_ID}&channel=whatsapp"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == str(TEST_USER_ID)
        assert "qualified_count" in data
        assert "sent_count" in data


@pytest.mark.asyncio
async def test_api_dispatch_notifications_invalid_channel(client: AsyncClient):
    resp = await client.post(
        f"/api/notifications/dispatch?user_id={TEST_USER_ID}&channel=invalid_channel"
    )
    assert resp.status_code == 400
    assert "Invalid channel" in resp.json()["detail"]

