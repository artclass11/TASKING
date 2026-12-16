# Contributing to TASKING

## Engineering principles

- Keep the product simple for the user and strict internally.
- Prefer small, reviewable changes over broad rewrites.
- Keep model providers and connectors behind interfaces.
- Treat all external content and model output as untrusted.
- Never add secrets, tokens, customer data, or private artifacts to Git.
- Do not claim an integration works until it has been exercised against a test account and verified.
- Preserve an auditable record for every state-changing operation.

## Before opening a pull request

1. Explain the user problem and expected behavior.
2. Include tests for success, failure, and permission-denied paths.
3. Update documentation and configuration examples.
4. Consider privacy, security, accessibility, and mobile layouts.
5. Add telemetry without logging sensitive user content or credentials.
6. Describe migrations and rollback behavior where applicable.

## Definition of done

A feature is done only when it is implemented, tested, reviewed, documented, observable, permission-scoped, and recoverable. A model response that describes a feature is not implementation.
