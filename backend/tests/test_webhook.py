import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import HTTPException
from pydantic import ValidationError

from app.config import Settings
from app.routers import transcripts as transcripts_router
from app.schemas.pm import TranscriptWebhookPayload

SECRET = "test-webhook-secret-123"

PAYLOAD = TranscriptWebhookPayload(
    project_id="507f1f77bcf86cd799439011",
    source="slack",
    text="Kasun: TEL-3 is blocked by missing Ops firewall ticket.",
    sender="Kasun",
)


def _settings(secret: str) -> Settings:
    return Settings(webhook_secret=secret, webhook_actor_email="webhook@pm-tool.local")


class WebhookSecretTests(unittest.IsolatedAsyncioTestCase):
    async def test_valid_secret_ingests_transcript(self) -> None:
        sentinel = object()
        ingest = AsyncMock(return_value=sentinel)
        with patch.object(transcripts_router, "get_settings", return_value=_settings(SECRET)), patch.object(
            transcripts_router, "_ingest_transcript", ingest
        ):
            result = await transcripts_router.ingest_transcript_webhook(PAYLOAD, x_webhook_secret=SECRET)

        self.assertIs(result, sentinel)
        ingest.assert_awaited_once()
        kwargs = ingest.await_args.kwargs
        self.assertEqual(kwargs["project_id"], PAYLOAD.project_id)
        self.assertEqual(kwargs["raw_text"], PAYLOAD.text)
        self.assertEqual(kwargs["actor_email"], "webhook@pm-tool.local")
        self.assertEqual(kwargs["actor_name"], "Kasun via slack")
        self.assertEqual(kwargs["audit_action"], "transcript.webhook_ingested")

    async def test_invalid_secret_is_rejected(self) -> None:
        ingest = AsyncMock()
        with patch.object(transcripts_router, "get_settings", return_value=_settings(SECRET)), patch.object(
            transcripts_router, "_ingest_transcript", ingest
        ):
            with self.assertRaises(HTTPException) as ctx:
                await transcripts_router.ingest_transcript_webhook(PAYLOAD, x_webhook_secret="wrong-secret")

        self.assertEqual(ctx.exception.status_code, 401)
        ingest.assert_not_awaited()

    async def test_missing_secret_is_rejected_when_configured(self) -> None:
        ingest = AsyncMock()
        with patch.object(transcripts_router, "get_settings", return_value=_settings(SECRET)), patch.object(
            transcripts_router, "_ingest_transcript", ingest
        ):
            with self.assertRaises(HTTPException) as ctx:
                await transcripts_router.ingest_transcript_webhook(PAYLOAD, x_webhook_secret=None)

        self.assertEqual(ctx.exception.status_code, 401)
        ingest.assert_not_awaited()

    async def test_no_secret_configured_allows_call(self) -> None:
        ingest = AsyncMock(return_value="ok")
        with patch.object(transcripts_router, "get_settings", return_value=_settings("")), patch.object(
            transcripts_router, "_ingest_transcript", ingest
        ):
            result = await transcripts_router.ingest_transcript_webhook(PAYLOAD, x_webhook_secret=None)

        self.assertEqual(result, "ok")
        ingest.assert_awaited_once()


class WebhookPayloadValidationTests(unittest.TestCase):
    def test_rejects_short_text(self) -> None:
        with self.assertRaises(ValidationError):
            TranscriptWebhookPayload(project_id="p1", source="teams", text="hi")

    def test_rejects_invalid_source(self) -> None:
        with self.assertRaises(ValidationError):
            TranscriptWebhookPayload(project_id="p1", source="<script>", text="Amaya: TEL-4 is at 80%.")

    def test_sender_is_optional(self) -> None:
        payload = TranscriptWebhookPayload(project_id="p1", source="teams", text="Amaya: TEL-4 is at 80%.")
        self.assertIsNone(payload.sender)


if __name__ == "__main__":
    unittest.main()
