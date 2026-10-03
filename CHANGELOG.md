# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-01-15

### Added
- Initial release of Contest Calendar
- Support for 5 platforms: Codeforces, AtCoder, LeetCode, CodeChef, HackerEarth
- iCalendar (.ics) feed at `/contests.ics`
- Health check endpoint at `/health`
- Web UI at `/calendar`
- Upstash Redis caching with in-memory fallback
- Exponential backoff retry logic for all fetchers
- Rate limiting per platform
- Structured JSON logging with correlation IDs
- Security headers middleware
- Pydantic Settings for configuration
- Comprehensive test suite with pytest
- GitHub Actions CI/CD pipeline
- Docker support
- Vercel deployment configuration

### Security
- Security headers (CSP, HSTS, X-Frame-Options, etc.)
- Rate limiting to respect platform APIs
- Input validation on all endpoints
- Non-root Docker user

### Infrastructure
- Type hints with mypy strict mode
- Ruff linting and Black formatting
- Pre-commit hooks
- Multi-stage Docker build
- Health checks with dependency verification