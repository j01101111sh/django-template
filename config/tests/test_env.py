"""Tests for the typed environment reader."""

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.env import Env


class EnvTests(SimpleTestCase):
    """Reading, registering and requiring environment variables."""

    def test_each_type_is_parsed(self) -> None:
        """Every typed getter parses the value from the environment."""
        env = Env({"S": " text ", "T": "Yes", "F": "0", "I": "12", "L": "a, b,,"})
        assert env.get_str("S", default="", description="d") == "text"
        assert env.get_bool("T", default=False, description="d") is True
        assert env.get_bool("F", default=True, description="d") is False
        assert env.get_int("I", default=0, description="d") == 12
        assert env.get_list("L", default=[], description="d") == ["a", "b"]

    def test_unset_and_blank_values_use_the_default(self) -> None:
        """A blank value counts as unset."""
        env = Env({"BLANK": "  "})
        assert env.get_int("BLANK", default=5, description="d") == 5
        assert env.get_list("UNSET", default=["a"], description="d") == ["a"]

    def test_invalid_value_names_the_variable(self) -> None:
        """A value of the wrong type stops startup with a clear message."""
        env = Env({"PORT": "eighty", "FLAG": "maybe"})
        with self.assertRaisesMessage(ImproperlyConfigured, "PORT is invalid"):
            env.get_int("PORT", default=80, description="d")
        with self.assertRaisesMessage(ImproperlyConfigured, "FLAG is invalid"):
            env.get_bool("FLAG", default=False, description="d")

    def test_custom_parser_is_used_and_a_bad_secret_is_not_repeated(self) -> None:
        """``get_parsed`` reports what the parser says, without a secret's value."""
        env = Env({"KEY": "hunter2"})

        def reject(raw: str) -> str:
            """Accept nothing."""
            raise ValueError("expected something else")

        with self.assertRaisesMessage(
            ImproperlyConfigured,
            "KEY is invalid: expected something else",
        ) as caught:
            env.get_parsed(
                "KEY",
                parser=reject,
                type_name="str",
                default="",
                description="d",
                secret=True,
            )
        assert "hunter2" not in str(caught.exception)

    def test_registering_twice_is_an_error(self) -> None:
        """A variable has one type, default and description."""
        env = Env({})
        env.get_str("NAME", default="", description="d")
        with self.assertRaisesMessage(ValueError, "NAME is registered twice"):
            env.get_str("NAME", default="", description="d")

    def test_check_required_names_every_missing_variable(self) -> None:
        """Unset and blank required variables are all reported together."""
        env = Env({"PRESENT": "x", "BLANK": ""})
        for name in ("PRESENT", "BLANK", "ABSENT"):
            env.get_str(name, default="dev", description="d", required_in_prod=True)
        env.get_str("OPTIONAL", default="", description="d")
        with self.assertRaisesMessage(
            ImproperlyConfigured,
            "Missing required environment variables: BLANK, ABSENT.",
        ):
            env.check_required(production=True)
        env.check_required(production=False)

    def test_variable_required_everywhere_gives_its_hint(self) -> None:
        """Development also stops, and the message says how to fix it."""
        env = Env({})
        env.get_str(
            "URL",
            default="",
            description="d",
            required_everywhere=True,
            hint="Set URL to this or that.",
        )
        with self.assertRaisesMessage(
            ImproperlyConfigured,
            "Missing required environment variables: URL. Set URL to this or that.",
        ):
            env.check_required(production=False)

    def test_alternative_satisfies_a_requirement(self) -> None:
        """A required variable may be replaced by its named alternative."""
        env = Env({"OTHER": "x"})
        env.get_str(
            "URL",
            default="",
            description="d",
            required_in_prod=True,
            alternative="OTHER",
        )
        env.check_required(production=True)
