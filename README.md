# nCore Importer

![Version](https://img.shields.io/badge/version-1.9.0-blue)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Docker](https://img.shields.io/badge/Docker-supported-2496ED)
![License](https://img.shields.io/badge/license-GPL--3.0-green)
![Architecture](https://img.shields.io/badge/ARM64-tested-success)

A self-hosted media recommendation and authorized torrent import
automation service with configurable filters, scheduling,
TMDB integration and qBittorrent support.

## Features

- Automated recommendation processing
- TMDB metadata integration
- Genre and language filtering
- Resolution and file size filtering
- Duplicate detection
- Persistent SQLite history
- Configurable scheduling and quiet hours
- Configurable timezone
- Automatic retry scheduling
- Dry-run mode
- Content authorization checks
- Torrent integrity verification
- Stopped torrent imports
- Configurable download path
- Application logging
- Docker Compose deployment

## Architecture

```mermaid
flowchart TD
    A[Scheduler] --> B[Recommendation Source]
    B --> C[Metadata Processing]
    C <--> D[TMDB API]
    C --> E[Filtering]
    E --> F[Duplicate Detection]
    F <--> G[(SQLite Database)]
    F --> H[Authorization]
    H --> I{Dry Run}
    I -->|Yes| J[Report Results]
    I -->|No| K[Torrent Validation]
    K --> L[qBittorrent API]
    L --> M[Stopped Torrent Queue]
```

## Requirements

- Docker
- Docker Compose v2
- qBittorrent with Web API access
- TMDB API read access token
- Authorized nCore account

The Docker image has been built and tested on ARM64.
AMD64 compatibility has not yet been verified.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/RobiiHUN/ncore-importer.git
cd ncore-importer
```

### 2. Create configuration files

```bash
cp .env.example .env
chmod 600 .env

cp config/config.example.yaml config/config.yaml

cp config/approved_torrents.example.json \
   config/approved_torrents.json

mkdir -p data logs
```

### 3. Configure credentials

Edit the local environment file:

```bash
nano .env
```

| Variable | Description |
|---|---|
| NCORE_USERNAME | nCore username |
| NCORE_PASSWORD | nCore password |
| TMDB_TOKEN | TMDB API read access token |
| QBT_URL | qBittorrent Web API URL |
| QBT_USERNAME | qBittorrent username |
| QBT_PASSWORD | qBittorrent password |
| TZ | Application timezone |

Never commit or share your actual `.env` file.

The example qBittorrent hostname requires a shared Docker
network. Alternatively, configure a reachable qBittorrent
Web API address.

### 4. Configure the application

```bash
nano config/config.yaml
```

The example configuration uses conservative defaults.

| Setting | Default |
|---|---|
| Scheduler interval | 360 minutes |
| History interval | 60 seconds |
| Maximum resolution | 1080 |
| Maximum file size | 10 GB |
| Preferred language | Hungarian |
| Quiet hours | 22:00 - 08:00 |
| Timezone | Europe/Budapest |
| Dry run | Enabled |
| Authorized content only | Enabled |
| Download path | qBittorrent default |

Unknown resolution metadata may be accepted by the
recommendation selection logic.

Review the source settings before enabling live processing.
Only authorize content that you have permission to access
and distribute.

### 5. Build the Docker image

```bash
docker compose build
```

### 6. Start the service

```bash
docker compose up -d
```

### 7. View application logs

```bash
docker compose logs -f
```

### 8. Stop the service

```bash
docker compose down
```

## Scheduling

The scheduler supports configurable processing intervals
and quiet hours.

The default quiet period is between 22:00 and 08:00.

```yaml
scheduler:
  interval_minutes: 360
  run_on_startup: true
  history_interval_seconds: 60
  quiet_hours:
    enabled: true
    start: "22:00"
    end: "08:00"
```

## Filtering

The application supports configurable genre, language,
resolution and file size filters.

```yaml
filters:
  genres:
    - action
    - comedy
    - thriller
    - science fiction
    - adventure
  genre_match: any
  max_resolution: 1080
  max_size_bytes: 10000000000
  languages:
    - hu
  match_mode: all
  reject_unknown_metadata: true
```

## Import Behavior

Torrents are added to qBittorrent in a stopped state.

Users must review and resume imported torrents manually
or use a separate compatible storage management service.

Dry-run mode prevents torrent imports, but may still
perform source requests and update local history.

## Persistent Storage

| Directory | Purpose |
|---|---|
| config/ | Application configuration |
| data/ | SQLite database and runtime state |
| logs/ | Application logs |

## Project Structure

```text
ncore-importer/
├── app/
├── config/
│   ├── config.example.yaml
│   └── approved_torrents.example.json
├── .dockerignore
├── .env.example
├── .gitignore
├── compose.yaml
├── Dockerfile
├── requirements.txt
├── COPYRIGHT
├── LICENSE
├── SECURITY.md
└── README.md
```

## Security

Sensitive runtime files are excluded from version control:

- Environment files containing credentials
- API tokens
- Local databases
- Application logs
- Approval manifests
- Torrent files
- Backup files

See [SECURITY.md](SECURITY.md) for additional information.

## Testing

The following checks have been completed:

- Python syntax validation
- ARM64 Docker image build
- Quiet hours boundary tests
- Midnight rollover tests
- Configurable file size limit tests
- Missing authorization manifest handling

Full end-to-end integration testing and AMD64 validation
are not yet complete.

## Contributing

Contributions, bug reports and feature suggestions
are welcome.

Please do not include credentials, tracker passkeys,
personal information or private torrent files in issues
or pull requests.

## Responsible Use

This project is intended for authorized content only.

Users are responsible for complying with applicable
copyright laws and the terms of connected services.

This is an independent project and is not affiliated
with nCore, TMDB or qBittorrent.

## License

This project is licensed under the GNU General Public
License v3.0 only (GPL-3.0-only).

See [LICENSE](LICENSE) and [COPYRIGHT](COPYRIGHT).

Third-party dependencies retain their respective licenses.

## Author

**RobiiHUN**

Copyright (C) 2026 RobiiHUN
