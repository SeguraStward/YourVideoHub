# 0009. Testing strategy and TDD

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

The project is built to high engineering standards and in small increments. Some parts are pure logic with clear rules (URL parsing, the job state machine, progress rules). Others depend on external systems that change without warning (yt-dlp sites, the YouTube player).

## Decision

1. **Test-driven development (red → green → refactor) is the default** for the domain, the use cases, the API routes and frontend logic (hooks, the player adapter's state handling).
2. **Spike, then test.** When the behaviour of an external system is unknown, we write a throwaway spike in a `spike/*` branch that is **never merged**. Then we write the real implementation test-first.
3. **Fakes over mocks.** Every port has an in-memory fake that respects the port's contract. Mocks are only for asserting interactions that have no observable state.
4. **The test pyramid:**
   - *Unit:* domain and use cases with fakes. Milliseconds. Most tests are here.
   - *Integration:* FastAPI `TestClient`/httpx with a real SQLite file and fake external adapters.
   - *Contract:* the real yt-dlp and oEmbed adapters against the internet, **nightly only**.
   - *E2E:* Playwright against the production Docker image, using the fake downloader (enabled by `YVH_FAKE_DOWNLOADER=1` in a test-only compose file). A few journeys only.
     Third-party scripts are faked at the network boundary: the E2E tests answer `https://www.youtube.com/iframe_api` with a fake YouTube API (`frontend/e2e/fakeYouTube.ts`), so our own player adapter, the CSP and the API still run for real. Real YouTube playback is checked by hand when the adapter changes.
5. Each user-story acceptance criterion in SPEC.md has at least one test that names it (for example, `test_us1_duplicate_url_returns_409`).
6. **Coverage gates:** 90 % on `domain/` and `application/`, 80 % overall, measured but not chased.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **TDD on logic + spikes for unknowns + thin E2E** | Fast feedback; good design pressure; stable CI | Requires discipline; fakes must be maintained |
| TDD everything, including adapters | Uniform | Slow, flaky tests that depend on the internet; tests that lock in third-party behaviour |
| Tests after the code | Faster at first | Tends to leave logic untested; weaker design feedback |
| Mostly E2E | Realistic | Slow, flaky, and gives poor pointers to failures |

## Consequences

- Commits often come in pairs: `test: ...` (red) followed by `feat: ...` (green), or both in one commit if the step is small. Either way, **every commit on `main` passes CI**.
- Fakes live in `backend/tests/fakes/` and are reused by unit and integration tests.
