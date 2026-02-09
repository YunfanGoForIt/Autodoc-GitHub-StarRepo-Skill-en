# GitHub Stars API

## Fetch Starred Repositories

```python
from github_stars import GitHubMonitor

monitor = GitHubMonitor(token)

# Recent 10
stars = await monitor.fetch_recent_stars(limit=10)

# All (auto-paginated)
all_stars = await monitor.fetch_all_stars()
```

## Return Data

```python
{
    "id": 123456,
    "full_name": "owner/repo",
    "description": "Project description",
    "html_url": "https://github.com/owner/repo",
    "language": "Python",
    "stargazers_count": 1000
}
```

## Token Configuration

Set in `.env`:
```bash
GITHUB_TOKEN=ghp_xxx
```
