from datetime import datetime, timezone
import logging
from typing import Optional
import httpx

from app.notifications.base import BaseNotificationProvider
from app.notifications.schemas import NotificationDeliveryResult, NotificationPayload

logger = logging.getLogger(__name__)


class TelegramNotificationProvider(BaseNotificationProvider):
    """
    Telegram Bot API delivery provider.
    Sends structured opportunity alert messages via Telegram bot.
    """

    BASE_URL = "https://api.telegram.org"

    def __init__(
        self,
        bot_token: Optional[str] = None,
        default_chat_id: Optional[str] = None,
        timeout: float = 10.0,
    ):
        self.bot_token = bot_token
        self.default_chat_id = default_chat_id
        self.timeout = timeout

    def format_message(self, payload: NotificationPayload) -> str:
        """Format clean Markdown message for Telegram."""
        company_str = payload.company or "Hiring Team"
        location_str = payload.location or "Location Unspecified"
        type_str = payload.opportunity_type.capitalize()
        skills_str = " · ".join(payload.skills[:8]) if payload.skills else "Not explicitly specified"

        lines = [
            "🎯 *New Opportunity Match*",
            "",
            f"*{payload.opportunity_title}*",
            f"🏢 {company_str}",
            f"📍 {location_str}",
            f"💼 {type_str}",
            "",
            f"⚡ *Stage-1 Match:* `{payload.stage1_score:.1f}/100`",
        ]

        if payload.stage2_score is not None:
            rec_str = payload.recommendation.replace("_", " ").title() if payload.recommendation else "N/A"
            urg_str = payload.urgency.upper() if payload.urgency else "MEDIUM"
            lines.extend([
                f"🤖 *AI Relevance:* `{payload.stage2_score}/100`",
                f"✨ *Recommendation:* {rec_str}",
                f"🔥 *Urgency:* {urg_str}",
            ])

        lines.extend([
            "",
            f"🛠 *Skills:* {skills_str}",
        ])

        if payload.why_matched:
            lines.extend([
                "",
                f"💡 *Why:* {payload.why_matched}",
            ])

        lines.extend([
            "",
            f"🔗 [View & Apply]({payload.url})",
        ])

        return "\n".join(lines)

    async def send_notification(
        self,
        recipient: str,
        payload: NotificationPayload,
    ) -> NotificationDeliveryResult:
        chat_id = recipient or self.default_chat_id

        if not self.bot_token:
            err_msg = "TELEGRAM_BOT_TOKEN is not configured."
            logger.warning(err_msg)
            return NotificationDeliveryResult(
                success=False,
                channel="telegram",
                recipient=str(chat_id or "unknown"),
                error=err_msg,
            )

        if not chat_id:
            err_msg = "Telegram chat_id is missing."
            logger.warning(err_msg)
            return NotificationDeliveryResult(
                success=False,
                channel="telegram",
                recipient="unspecified",
                error=err_msg,
            )

        message_text = self.format_message(payload)
        url = f"{self.BASE_URL}/bot{self.bot_token}/sendMessage"

        body = {
            "chat_id": chat_id,
            "text": message_text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False,
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(url, json=body)
                
                # If markdown parsing failed on Telegram side, retry once as plain text
                if resp.status_code == 400 and "can't parse entities" in resp.text.lower():
                    logger.warning("Telegram markdown entity parsing failed, retrying plain text.")
                    body.pop("parse_mode", None)
                    resp = await client.post(url, json=body)

                resp.raise_for_status()
                resp_json = resp.json()

                message_id = str(resp_json.get("result", {}).get("message_id", ""))
                return NotificationDeliveryResult(
                    success=True,
                    channel="telegram",
                    recipient=str(chat_id),
                    message_id=message_id,
                    sent_at=datetime.now(timezone.utc),
                )

        except httpx.TimeoutException as exc:
            err = f"Telegram dispatch timed out after {self.timeout}s: {exc}"
            logger.error(err)
            return NotificationDeliveryResult(
                success=False,
                channel="telegram",
                recipient=str(chat_id),
                error=err,
            )
        except httpx.HTTPStatusError as exc:
            err = f"Telegram API HTTP error {exc.response.status_code}: {exc.response.text}"
            logger.error(err)
            return NotificationDeliveryResult(
                success=False,
                channel="telegram",
                recipient=str(chat_id),
                error=err,
            )
        except Exception as exc:
            err = f"Unexpected error dispatching to Telegram: {exc}"
            logger.error(err)
            return NotificationDeliveryResult(
                success=False,
                channel="telegram",
                recipient=str(chat_id),
                error=err,
            )
