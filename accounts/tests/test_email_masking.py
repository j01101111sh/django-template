"""Tests for masking email addresses."""

from django.test import SimpleTestCase

from accounts.services.email_masking import mask_email


class MaskEmailTests(SimpleTestCase):
    """Only the ends of the local part stay readable."""

    def test_local_part_is_hidden(self) -> None:
        """Each length of local part is masked, and the domain is kept."""
        for email, masked in (
            ("a@example.com", "*@example.com"),
            ("ab@example.com", "a*@example.com"),
            ("alice@example.com", "a***e@example.com"),
            ("not-an-email", "not-an-email"),
        ):
            with self.subTest(email=email):
                self.assertEqual(mask_email(email), masked)
