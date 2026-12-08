"""DNS-based email deliverability check used at registration.

Syntax is already enforced by pydantic's EmailStr. This adds a DNS lookup so that
addresses on domains that do not exist (or publish no mail exchanger) are rejected,
while real domains, including subdomains such as mail.university.edu, are accepted.

It cannot prove that the mailbox itself exists: that requires sending a verification
email. If DNS is unreachable or times out, the address is allowed rather than blocking
legitimate users.
"""

import logging

import email_validator
from starlette.concurrency import run_in_threadpool

logger = logging.getLogger("email_checks")

DNS_TIMEOUT_SECONDS = 5


def _check_sync(email: str) -> str | None:
    try:
        email_validator.validate_email(
            email,
            check_deliverability=True,
            timeout=DNS_TIMEOUT_SECONDS,
        )
    except email_validator.EmailUndeliverableError as err:
        return str(err)
    except email_validator.EmailNotValidError as err:
        return str(err)
    except Exception:  # resolver failures must never block registration
        logger.warning("Email DNS check failed unexpectedly; allowing address.", exc_info=True)
    return None


async def email_undeliverable_reason(email: str) -> str | None:
    """Returns a human-readable reason if the email's domain cannot receive mail, else None."""
    return await run_in_threadpool(_check_sync, email)
