# Configuration Reference

This document provides a comprehensive reference for all captn configuration options.

## Table of Contents

- [Configuration File](#configuration-file)
- [File Format](#file-format)
- [Configuration Sections](#configuration-sections)
  - [general](#general)
  - [logging](#logging)
  - [update](#update)
  - [updateVerification](#updateverification)
  - [prune](#prune)
  - [selfUpdate](#selfupdate)
  - [preScripts](#prescripts)
  - [postScripts](#postscripts)
  - [Registry Support](#registry-support)
  - [docker](#docker)
  - [ghcr](#ghcr)
  - [registryAuth](#registryauth)
    - [registry-credentials.json](#registry-credentialsjson)
  - [envFiltering](#envfiltering)
  - [labelFiltering](#labelfiltering)
  - [notifiers](#notifiers)
    - [Update Report Reference](#update-report-reference)
  - [notifiers.telegram](#notifierstelegram)
  - [notifiers.email](#notifiersemail)
  - [assignments](#assignments)
  - [rules](#rules)
- [Built-in Rules](#built-in-rules)
- [Custom Rules](#custom-rules)
- [Rule Properties](#rule-properties)
- [Complete Example](#complete-example)

---

## Configuration File

### Location

**Default:** `/app/conf/captn.cfg`

When running in Docker:
- Mount configuration directory: `-v ~/captn/conf:/app/conf`
- Configuration file: `~/captn/conf/captn.cfg`
- Example file: `~/captn/conf/captn.example.cfg` (auto-generated)

### Creating Configuration

1. An example configuration is automatically created at `/app/conf/captn.example.cfg`
2. Copy the example to create your configuration:
   ```bash
   cp ~/captn/conf/captn.example.cfg ~/captn/conf/captn.cfg
   ```
3. Edit the configuration file to match your needs

---

## File Format

The configuration file uses the INI format:

```ini
[section]
key = value
```

### Data Types

- **Boolean**: `true` or `false` (lowercase)
- **String**: Plain text
- **Integer**: Numeric values without decimals
- **Duration**: Number + unit (`30s`, `2m`, `1h`, `24h`, `7d`)
- **JSON**: JSON objects or arrays (for rules and complex structures)

### Duration Format

Durations use the format: `<number><unit>`

**Units:**
- `s` = seconds
- `m` = minutes
- `h` = hours
- `d` = days

**Examples:**
- `30s` = 30 seconds
- `5m` = 5 minutes
- `2h` = 2 hours
- `24h` = 24 hours
- `7d` = 7 days

### Comments

Lines starting with `#` are comments:

```ini
# This is a comment
[section]
# This setting controls...
key = value
```

---

## Configuration Sections

### `[general]`

General application settings.

#### `dryRun`

Enable dry-run mode (no actual updates will be performed).

- **Type:** Boolean
- **Default:** `false`
- **Values:** `true`, `false`

**Example:**
```ini
[general]
dryRun = false
```

**Note:** Can be overridden by `--dry-run` or `--run` command-line flags.

#### `cronSchedule`

Cron schedule for automatic updates when running in daemon mode.

- **Type:** String (cron expression)
- **Default:** `30 2 * * *` (daily at 2:30 AM)
- **Format:** `minute hour day month weekday`

**Cron Format:**
```
┌───────────── minute (0 - 59)
│ ┌───────────── hour (0 - 23)
│ │ ┌───────────── day of month (1 - 31)
│ │ │ ┌───────────── month (1 - 12)
│ │ │ │ ┌───────────── day of week (0 - 6) (Sunday = 0)
│ │ │ │ │
* * * * *
```

**Examples:**
```ini
# Daily at 2:30 AM
cronSchedule = 30 2 * * *

# Every 6 hours
cronSchedule = 0 */6 * * *

# Every 30 minutes
cronSchedule = */30 * * * *

# Weekly on Sunday at 2:00 AM
cronSchedule = 0 2 * * 0

# Monthly on the 1st at 3:00 AM
cronSchedule = 0 3 1 * *
```

#### `executionTimeout`

Maximum time a single captn execution run may take before it is considered hung and killed. Only relevant when running in daemon/scheduler mode. After this duration, the subprocess is forcefully terminated and an error is logged.

- **Type:** Duration
- **Default:** `10h`
- **Minimum:** `1m`

**Note:** If captn manages many containers with slow image pulls or long-running pre/post scripts, increase accordingly.

---

### `[logging]`

Logging configuration.

#### `level`

Logging verbosity level.

- **Type:** String
- **Default:** `INFO`
- **Values:** `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`

**Descriptions:**
- `DEBUG`: Most verbose, shows all details including function calls
- `INFO`: Standard operational information (recommended)
- `WARNING`: Only warnings and errors
- `ERROR`: Only error conditions
- `CRITICAL`: Only critical failures

**Example:**
```ini
[logging]
level = INFO
```

**Note:** Can be overridden by `--log-level` command-line flag.

---

### `[update]`

Container update settings.

#### `delayBetweenUpdates`

Delay between processing updates for the same container (progressive upgrades).

- **Type:** Duration
- **Default:** `2m`
- **Minimum:** `0s`

**Purpose:** Prevents overwhelming the system and allows time for verification between progressive updates.

**Example:**
```ini
[update]
delayBetweenUpdates = 2m
```

**Note:** Only applies when progressive upgrades are enabled in the rule and multiple versions are being applied.

#### `skipOlderTags`

Ignore tags whose image is older than the running image.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Purpose:** Some repositories keep tags from an old versioning scheme that look like a higher version than the current one (e.g. Lidarr `8.1.2135` from years ago vs. the current `2.14.5`). Such tags are dropped before update evaluation.

**How it works:**
- The reference is the date of the running tag in the registry listing (Docker Hub `last_updated`, OCI image creation date). If the registry has no date for it, the creation date of the local image is used.
- A tag is dropped only if its image is more than one day older than the reference. The tolerance covers registries that rebuild several maintained tags in one batch.
- Tags without a known date are kept and ordered by version as before.

**Example:**
```ini
[update]
skipOlderTags = true
```

---

### `[updateVerification]`

Settings for verifying container stability after updates.

#### `maxWait`

Maximum time to wait for a container to become stable after update.

- **Type:** Duration
- **Default:** `480s` (8 minutes)
- **Minimum:** `0s`

**Example:**
```ini
[updateVerification]
maxWait = 480s
```

#### `stableTime`

Time a container must remain in a healthy state before considering the update successful.

- **Type:** Duration
- **Default:** `15s`
- **Minimum:** `0s`

**Example:**
```ini
[updateVerification]
stableTime = 15s
```

#### `checkInterval`

Interval between stability checks during update verification.

- **Type:** Duration
- **Default:** `5s`
- **Minimum:** `0s`

**Example:**
```ini
[updateVerification]
checkInterval = 5s
```

#### `gracePeriod`

Additional time to wait after container becomes stable before proceeding.

- **Type:** Duration
- **Default:** `15s`
- **Minimum:** `0s`

**Purpose:** Provides a buffer to catch any late failures after initial stability.

**Example:**
```ini
[updateVerification]
gracePeriod = 15s
```

**Complete Example:**
```ini
[updateVerification]
maxWait = 480s        # Wait up to 8 minutes
stableTime = 15s      # Must be stable for 15 seconds
checkInterval = 5s    # Check every 5 seconds
gracePeriod = 15s     # Wait additional 15 seconds after stable
```

---

### `[prune]`

Cleanup settings for images and containers.

#### `removeUnusedImages`

Remove unused Docker images after successful updates.

- **Type:** Boolean
- **Default:** `false`
- **Values:** `true`, `false`

**Example:**
```ini
[prune]
removeUnusedImages = false
```

**Note:** Images are only removed if they are not being used by any container.

#### `removeOldContainers`

Remove old backup containers after successful updates.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Example:**
```ini
[prune]
removeOldContainers = true
```

**Backup Container Identification:**
Backup containers are identified by:
- Container name contains `_bak_cu_` (\_**ba**c**k**up_**c**aptn_**u**pdater)
- Container status is "exited"
- Container name ends with timestamp: `YYYYMMDD-HHMMSS`

**Example backup name:** `nginx_bak_cu_20250115_143022`

#### `minBackupAge`

Minimum age a backup container must reach before it can be deleted.

- **Type:** Duration
- **Default:** `48h`
- **Minimum:** `0s` (immediate deletion allowed)

**Example:**
```ini
[prune]
minBackupAge = 48h
```

#### `minBackupsToKeep`

Minimum number of backup containers to keep for each container.

- **Type:** Integer
- **Default:** `1`
- **Minimum:** `0` (no backups kept)

**Example:**
```ini
[prune]
minBackupsToKeep = 1
```

**Complete Example:**
```ini
[prune]
removeUnusedImages = true
removeOldContainers = true
minBackupAge = 48h
minBackupsToKeep = 2
```

**Cleanup Logic:**
- Backups younger than `minBackupAge` are always kept
- At least `minBackupsToKeep` backups are kept per container
- Older backups beyond `minBackupsToKeep` are removed

---

### `[selfUpdate]`

Settings for captn self-update functionality.

#### `removeHelperContainer`

Remove helper containers after successful self-updates.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Purpose:** Helper containers are temporary containers created to perform the actual update of the captn container itself.

**Example:**
```ini
[selfUpdate]
removeHelperContainer = true
```

**Options:**
- `true`: Helper container is automatically removed after completion (recommended)
- `false`: Helper container remains for manual inspection (debugging)

---

### `[preScripts]`

Configuration for pre-update script execution.

#### `enabled`

Enable pre-update script execution.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Example:**
```ini
[preScripts]
enabled = true
```

#### `scriptsDirectory`

Directory containing pre-update scripts.

- **Type:** String (path)
- **Default:** `/app/conf/scripts`

**Example:**
```ini
[preScripts]
scriptsDirectory = /app/conf/scripts
```

**Note:** When running in Docker, mount this directory: `-v ~/captn/conf/scripts:/app/conf/scripts`

#### `timeout`

Maximum time allowed for pre-script execution.

- **Type:** Duration
- **Default:** `5m`
- **Minimum:** `0s`

**Example:**
```ini
[preScripts]
timeout = 5m
```

**Note:** If a script doesn't complete within this time, it will be terminated.

#### `continueOnFailure`

Whether to continue with the update if pre-script fails.

- **Type:** Boolean
- **Default:** `false`
- **Values:** `true`, `false`

**Example:**
```ini
[preScripts]
continueOnFailure = false
```

**Options:**
- `false`: Abort update if pre-script fails (recommended)
- `true`: Continue with update even if pre-script fails

**Complete Example:**
```ini
[preScripts]
enabled = true
scriptsDirectory = /app/conf/scripts
timeout = 10m
continueOnFailure = false
```

---

### `[postScripts]`

Configuration for post-update script execution.

#### `enabled`

Enable post-update script execution.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Example:**
```ini
[postScripts]
enabled = true
```

#### `scriptsDirectory`

Directory containing post-update scripts.

- **Type:** String (path)
- **Default:** `/app/conf/scripts`

**Example:**
```ini
[postScripts]
scriptsDirectory = /app/conf/scripts
```

#### `timeout`

Maximum time allowed for post-script execution.

- **Type:** Duration
- **Default:** `5m`
- **Minimum:** `0s`

**Example:**
```ini
[postScripts]
timeout = 5m
```

#### `rollbackOnFailure`

Whether to rollback the container if post-script fails.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Example:**
```ini
[postScripts]
rollbackOnFailure = true
```

**Options:**
- `true`: Rollback to previous version if post-script fails (recommended)
- `false`: Keep updated version even if post-script fails. The update is still reported as successful, with the post-script failure and its output as a warning.

**Script output in reports:** When a pre- or post-script fails, Telegram and email reports show the failure together with the last lines of the script output (exit reason included). Long output is shortened from the top: email shows up to 20 lines / 2000 characters, Telegram up to 8 lines / 600 characters per entry.

**Complete Example:**
```ini
[postScripts]
enabled = true
scriptsDirectory = /app/conf/scripts
timeout = 10m
rollbackOnFailure = true
```

---

## Registry Support

captn discovers available image tags from the registry referenced in each container's image. The registry type is detected automatically from the image reference.

### How registries are detected

From an image reference like `registry.example.com/myorg/myapp:1.2.3`, captn extracts:

| Component     | Example                |
| ------------- | ---------------------- |
| Registry host | `registry.example.com` |
| Repository    | `myorg/myapp`          |
| Tag           | `1.2.3`                |

Detection rules:

- **No hostname** (e.g. `nginx:1.25`): `docker.io` (Docker Hub, `library/` namespace implied)
- **Hostname without dot** (e.g. `myorg/myapp:1.0`): `docker.io`
- **Hostname with dot** (e.g. `ghcr.io/org/app:1.0`): registry host is the first path segment

API URLs are built as `https://{registry}/v2/{repository}` for all non-Docker-Hub registries.

### Supported registry types

| Registry                      | Example image                        | Tag discovery                                  | Auth model                                            |
| ----------------------------- | ------------------------------------ | ---------------------------------------------- | ----------------------------------------------------- |
| **Docker Hub**                | `nginx:1.25`, `library/mariadb:11.4` | Docker Hub REST API (`/repositories/.../tags`) | Hub JWT login (`username` + `password`/`token`)       |
| **GitHub Container Registry** | `ghcr.io/org/app:1.0`                | OCI Distribution API (`/v2/.../tags/list`)     | Shared OCI Bearer challenge, or preconfigured `token` |
| **OCI v2 compatible**         | `registry.my-domain.com/org/app:1.0` | OCI Distribution API (`/v2/.../tags/list`)     | Shared OCI Bearer challenge (GitLab, Harbor, …)       |

GHCR and private/custom registries share the same OCI client and authentication flow. Docker Hub remains separate because its **tag listing** API is Hub-specific (not the OCI `/v2/.../tags/list` endpoint).

### Authentication for private registries

Private or authenticated registries require `[registryAuth]` to be enabled and a credentials file — see [registry-credentials.json](#registry-credentialsjson) for the full reference.

Authentication is used for both **tag discovery** and **image pulls**.

#### OCI Bearer challenge (GHCR, GitLab, Harbor, …)

For OCI registries, captn follows the Docker Registry HTTP API V2 auth challenge:

1. Probe the registry (typically the tags endpoint)
2. On HTTP 401, parse `WWW-Authenticate: Bearer realm=…,service=…,scope=…`
3. Request a short-lived token from the realm (with Basic credentials when configured)
4. Call `/v2/.../tags/list` and manifests with `Authorization: Bearer <token>`

Sending only HTTP Basic to `/v2/.../tags/list` is **not** sufficient for GitLab Container Registry and similar implementations.

Credential shapes:

| Registry             | Typical `registry-credentials.json` entry                                                                     |
| -------------------- | ------------------------------------------------------------------------------------------------------------- |
| Docker Hub           | `username` + `password` or PAT (`token`) under `https://registry.hub.docker.com/v2`                           |
| GHCR                 | `token` (GitHub PAT) under `https://ghcr.io/v2`, or username + PAT                                            |
| GitLab / private OCI | `username` + PAT/`password` under `https://registry.example.com/v2` (hostname match also works without `/v2`) |

### Limitations

- **OCI v2 required:** The registry must support the Distribution API endpoint `GET /v2/{repository}/tags/list`. Registries with non-standard APIs are not supported.
- **`latest` tag:** Containers pinned to `latest` may not receive semver-based update suggestions, because tag filtering requires a concrete version string to match against. Prefer explicit version tags (e.g. `1.2.3`) where updates are desired.
- **Pagination:** OCI v2 registries use `pageCrawlLimit`, `pageSize`, `tagSeek` and `rateLimitRetries` from `[ghcr]` (defaults: 1000 pages × 100 tags, seek enabled, 3 retries). If the page limit is reached before the end of the tag list, discovery fails for that image instead of evaluating an incomplete list — see [`tagSeek`](#tagseek).
- **Docker Hub anonymous pagination:** Without Docker Hub credentials, Docker Hub rejects tag list requests beyond an offset of about **1000 tags** (HTTP 403, e.g. page 11 with `pageSize = 100`) with a message such as *pagination offset too large for anonymous requests; sign in to page further*. Large public repositories (for example `library/lidarr`) often exceed this limit. captn then aborts tag discovery for that image, logs an error, and does **not** treat the failure as “no updates available”. To crawl the full tag list (including major/minor candidates), enable `[registryAuth]` and add Docker Hub credentials for `https://registry.hub.docker.com/v2` in `registry-credentials.json` (see below).

---

### `[docker]`

Docker Hub registry configuration.

**Applies to:** images from `docker.io` only (including unprefixed names like `nginx:1.25`).

#### `apiUrl`

Docker Hub API URL for fetching image metadata.

- **Type:** String (URL)
- **Default:** `https://registry.hub.docker.com/v2`

**Example:**
```ini
[docker]
apiUrl = https://registry.hub.docker.com/v2
```

**Note:** This section configures the Docker Hub API only. It does not apply to private or custom registries — those use OCI v2 automatically (see [Registry Support](#registry-support)).

#### `pageCrawlLimit`

Maximum number of pages to crawl when searching for images.

- **Type:** Integer
- **Default:** `1000`
- **Range:** `1` - `1000`

**Example:**
```ini
[docker]
pageCrawlLimit = 1000
```

**Note:** Higher values allow finding older images but increase API usage. Anonymous Docker Hub access is still capped by Hub’s pagination offset limit (~1000 tags); raising `pageCrawlLimit` alone does not bypass that — see [Limitations](#limitations) and `[registryAuth]`.

#### `pageSize`

Number of images to fetch per API request.

- **Type:** Integer
- **Default:** `100`
- **Range:** `1` - `100`

**Example:**
```ini
[docker]
pageSize = 100
```

**Note:** Higher values reduce API calls but increase memory usage.

**Complete Example:**
```ini
[docker]
apiUrl = https://registry.hub.docker.com/v2
pageCrawlLimit = 1000
pageSize = 100
```

---

### `[ghcr]`

GitHub Container Registry configuration.

#### `apiUrl`

GHCR API URL for fetching image metadata.

- **Type:** String (URL)
- **Default:** `https://ghcr.io/v2`

**Example:**
```ini
[ghcr]
apiUrl = https://ghcr.io/v2
```

#### `pageCrawlLimit`

Maximum number of pages to crawl when searching for images.

- **Type:** Integer
- **Default:** `1000`
- **Range:** `1` - `1000`

**Example:**
```ini
[ghcr]
pageCrawlLimit = 1000
```

#### `pageSize`

Number of images to fetch per API request.

- **Type:** Integer
- **Default:** `100`
- **Range:** `1` - `100`

**Example:**
```ini
[ghcr]
pageSize = 100
```

#### `tagSeek`

Start the tag crawl near the running tag instead of at the first tag.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Applies to:** GHCR and all other OCI v2 registries.

**Purpose:** Repositories with thousands of unrelated tags otherwise need many requests before the version tags appear, which quickly hits registry rate limits (HTTP 429).

**How it works:**
- **ghcr.io / lscr.io** list tags in push order (oldest first). captn starts the listing right after the running tag (`last=<running tag>`) and only crawls tags pushed later.
- **Other OCI registries** (GitLab, Harbor, …) list tags in lexical order. captn starts at the literal prefix of the running tag (`v3.1.0` → `v`) and stops once the listing has passed all tags that can match the running tag's pattern.
- If a registry does not behave as expected (unsorted listing, seek not supported, running tag not found), captn falls back to a full crawl automatically.
- An incomplete crawl (page limit reached) is treated as a discovery failure.

**Example:**
```ini
[ghcr]
tagSeek = true
```

#### `rateLimitRetries`

Retries per request after HTTP 429 (rate limit) during the OCI tag crawl.

- **Type:** Integer
- **Default:** `3`
- **Minimum:** `0` (fail immediately)

**Purpose:** captn waits as long as the registry asks via `Retry-After` (max. 60s per retry), otherwise 5s, 10s, 20s, … and continues the crawl where it stopped. When all retries are used up, discovery fails for that image.

**Note:** Anonymous GHCR access has a low rate limit. A GitHub token in [registry-credentials.json](#registry-credentialsjson) raises it considerably.

**Example:**
```ini
[ghcr]
rateLimitRetries = 3
```

**Complete Example:**
```ini
[ghcr]
apiUrl = https://ghcr.io/v2
pageCrawlLimit = 1000
pageSize = 100
tagSeek = true
rateLimitRetries = 3
```

---

### `[registryAuth]`

Registry authentication configuration for private repositories.

#### `enabled`

Enable registry authentication.

- **Type:** Boolean
- **Default:** `false`
- **Values:** `true`, `false`

**Example:**
```ini
[registryAuth]
enabled = false
```

#### `credentialsFile`

Path to the JSON credentials file (see [registry-credentials.json](#registry-credentialsjson)).

- **Type:** String (path)
- **Default:** `/app/conf/registry-credentials.json`
- **Required when:** `[registryAuth] enabled = true` (The file must exist and contain valid JSON)

**Example:**
```ini
[registryAuth]
credentialsFile = /app/conf/registry-credentials.json
```

#### registry-credentials.json

Credentials for private container registries. Referenced by `credentialsFile` in `[registryAuth]`.

**Default location:** `/app/conf/registry-credentials.json` (mount your config directory to `/app/conf` in Docker)

**File requirements:**

- Valid JSON format
- One or both top-level keys: `registries`, `repositories` (either may be omitted or empty)

**Top-level structure:**

| Key            | Purpose                                                                           |
| -------------- | --------------------------------------------------------------------------------- |
| `registries`   | Credentials applied to **all** repositories on a registry                         |
| `repositories` | Credentials for a **specific** repository — overrides `registries` for that image |

**Authentication priority:**

1. Repository-specific entry in `repositories` (if the image repository name matches)
2. Registry-level entry in `registries` (matched by API URL `https://{hostname}/v2`)
3. No authentication (anonymous access)

##### Registry keys (`registries`)

Use the registry **API URL** including the `/v2` suffix:

| Image                              | Registry key                         |
| ---------------------------------- | ------------------------------------ |
| `nginx:1.25`                       | `https://registry.hub.docker.com/v2` |
| `ghcr.io/org/app:1.0`              | `https://ghcr.io/v2`                 |
| `registry.example.com/org/app:1.0` | `https://registry.example.com/v2`    |

captn also attempts partial hostname matching (e.g. configured `example.com` may match `registry.example.com`).

##### Repository keys (`repositories`)

Use the repository path **without** the registry hostname, e.g.:

| Image reference                              | Repository key      |
| -------------------------------------------- | ------------------- |
| `captnio/captn:1.0`                          | `captnio/captn`     |
| `registry.example.com/myorg/private-app:2.0` | `myorg/private-app` |
| `ghcr.io/myorg/private-app:2.0`              | `myorg/private-app` |

```json
{
    "registries": {
        "https://registry.hub.docker.com/v2": {
            "username": "your_dockerhub_username",
            "password": "your_dockerhub_password_or_token"
        },
        "https://ghcr.io/v2": {
            "token": "your_github_personal_access_token"
        },
        "https://registry.example.com/v2": {
            "username": "your-gitlab-username",
            "password": "glpat-xxxxxxxxxxxx"
        }
    },
    "repositories": {
        "captnio/captn": {
            "username": "captnio",
            "password": "specific_token_for_captn"
        },
        "myorg/private-repo": {
            "token": "specific_token_for_private_repo"
        },
        "myorg/subgroup/private-app": {
            "username": "deploy-token-user",
            "password": "glpat-xxxxxxxxxxxx"
        }
    }
}
```

If both `registries` and `repositories` define credentials for the same image, **repository entries take precedence**.

##### Minimal examples

Docker Hub only (also required for large **public** Hub repositories when anonymous pagination is insufficient):

```json
{
    "registries": {
        "https://registry.hub.docker.com/v2": {
            "username": "myuser",
            "password": "dckr_pat_xxxxxxxx"
        }
    }
}
```

Single private GitLab project (repository-level):

```json
{
    "repositories": {
        "myorg/subgroup/my-app": {
            "username": "gitlab-ci-token",
            "password": "glpat-xxxxxxxxxxxx"
        }
    }
}
```

##### Security notes

- Store `registry-credentials.json` alongside `captn.cfg` in your mounted config directory
- Restrict file permissions (e.g. `chmod 600`)

**Complete `[registryAuth]` example:**
```ini
[registryAuth]
enabled = true
credentialsFile = /app/conf/registry-credentials.json
```

---

### `[envFiltering]`

Environment variable filtering during container recreation.

#### `enabled`

Enable environment variable filtering.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Purpose:** Filters out environment variables from the image that shouldn't be preserved during updates.

**Example:**
```ini
[envFiltering]
enabled = true
```

#### `excludePatterns`

Patterns for environment variables to exclude from container recreation.

- **Type:** JSON array of strings
- **Default:** `[]` (empty array)
- **Supports:** Wildcards (`*`, `?`, `[]`)

**Example:**
```ini
[envFiltering]
excludePatterns = [
    "IMMICH_BUILD_*",
    "NODE_VERSION",
    "BUILD_*",
    "GIT_*"
]
```

**Note:** These variables are typically build-time variables that shouldn't be preserved.

#### `preservePatterns`

Patterns for environment variables to always preserve.

- **Type:** JSON array of strings
- **Default:** `[]` (empty array)
- **Supports:** Wildcards (`*`, `?`, `[]`)

**Example:**
```ini
[envFiltering]
preservePatterns = [
    "TZ",
    "PUID",
    "PGID",
    "UMASK",
    "DB_*",
    "REDIS_*"
]
```

#### `containerSpecificRules`

Container-specific environment variable filtering rules.

- **Type:** JSON object
- **Default:** `{}` (empty object)

**Format:**
```json
{
    "container_name": {
        "excludePatterns": ["PATTERN1", "PATTERN2"],
        "preservePatterns": ["PATTERN3", "PATTERN4"]
    }
}
```

**Example:**
```ini
[envFiltering]
containerSpecificRules = {
    "immich": {
        "excludePatterns": [
            "IMMICH_BUILD_*",
            "IMMICH_SOURCE_*",
            "IMMICH_REPOSITORY_*"
        ],
        "preservePatterns": [
            "IMMICH_ENV",
            "IMMICH_LOG_LEVEL",
            "IMMICH_MACHINE_LEARNING_URL"
        ]
    },
    "nextcloud": {
        "excludePatterns": [
            "NC_BUILD_*"
        ],
        "preservePatterns": [
            "NC_*",
            "NEXTCLOUD_*"
        ]
    }
}
```

**Matching Logic:**
- Container names are matched using case-insensitive substring matching
- Example: `"immich"` matches `"immich-server"`, `"immich-api"`, etc.
- Container-specific rules override global patterns

**Complete Example:**
```ini
[envFiltering]
enabled = true
excludePatterns = [
    "BUILD_*",
    "GIT_*"
]
preservePatterns = [
    "TZ",
    "PUID",
    "PGID"
]
containerSpecificRules = {
    "immich": {
        "excludePatterns": [
            "IMMICH_BUILD_*"
        ],
        "preservePatterns": [
            "IMMICH_ENV"
        ]
    }
}
```

---

### `[labelFiltering]`

Label handling during container recreation.

When captn recreates a container with a new image, labels are merged instead of being copied 1:1 from the old container:

1. The labels of the old image form the base set.
2. The labels of the old container are applied on top, so user- and orchestrator-defined labels (e.g. Traefik, Compose) are retained.
3. For every key the new image defines, the value of the new image wins (e.g. `org.opencontainers.image.version` reflects the updated image).

The patterns below refine this merge. If the new image is not available locally (e.g. in dry-run mode, where no image is pulled), the container labels are kept unchanged.

#### `enabled`

Enable label filtering patterns.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Purpose:** When disabled, `excludePatterns`, `preservePatterns` and `containerSpecificRules` are ignored and only the plain merge applies (new image values overwrite, all additional container labels are kept).

**Example:**
```ini
[labelFiltering]
enabled = true
```

#### `excludePatterns`

Patterns for labels whose container value is never carried over. The label gets the value of the new image, or is removed if the new image does not define it.

- **Type:** JSON array of strings
- **Default:** `[]` (empty array)
- **Supports:** Wildcards (`*`, `?`, `[]`)

**Example:**
```ini
[labelFiltering]
excludePatterns = [
    "org.opencontainers.image.*",
    "org.label-schema.*"
]
```

**Note:** Useful to drop outdated metadata labels of the old image that the new image no longer defines.

#### `preservePatterns`

Patterns for labels whose container value is always kept, even if the new image defines a different value.

- **Type:** JSON array of strings
- **Default:** `[]` (empty array)
- **Supports:** Wildcards (`*`, `?`, `[]`)

**Example:**
```ini
[labelFiltering]
preservePatterns = [
    "traefik.*",
    "com.docker.compose.*",
    "captn.*"
]
```

**Note:** `preservePatterns` take precedence over `excludePatterns`.

#### `containerSpecificRules`

Container-specific label filtering rules.

- **Type:** JSON object
- **Default:** `{}` (empty object)

**Format:**
```json
{
    "container_name": {
        "excludePatterns": ["PATTERN1", "PATTERN2"],
        "preservePatterns": ["PATTERN3", "PATTERN4"]
    }
}
```

**Example:**
```ini
[labelFiltering]
containerSpecificRules = {
    "nextcloud": {
        "excludePatterns": [
            "org.opencontainers.image.*"
        ],
        "preservePatterns": [
            "org.opencontainers.image.title"
        ]
    }
}
```

**Matching Logic:**
- Container names are matched using case-insensitive substring matching
- Example: `"immich"` matches `"immich-server"`, `"immich-api"`, etc.
- Container-specific patterns are added to the global patterns

**Merge Overview:**

| Label | Default | `preservePatterns` match | `excludePatterns` match |
|---|---|---|---|
| Defined by the new image | new image value | container value | new image value |
| Only on old container / old image | kept | kept | removed |
| Only in new image | added | added | added |

Run captn with `--log-level debug` to see for every label whether it was added, updated, kept, preserved or excluded.

---

### `[notifiers]`

Global notification settings.

#### `enabled`

Enable/disable all notifications globally.

- **Type:** Boolean
- **Default:** `false`
- **Values:** `true`, `false`

**Example:**
```ini
[notifiers]
enabled = false
```

**Note:** Even if individual notifiers are enabled, they won't work if this is `false`.

#### `sendOn`

Control when update reports are sent.

- **Type:** String
- **Default:** `changes`
- **Values:**
  - `changes` — only when at least one update, failure, skip, error, or warning occurred (recommended)
  - `all` — after every run where at least one container was checked, even if nothing changed

**Example:**
```ini
[notifiers]
sendOn = changes
```

With `sendOn = changes`, a run that checked containers but found no updates, failures, or skips will **not** send Telegram or email notifications.

#### `sendOnDryRun`

Send notifications for dry-run executions.

- **Type:** Boolean
- **Default:** `true`
- **Values:** `true`, `false`

**Example:**
```ini
[notifiers]
sendOnDryRun = false
```

Set to `false` to suppress notifications when running `captn --dry-run`.

#### Update Report Reference

After each update run, captn can send a report via Telegram and/or email. Both channels use the same underlying statistics. This section explains what each part of the report means.

**Summary**

| Counter      | Counts       | Meaning                                                                                              |
| ------------ | ------------ | ---------------------------------------------------------------------------------------------------- |
| **Checked**  | Containers   | Passed rule pre-check and were inspected (metadata and remote tags fetched)                          |
| **Updated**  | Update steps | Successful updates applied or simulated; progressive upgrades produce multiple entries per container |
| **Failed**   | Errors       | Errors recorded during the run (inspect, script, or recreation failures)                             |
| **Skipped**  | Containers   | If a containers assigned rule allows no updates, or registry returned no tags                        |
| **Duration** | Run          | Total elapsed time of the update run                                                                 |

### `[notifiers.telegram]`

Telegram notification configuration.

#### `enabled`

Enable Telegram notifications.

- **Type:** Boolean
- **Default:** `false`
- **Values:** `true`, `false`

**Example:**
```ini
[notifiers.telegram]
enabled = false
```

#### `token`

Telegram bot token from @BotFather.

- **Type:** String
- **Required if enabled**

**Example:**
```ini
[notifiers.telegram]
token = 123456789:ABCdefGHIjklMNOpqrsTUVwxyz
```

**How to get:**
1. Message @BotFather on Telegram
2. Create a new bot with `/newbot`
3. Copy the token provided

#### `chatId`

Telegram chat ID (user or group).

- **Type:** String or Integer
- **Required if enabled**

**Example:**
```ini
[notifiers.telegram]
chatId = 123456789
```

**How to get:**
1. For user: Message @userinfobot on Telegram
2. For group: Add @userinfobot to your group

> **Important:** After creating the bot and setting up captn, open your bot in Telegram and send it a `/start` message. Telegram does not allow bots to initiate conversations — the bot can only send you messages after you have started the chat first.

**Complete Example:**
```ini
[notifiers.telegram]
enabled = true
token = 123456789:ABCdefGHIjklMNOpqrsTUVwxyz
chatId = 123456789
```

---

### `[notifiers.email]`

Email notification configuration using SMTP.

#### `enabled`

Enable email notifications.

- **Type:** Boolean
- **Default:** `false`
- **Values:** `true`, `false`

**Example:**
```ini
[notifiers.email]
enabled = false
```

#### `smtpServer`

SMTP server address.

- **Type:** String
- **Required if enabled**

**Example:**
```ini
[notifiers.email]
smtpServer = smtp.gmail.com
```

#### `smtpPort`

SMTP server port.

- **Type:** Integer
- **Default:** `587`

**Example:**
```ini
[notifiers.email]
smtpPort = 587
```

#### `username`

SMTP username.

- **Type:** String
- **Required if enabled**

**Example:**
```ini
[notifiers.email]
username = your-email@gmail.com
```

#### `password`

SMTP password.

- **Type:** String
- **Required if enabled**

**Example:**
```ini
[notifiers.email]
password = your-app-password
```

#### `fromAddr`

Sender email address.

- **Type:** String
- **Required if enabled**

**Example:**
```ini
[notifiers.email]
fromAddr = captn@yourdomain.com
```

#### `toAddr`

Recipient email address.

- **Type:** String
- **Required if enabled**

**Example:**
```ini
[notifiers.email]
toAddr = admin@yourdomain.com
```

#### `timeout`

SMTP connection timeout in seconds.

- **Type:** Integer
- **Default:** `30`
- **Range:** 10-300 seconds

**Example:**
```ini
[notifiers.email]
timeout = 60
```

**Complete Example:**
```ini
[notifiers.email]
enabled = true
smtpServer = smtp.gmail.com
smtpPort = 587
username = your-email@gmail.com
password = your-app-password
fromAddr = captn@yourdomain.com
toAddr = admin@yourdomain.com
timeout = 60
```

#### Gmail Setup

To use Gmail as your SMTP server:

1. Enable 2-Factor Authentication on your Google account
2. Generate an App Password:
   - Go to Google Account settings
   - Security → 2-Step Verification → App passwords
   - Generate a password for "Mail"
3. Use the App Password in the `password` field
4. Set `smtpServer = smtp.gmail.com` and `smtpPort = 587`

---

### `[assignments]`

Direct rule assignments by container name.

Assign specific update rules to containers by their name.

**Format:**
```ini
[assignments]
container_name = rule_name
```

**Example:**
```ini
[assignments]
# Databases: conservative updates
MariaDB = conservative
PostgreSQL = conservative
mysql-prod = conservative

# Web servers: patch-only
nginx = patch_only
apache = patch_only

# Caches: permissive
redis = permissive
memcached = permissive

# Development: permissive
dev-* = permissive
```

---

### `[rules]`

Rule definitions for update behavior.

Each rule is a JSON object defining update policies.

**Format:**
```ini
[rules]
rule_name = {JSON object}
```

**Example:**
```ini
[rules]
my_custom_rule = {
    "minImageAge": "3h",
    "progressiveUpgrade": true,
    "allow": {
        "major": false,
        "minor": true,
        "patch": true,
        "build": true,
        "digest": true,
        "scheme_change": false
    }
}
```

See [Built-in Rules](#built-in-rules) and [Custom Rules](#custom-rules) sections for detailed information.

---

## Built-in Rules

captn includes several pre-configured rules for common use cases.

### `default`

Conservative approach - no updates allowed by default (safety first).

```json
{
    "minImageAge": "3h",
    "progressiveUpgrade": false,
    "allow": {
        "major": false,
        "minor": false,
        "patch": false,
        "build": false,
        "digest": false,
        "scheme_change": false
    }
}
```

**Use for:** Default safety, requires explicit rule assignment.

### `permissive`

Allows all update types - most permissive rule.

```json
{
    "minImageAge": "3h",
    "progressiveUpgrade": true,
    "allow": {
        "major": true,
        "minor": true,
        "patch": true,
        "build": true,
        "digest": true,
        "scheme_change": false
    }
}
```

**Use for:** Development environments, non-critical services.

### `relaxed`

Allows major, minor, patch updates with conditions.

```json
{
    "minImageAge": "3h",
    "progressiveUpgrade": true,
    "allow": {
        "major": true,
        "minor": true,
        "patch": true,
        "build": true,
        "digest": true,
        "scheme_change": false
    },
    "conditions": {
        "major": {
            "require": ["minor", "patch", "build"]
        }
    }
}
```

**Use for:** Staging environments, services with good testing.

**Note:** Major updates only if minor, patch, and build versions also exist.

### `strict`

Very conservative - no updates allowed (explicit approval required).

```json
{
    "minImageAge": "3h",
    "progressiveUpgrade": false,
    "allow": {
        "major": false,
        "minor": false,
        "patch": false,
        "build": false,
        "digest": false,
        "scheme_change": false
    }
}
```

**Use for:** Critical production services requiring manual updates.

### `patch_only`

Only allows patch updates.

```json
{
    "minImageAge": "3h",
    "progressiveUpgrade": true,
    "allow": {
        "major": false,
        "minor": false,
        "patch": true,
        "build": false,
        "digest": false,
        "scheme_change": false
    }
}
```

**Use for:** Production environments, stable services.

### `security_only`

Patch and digest updates (security focus).

```json
{
    "minImageAge": "3h",
    "progressiveUpgrade": true,
    "allow": {
        "major": false,
        "minor": false,
        "patch": true,
        "build": false,
        "digest": true,
        "scheme_change": false
    }
}
```

**Use for:** Security-critical services.

### `digest_only`

Only digest updates (same tag, different image).

```json
{
    "minImageAge": "24h",
    "progressiveUpgrade": true,
    "allow": {
        "major": false,
        "minor": false,
        "patch": false,
        "build": false,
        "digest": true,
        "scheme_change": false
    }
}
```

**Use for:** Services using rolling tags (e.g., `latest`, `stable`).

### `ci_cd`

Minor, patch, and build updates.

```json
{
    "minImageAge": "3h",
    "progressiveUpgrade": true,
    "allow": {
        "major": false,
        "minor": true,
        "patch": true,
        "build": true,
        "digest": false,
        "scheme_change": false
    },
    "conditions": {
        "minor": {
            "require": ["patch"]
        }
    }
}
```

**Use for:** Development and CI/CD environments.

**Note:** Minor updates only if patch version also exists.

### `conservative`

Patch and build updates with longer image age.

```json
{
    "minImageAge": "24h",
    "progressiveUpgrade": true,
    "allow": {
        "major": false,
        "minor": false,
        "patch": true,
        "build": true,
        "digest": false,
        "scheme_change": false
    },
    "lagPolicy": {
        "major": 1
    }
}
```

**Use for:** Production services with cautious update approach.

**Note:** Stays 1 major version behind latest.

---

## Custom Rules

You can create custom rules tailored to your specific needs.

### Basic Custom Rule

```ini
[rules]
my_rule = {
    "minImageAge": "6h",
    "progressiveUpgrade": true,
    "allow": {
        "major": false,
        "minor": true,
        "patch": true,
        "build": true,
        "digest": true,
        "scheme_change": false
    }
}
```

### Rule with Conditions

```ini
[rules]
conditional_rule = {
    "minImageAge": "3h",
    "progressiveUpgrade": true,
    "allow": {
        "major": true,
        "minor": true,
        "patch": true,
        "build": true,
        "digest": true,
        "scheme_change": false
    },
    "conditions": {
        "major": {
            "require": ["minor", "patch", "build"]
        },
        "minor": {
            "require": ["patch"]
        }
    }
}
```

### Rule with Lag Policy

```ini
[rules]
lagging_rule = {
    "minImageAge": "24h",
    "progressiveUpgrade": true,
    "allow": {
        "major": false,
        "minor": true,
        "patch": true,
        "build": true,
        "digest": false,
        "scheme_change": false
    },
    "lagPolicy": {
        "major": 2,
        "minor": 1
    }
}
```

---

## Rule Properties

### `minImageAge`

Minimum age an image must have before it can be applied.

- **Type:** Duration
- **Required:** Yes
- **Purpose:** Prevents updating to brand-new images that might have issues

**Example:**
```json
"minImageAge": "3h"
```

### `progressiveUpgrade`

Whether to apply multiple version updates progressively.

- **Type:** Boolean
- **Required:** No
- **Default:** `false`

**Options:**
- `true`: Apply all available updates sequentially in a single captn run (1.0 → 1.1 → 1.2 → 2.0)
- `false`: Apply only the next available update per captn run; skip remaining updates until the next run (1.0 → 1.1)

**Example:**
```json
"progressiveUpgrade": true
```

### `allow`

Defines which update types are allowed.

- **Type:** Object
- **Required:** Yes

**Properties:**
- `major`: Major version updates (1.x.x → 2.x.x)
- `minor`: Minor version updates (1.1.x → 1.2.x)
- `patch`: Patch version updates (1.1.1 → 1.1.2)
- `build`: Build version updates (1.1.1-1 → 1.1.1-2)
- `digest`: Digest updates (same tag, different image)
- `scheme_change`: Versioning scheme changes (see below)

**Example:**
```json
"allow": {
    "major": false,
    "minor": true,
    "patch": true,
    "build": true,
    "digest": true,
    "scheme_change": false
}
```

#### Update Type Details

##### Major, Minor, Patch, Build

Standard semantic versioning updates following the `MAJOR.MINOR.PATCH[-BUILD]` format:
- **Major** (1.x.x → 2.x.x): Breaking changes, API incompatibilities
- **Minor** (1.1.x → 1.2.x): New features, backward compatible
- **Patch** (1.1.1 → 1.1.2): Bug fixes, security patches
- **Build** (1.1.1-1 → 1.1.1-2): Build metadata changes

##### Digest

Digest updates occur when the image tag remains the same but the underlying image content has changed:
- Same version tag, different image digest
- Common with rolling tags like `latest`, `stable`, `main`
- Indicates image rebuild or republishing

**Example:**
```
Version: nginx:latest
Old digest: sha256:abc123...
New digest: sha256:def456...
Update type: digest
```

##### Scheme Change

Scheme changes occur when a project switches its versioning strategy. captn detects the following schemes:

**Detected Schemes:**
- **Semantic**: Standard semantic versioning (e.g., `1.2.3`, `2.15.7`)
- **Date**: Date-based versioning (e.g., `2024.01.15`, `2023.12.25`)
- **Numeric**: Simple numeric versioning (e.g., `1`, `2`, `10`)

**Common Scheme Changes:**
- Semantic → Date: `1.2.3` → `2024.01.15`
- Date → Semantic: `2023.12.25` → `1.0.0`
- Numeric → Semantic: `10` → `1.0.0`

**Why This Matters:**

Scheme changes are inherently risky because:
- Version comparison becomes unreliable
- Automatic updates may skip or select wrong versions
- Project may have restructured significantly
- Breaking changes are likely

**Recommendation:** Keep `scheme_change: false` in most rules to prevent automatic updates during scheme transitions. Manually verify and update containers when versioning schemes change.

### `conditions`

Conditional requirements for allowing specific update types.

- **Type:** Object
- **Required:** No

**Format:**
```json
"conditions": {
    "update_type": {
        "require": ["other_update_type1", "other_update_type2"]
    }
}
```

**Purpose:** Only allow an update type if at **least one** of the required update types also exists.

**Example:**
```json
"conditions": {
    "major": {
        "require": ["minor", "patch", "build"]
    },
    "minor": {
        "require": ["patch"]
    }
}
```

**Meaning:**
- Major updates only if minor, patch, **or** build versions also exist
- Minor updates only if patch version also exists

### `lagPolicy`

Stay N versions behind the latest version.

- **Type:** Object
- **Required:** No

**Format:**
```json
"lagPolicy": {
    "major": 1,
    "minor": 2
}
```

**Meaning:**
- Stay 1 major version behind latest
- Stay 2 minor versions behind latest

**Example Scenario:**
- Latest version: 3.5.2
- Major lag: 1 → Allow up to 2.x.x
- Minor lag: 2 → Allow up to 2.3.x

**Example:**
```json
"lagPolicy": {
    "major": 1
}
```

---

## Complete Example

Here's a complete configuration example with all sections:

```ini
# captn Configuration
# ===================

[general]
# Enable dry-run mode (no actual container updates will be performed)
# This is useful for testing and seeing what captn would do without making changes
# Possible values: true, false
# Default: false
dryRun =

# Cron schedule for automatic updates when running in daemon mode
# Format: minute hour day month weekday
# Examples:
#   "30 2 * * *"     - Daily at 2:30 AM
#   "0 */6 * * *"    - Every 6 hours
#   "*/5 * * * *"    - Every 5 minutes
#   "0 2 * * 0"      - Weekly on Sunday at 2:00 AM
# Default: "30 2 * * *" (daily at 2:30 AM)
cronSchedule =

# Maximum time a single captn execution run may take before it is considered hung
# Relevant when running in daemon/scheduler mode; the process is killed after this duration
# Possible values: Duration string
#   Format: number followed by unit: 's' (seconds), 'm' (minutes), 'h' (hours), 'd' (days)
#   Examples: '6h', '30m', '2h'
# Default: "10h"
executionTimeout =

[notifiers]
# Enable/disable all notifications globally
# Possible values: true, false
# Default: false
enabled =
# When to send notifications
# Possible values: changes, all
#   changes - only on updates, failures, skips, errors, or warnings (recommended)
#   all     - after every run with at least one container checked (legacy)
# Default: changes
sendOn =
# Send notifications for dry-run executions
# Possible values: true, false
# Default: true
sendOnDryRun =

[notifiers.telegram]
# Enable Telegram notifications
# Possible values: true, false
# Default: false
enabled =
# Telegram bot token (from @BotFather)
token =
# Telegram chat ID (can be user or group)
chatId =

[notifiers.email]
# Enable email notifications
# This enables SMTP-based email notifications with detailed HTML reports
# Possible values: true, false
# Default: false
enabled =
# SMTP server address
# The hostname or IP address of your SMTP server
# Common examples: smtp.gmail.com, smtp.strato.de, mail.yourdomain.com
# Possible values: String (hostname or IP address)
#   Examples: smtp.gmail.com, smtp.strato.de, mail.yourdomain.com
# Default: ""
smtpServer =
# SMTP server port
# The port number for SMTP communication
# Common ports: 587 (TLS), 465 (SSL), 25 (unencrypted, not recommended)
# Possible values: Integer
#   Common: 587 (TLS), 465 (SSL)
#   Examples: 587, 465, 25
# Default: 587
smtpPort =
# SMTP username
# Your email account username for SMTP authentication
# For Gmail, use your full email address
# For other providers, check their documentation
# Possible values: String
#   Examples: your-email@gmail.com, username@yourdomain.com
# Default: ""
username =
# SMTP password
# Your email account password or app-specific password
# For Gmail, use an App Password (not your regular password)
# For other providers, use your account password or app password
# Possible values: String
#   Examples: your-app-password, your-account-password
# Default: ""
password =
# Sender address
# The email address that will appear as the sender
# Should match your SMTP account or be authorized to send from this address
# Possible values: String (valid email address)
#   Examples: captn@yourdomain.com, your-email@gmail.com
# Default: ""
fromAddr =
# Recipient address
# The email address that will receive the update reports
# Can be the same as fromAddr or a different address
# Possible values: String (valid email address)
#   Examples: admin@yourdomain.com, your-email@gmail.com
# Default: ""
toAddr =
# SMTP connection timeout in seconds
# This prevents the application from hanging if the SMTP server is slow to respond
# Increase this value if you experience timeout issues with slow SMTP servers
# Possible values: Integer
#   Minimum: 10
#   Maximum: 300
#   Examples: 30, 60, 120
# Default: 30
timeout =

[update]
# Delay between container updates to avoid overwhelming the system
# This prevents too many containers from being updated simultaneously
# Possible values: Duration format (number + unit: s=seconds, m=minutes, h=hours, d=days)
#   Minimum: 1s
#   Maximum: -
#   Examples: "30s", "2m", "1h", "24h"
# Default: "2m" (2 minutes)
delayBetweenUpdates =

# Ignore tags whose image is older than the running image
# Protects against tags that look like a higher version but belong to an old
# versioning scheme (e.g. 8.1.2135 published years before 2.14.5). Tags without
# a known creation date are kept and only ordered by version.
# Possible values: true, false
# Default: true
skipOlderTags =

[updateVerification]
# Maximum time to wait for a container to become stable after update
# If container doesn't become stable within this time, it's considered failed
# Possible values: Duration format (number + unit: s=seconds, m=minutes, h=hours, d=days)
#   Minimum: 10s
#   Maximum: -
#   Examples: "60s", "5m", "10m", "30m"
# Default: "480s" (8 minutes)
maxWait =

# Time a container must remain stable before considering the update successful
# This helps ensure the container is truly stable and not just temporarily running
# Possible values: Duration format (number + unit: s=seconds, m=minutes, h=hours, d=days)
#   Minimum: 5s
#   Maximum: -
#   Examples: "10s", "30s", "1m", "2m"
# Default: "15s" (15 seconds)
stableTime =

# Interval between stability checks during update verification
# Shorter intervals provide faster feedback but use more resources
# Possible values: Duration format (number + unit: s=seconds, m=minutes, h=hours, d=days)
#   Minimum: 1s
#   Maximum: -
#   Examples: "2s", "5s", "10s", "30s"
# Default: "5s" (5 seconds)
checkInterval =

# Additional time to wait after container becomes stable before proceeding
# This provides a buffer to catch any late failures
# Possible values: Duration format (number + unit: s=seconds, m=minutes, h=hours, d=days)
#   Minimum: 0s
#   Maximum: -
#   Examples: "5s", "15s", "30s", "1m"
# Default: "15s" (15 seconds)
gracePeriod =

[prune]
# Remove unused Docker images after successful updates
# This helps keep the system clean and save disk space
# Possible values: true, false
# Default: false
removeUnusedImages =

# Remove old stopped containers after successful updates
# This helps maintain a clean container environment
#
# Backup containers are identified by:
# - Container name contains "_bak_cu_" (backup container-updater)
# - Container status is "exited"
# - Container name ends with timestamp format: YYYYMMDD-HHMMSS
# Example backup container names: "myapp_bak_cu_20241201-143022"
#
# Only containers older than minBackupAge and meeting the minimum backup count
# requirements will be removed.
# Possible values: true, false
# Default: true
removeOldContainers =

# Minimum age a backed up container must reach before it can be deleted
# Backup containers younger than this value will always be kept, regardless of other settings
# Possible values: Duration format (number + unit: s=seconds, m=minutes, h=hours, d=days)
#   Minimum: 0s (immediate deletion allowed)
#   Maximum: -
#   Examples: "1h", "6h", "24h", "48h", "7d"
# Default: "48h" (48 hours)
minBackupAge =

# Minimum number of backups to keep for each container
# Even if backups are older than minBackupAge, this many will be preserved
# Possible values: Integer
#   Minimum: 0 (no backups kept)
#   Maximum: -
#   Examples: 0, 1, 3, 5, 10
# Default: 1
minBackupsToKeep =

[selfUpdate]
# Remove helper containers after successful self-updates
# Helper containers are temporary containers created during self-update operations
# to perform the actual update of the captn container itself
# Possible values: true, false
#   true:  Helper container is automatically removed after completion (default)
#   false: Helper container remain for manual inspection
# Default: true
removeHelperContainer =

[preScripts]
# Enable pre-update script execution
# Pre-scripts are executed before container updates and can perform tasks like
# backups, health checks, or other preparatory actions
# Possible values: true, false
# Default: true
enabled =

# Directory containing pre-update scripts
# Scripts can be container-specific (e.g., "myapp_pre.sh") or generic ("pre.sh")
# Container-specific scripts take precedence over generic scripts
# Default: /app/conf/scripts
scriptsDirectory =

# Timeout for pre-script execution in seconds
# If a script doesn't complete within this time, it will be terminated
# Possible values: Duration format (number + unit: s=seconds, m=minutes, h=hours, d=days)
#   Minimum: 0s (immediate deletion allowed)
#   Maximum: -
#   Examples: "30s", "5m", "1h", "1d"
# Default: "5m" (5 minutes)
timeout =

# Whether to continue with the update if pre-script fails
# If false, the update process will be aborted when pre-script fails
# If true, the update will proceed even if pre-script fails
# Possible values: true, false
# Default: false (abort on failure)
continueOnFailure =

[postScripts]
# Enable post-update script execution
# Post-scripts are executed after successful container updates and can perform
# tasks like health checks, notifications, or cleanup actions
# Possible values: true, false
# Default: true
enabled =

# Directory containing post-update scripts
# Scripts can be container-specific (e.g., "myapp_post.sh") or generic ("post.sh")
# Container-specific scripts take precedence over generic scripts
# Default: /app/conf/scripts
scriptsDirectory =

# Timeout for post-script execution in seconds
# If a script doesn't complete within this time, it will be terminated
# Possible values: Duration format (number + unit: s=seconds, m=minutes, h=hours, d=days)
#   Minimum: 0s (immediate deletion allowed)
#   Maximum: -
#   Examples: "30s", "5m", "1h", "1d"
# Default: "5m" (5 minutes)
timeout =

# Whether to rollback the container if post-script fails
# If true, the container will be rolled back to the previous version if post-script fails
# If false, the update will be considered successful even if post-script fails
# Possible values: true, false
# Default: true (rollback on failure)
rollbackOnFailure =

[docker]
# Docker Hub API URL for fetching image metadata
# Usually doesn't need to be changed unless using a custom registry
# Possible values: Valid HTTP/HTTPS URL
#   Examples: "https://registry.hub.docker.com/v2", "https://custom.registry.com/v2"
# Default: "https://registry.hub.docker.com/v2"
apiUrl =

# Maximum number of pages to crawl when searching for images
# Higher values allow finding older images but increase API usage
# Possible values: Integer
#   Minimum: 1
#   Maximum: 1000
#   Examples: 100, 500, 1000
# Default: 1000
pageCrawlLimit =

# Number of images to fetch per API request
# Higher values reduce API calls but increase memory usage
# Possible values: Integer
#   Minimum: 1
#   Maximum: 100
#   Examples: 10, 50, 100
# Default: 100
pageSize =

[ghcr]
# GitHub Container Registry API URL for fetching image metadata
# Usually doesn't need to be changed
# Possible values: Valid HTTP/HTTPS URL
#   Examples: "https://ghcr.io/v2", "https://custom.ghcr.com/v2"
# Default: "https://ghcr.io/v2"
apiUrl =

# Maximum number of pages to crawl when searching for images
# Higher values allow finding older images but increase API usage
# Possible values: Integer
#   Minimum: 1
#   Maximum: 1000
#   Examples: 100, 500, 1000
# Default: 1000
pageCrawlLimit =

# Number of images to fetch per API request
# Higher values reduce API calls but increase memory usage
# Possible values: Integer
#   Minimum: 1
#   Maximum: 100
#   Examples: 10, 50, 100
# Default: 100
pageSize =

# Start the tag crawl near the running tag instead of at the first tag
# Applies to ghcr.io and all other OCI registries (GitLab, Harbor, ...). Avoids
# crawling thousands of unrelated tags (e.g. commit-*) and the rate limits that
# come with it. Falls back to a full crawl when the registry does not support it.
# Possible values: true, false
# Default: true
tagSeek =

# Retries per request after HTTP 429 (rate limit) during the tag crawl
# Waits as long as the registry asks for (Retry-After, max. 60s), otherwise 5s, 10s, 20s, ...
# Possible values: Integer
#   Minimum: 0 (fail immediately)
#   Examples: 0, 3, 5
# Default: 3
rateLimitRetries =

[logging]
# Logging level for captn
# Possible values: DEBUG, INFO, WARNING, ERROR, CRITICAL
#   DEBUG:      Most verbose, shows all details
#   INFO:       Standard information level (recommended)
#   WARNING:    Only warnings and errors
#   ERROR:      Only errors
#   CRITICAL:   Only critical errors
# Default: "INFO"
level =

[registryAuth]
# Enable registry authentication for private container repositories
# This allows captn to authenticate with private registries using credentials
# Possible values: true, false
# Default: false
enabled =

# Path to a JSON file containing registry credentials.
# The file must be a JSON object with two top-level keys: "registries" and "repositories".
# - "registries" maps registry API URLs to their authentication credentials (username/password or token).
# - "repositories" maps specific image repository names to their credentials, which override registry-level credentials.
# Example:
# {
#     "registries": {
#         "https://registry.hub.docker.com/v2": {
#             "username": "your_dockerhub_username",
#             "password": "your_dockerhub_password_or_token"
#         },
#         "https://ghcr.io/v2": {
#             "token": "your_github_personal_access_token"
#         }
#     },
#     "repositories": {
#         "captnio/captn": {
#             "username": "captnio",
#             "password": "specific_token_for_captn"
#         },
#         "myorg/private-repo": {
#             "token": "specific_token_for_private_repo"
#         }
#     }
# }
# If both "registries" and "repositories" are present, repository credentials take precedence for matching images.
# Default: /app/conf/registry-credentials.json
credentialsFile = /app/conf/registry-credentials.json

[envFiltering]
# Enable environment variable filtering during container recreation
# This feature filters out environment variables that come from the image
# and should not be preserved during container updates
# Possible values: true, false
# Default: true
enabled =

# Patterns for environment variables that should be excluded from container recreation
# These variables are typically build-time variables or system variables that
# should not be preserved when recreating containers with new images
# Format: JSON array of string patterns (supports wildcards: *, ?, [])
# Examples: "IMMICH_BUILD_*", "NODE_VERSION", "BUILD_*", "GIT_*"
# Default: None
#
# Examples:
# excludePatterns = [
#     "IMMICH_BUILD_*",
#     "NODE_VERSION"
# ]

# Patterns for environment variables that should always be preserved
# These variables are typically configuration variables that should
# always be kept when recreating containers
# Format: JSON array of string patterns (supports wildcards: *, ?, [])
# Examples: "DB_*", "REDIS_*", "TZ", "PASSWORD"
# Default: None
#
# Examples:
# preservePatterns = [
#     "TZ",
#     "PUID",
#     "PGID",
#     "UMASK",
#     "DB_*"
# ]

# Container-specific environment variable filtering rules
# These rules override the global patterns for specific containers
# Format: JSON object with container names as keys
# Container names are matched using case-insensitive substring matching
# Example: "immich" will match "immich-server", "immich-api", etc.
# Default: None
#
# Examples:
# containerSpecificRules = {
#     "immich": {
#         "excludePatterns": [
#             "IMMICH_BUILD_*",
#             "IMMICH_SOURCE_*",
#             "IMMICH_REPOSITORY_*"
#         ],
#         "preservePatterns": [
#             "IMMICH_ENV",
#             "IMMICH_LOG_LEVEL",
#             "IMMICH_MACHINE_LEARNING_URL"
#         ]
#     }
# }

[labelFiltering]
# Enable label filtering during container recreation
# Labels are always merged: the old image labels form the base set, the labels
# of the old container are kept on top and for the same key the value of the
# new image wins. The patterns below refine this behavior.
# When disabled, the patterns are ignored and only the plain merge applies.
# Possible values: true, false
# Default: true
enabled =

# Patterns for labels whose container value should never be carried over
# The label gets the value of the new image or is removed if the new image
# does not define it (e.g. outdated metadata labels of the old image)
# Format: JSON array of string patterns (supports wildcards: *, ?, [])
# Default: None
#
# Examples:
# excludePatterns = [
#     "org.opencontainers.image.*",
#     "org.label-schema.*"
# ]

# Patterns for labels whose container value should always be kept
# The container value wins, even if the new image defines a different value
# preservePatterns take precedence over excludePatterns
# Format: JSON array of string patterns (supports wildcards: *, ?, [])
# Default: None
#
# Examples:
# preservePatterns = [
#     "traefik.*",
#     "com.docker.compose.*",
#     "captn.*"
# ]

# Container-specific label filtering rules
# These patterns are added to the global patterns for specific containers
# Format: JSON object with container names as keys
# Container names are matched using case-insensitive substring matching
# Example: "immich" will match "immich-server", "immich-api", etc.
# Default: None
#
# Examples:
# containerSpecificRules = {
#     "nextcloud": {
#         "excludePatterns": [
#             "org.opencontainers.image.*"
#         ],
#         "preservePatterns": [
#             "org.opencontainers.image.title"
#         ]
#     }
# }

[assignments]
# Direct rule assignments by container name
# This allows you to assign rules to containers
# Format: container_name = rule_name
#
# Examples:
# MariaDB = conservative
# PostgreSQL = strict
# redis = permissive

[rules]
# Rule definitions for update behavior
# Each rule is a JSON object that defines update policies
# Rules can be referenced by name in container labels or command line

# Default rule - conservative approach
# Only allows patch updates with strict verification
default =       {
                    "minImageAge": "3h",
                    "progressiveUpgrade": false,
                    "allow": {
                        "major": false,
                        "minor": false,
                        "patch": false,
                        "build": false,
                        "digest": false,
                        "scheme_change": false
                    }
                }

# Relaxed rule - allows more updates with progressive upgrade
# Allows major, minor, and patch updates with conditions
relaxed =       {
                    "minImageAge": "3h",
                    "progressiveUpgrade": true,
                    "allow": {
                        "major": true,
                        "minor": true,
                        "patch": true,
                        "build": true,
                        "digest": true,
                        "scheme_change": false
                    },
                    "conditions": {
                        "major": {
                            "require": [
                                "minor",
                                "patch",
                                "build"
                            ]
                        }
                    }
                }

# Permissive rule - allows all update types
# Most permissive rule, use with caution
permissive =    {
                    "minImageAge": "3h",
                    "progressiveUpgrade": true,
                    "allow": {
                        "major": true,
                        "minor": true,
                        "patch": true,
                        "build": true,
                        "digest": true,
                        "scheme_change": false
                    }
                }

# Strict rule - very conservative
# Only allows updates when explicitly configured
strict =        {
                    "minImageAge": "3h",
                    "progressiveUpgrade": false,
                    "allow": {
                        "major": false,
                        "minor": false,
                        "patch": false,
                        "build": false,
                        "digest": false,
                        "scheme_change": false
                    }
                }

# Patch-only rule - only patch updates
# Good for production environments
patch_only =    {
                    "minImageAge": "3h",
                    "progressiveUpgrade": true,
                    "allow": {
                        "major": false,
                        "minor": false,
                        "patch": true,
                        "build": false,
                        "digest": false,
                        "scheme_change": false
                    }
                }

# Security-only rule - patch and digest updates
# Focuses on security updates only
security_only = {
                    "minImageAge": "3h",
                    "progressiveUpgrade": true,
                    "allow": {
                        "major": false,
                        "minor": false,
                        "patch": true,
                        "build": false,
                        "digest": true,
                        "scheme_change": false
                    }
                }

# Digest-only rule - only digest updates
# Focuses on updates that change the image digest only
digest_only =  {
                    "minImageAge": "3h",
                    "progressiveUpgrade": true,
                    "allow": {
                        "major": false,
                        "minor": false,
                        "patch": false,
                        "build": false,
                        "digest": true,
                        "scheme_change": false
                    }
                }

# CI/CD rule - minor, patch, and build updates
# Good for development and CI/CD environments
ci_cd =         {
                    "minImageAge": "3h",
                    "progressiveUpgrade": true,
                    "allow": {
                        "major": false,
                        "minor": true,
                        "patch": true,
                        "build": true,
                        "digest": false,
                        "scheme_change": false
                    },
                    "conditions": {
                        "minor": {
                            "require": [
                                "patch"
                            ]
                        }
                    }
                }

# Conservative rule - patch and build updates with lag
# Conservative approach with longer image age requirement
conservative =  {
                    "minImageAge": "24h",
                    "progressiveUpgrade": true,
                    "allow": {
                        "major": false,
                        "minor": false,
                        "patch": true,
                        "build": true,
                        "digest": false,
                        "scheme_change": false
                    },
                    "lagPolicy": {
                        "major": 1
                    }
                }

```

---

**Next:** [Scripts Guide →](04-Scripts.md)

**Previous:** [← CLI Reference](02-CLI-Reference.md)

