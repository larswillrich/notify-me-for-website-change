# notify-me-for-website-change

Watches a list of web pages and sends you an e-mail as soon as a specific HTML element
appears on one of them, for example "tickets available" or "back in stock".

The checker runs either **locally in a loop through the Tor network** or **once every two hours
on AWS Lambda**, triggered by a CloudWatch schedule. A **command line tool** runs a single check
on demand, e.g. to test the configuration without sending mail.

## Features

- Monitors any number of URLs with one configuration file.
- Matches an HTML element by attribute (e.g. `class="please-find-me"`) and a text it must contain.
- Optional `insideAttr` to restrict the search to a container element (e.g. a calendar widget).
- Sends an e-mail via SMTP over TLS (port 465 by default, configurable) with the matching HTML snippet and the URL.
- Stops as soon as the first match has been reported.
- Skips error pages (HTTP 4xx/5xx) instead of parsing them.
- Command line tool (`cli.py`) with `--dry-run` (report matches without mail), `--config` and `--proxy`.
- Configuration validation: missing keys, invalid URLs, ports and `insideAttr` are reported by name, without printing values.
- Terraform variables for region, schedule, function name, timeout and log retention, plus outputs for the deployed resources.
- Two run modes: local (Tor SOCKS proxy, check every 40 s) and serverless (AWS Lambda + Terraform).
- Offline unit tests for the matching logic, the e-mail format, the configuration handling and the CLI.
- GitHub Actions CI (unit tests, Terraform format and validation) and Dependabot updates for pip, Actions and Terraform.

## How it works

1. Load `config.json` (SMTP settings, URLs, search rule) and validate it.
2. For each URL: download the page. Error responses (HTTP 4xx/5xx) are logged and skipped.
3. Parse the page with BeautifulSoup and find all elements with the configured attribute whose HTML contains the search text.
4. On a match: send one e-mail (or print it in dry-run mode) and stop. Otherwise try the next URL.
5. Errors on a single URL are logged and the run continues with the next URL.

## Tech stack

- Python 3 (standard library `smtplib`, `zoneinfo`, `email`, `argparse`, `unittest`)
- [requests](https://pypi.org/project/requests/) for HTTP, [PySocks](https://pypi.org/project/PySocks/) for SOCKS proxies
- [Beautiful Soup 4](https://pypi.org/project/beautifulsoup4/) for HTML parsing
- [Tor](https://www.torproject.org/) (local mode) and AWS Lambda + CloudWatch Events (cloud mode)
- [Terraform](https://www.terraform.io/) with an S3 backend for the AWS infrastructure
- GitHub Actions for CI

## Project structure

| File | Purpose |
| --- | --- |
| `search.py` | Core logic: HTTP sessions, HTML matching (`find_matching_snippets`), one check run (`do_it`) |
| `sendMail.py` | Builds the e-mail and sends it via SMTP over TLS |
| `config.py` | Loads `config.json`, applies environment overrides, validates required keys and values |
| `cli.py` | Command line entry point for a single check (`--dry-run`, `--config`, `--proxy`) |
| `runInLambda.py` | AWS Lambda handler (`runInLambda.my_handler`) |
| `runLocallyWithTor.py` | Local loop that checks every 40 s through Tor |
| `runLocallyWithTor.sh` | Installs dependencies, configures and starts Tor, then runs the local loop |
| `deployLambda.sh` | Validates the config, builds the Lambda zip (`package/`) and runs `terraform apply` |
| `main.tf` | Terraform: Lambda function, IAM role, CloudWatch rule, log group |
| `variables.tf` | Terraform input variables (region, schedule, function name, timeout, log retention) |
| `outputs.tf` | Terraform outputs (function name and ARN, rule name, log group name) |
| `test_search.py`, `test_config.py`, `test_cli.py` | Offline unit tests |
| `.github/workflows/ci.yml` | CI: unit tests, CLI smoke test, Terraform fmt/validate |
| `.github/dependabot.yml` | Weekly dependency updates (pip, GitHub Actions, Terraform) |
| `requirements.txt` | Python dependencies |

## Prerequisites

- Python 3.9 or newer (3.12 is used for AWS Lambda)
- `pip3`
- For local mode: `tor` installed (e.g. `brew install tor` on macOS) and write access to `/etc/tor/torrc`
- For cloud mode: an AWS account, AWS credentials configured for the AWS CLI/Terraform,
  Terraform, and an S3 bucket plus DynamoDB table for the Terraform state (see `main.tf`)
- An SMTP account that allows sending mail over implicit TLS (port 465)

## Configuration

Create a `config.json` file in the project folder. It is git-ignored because it contains credentials.

```json
{
    "smtp": {
        "senderEmail": "senderEmail@example.com",
        "password": "password",
        "endpoint": "smtp.server.com",
        "receiverEmail": "receiverEmail@example.com",
        "message": "Found it! Yeah!"
    },
    "URLs": [
        "https://www.facebook.com/",
        "https://www.google.de/",
        "https://www.amazon.com/"
    ],
    "search": {
        "attr": {
            "Name": "class",
            "Value": "please-find-me"
        },
        "contains": "I am inside the tag"
    }
}
```

| Key | Description |
| --- | --- |
| `smtp.senderEmail` | Sender address and SMTP login |
| `smtp.password` | SMTP password (can be left out if `NOTIFY_SMTP_PASSWORD` is set) |
| `smtp.endpoint` | SMTP host, used with implicit TLS |
| `smtp.port` | Optional, default `465`, must be an integer from 1 to 65535 |
| `smtp.receiverEmail` | Recipient of the notification |
| `smtp.message` | E-mail subject |
| `URLs` | Non-empty list of `http://` or `https://` pages to check, in order |
| `search.attr.Name` / `search.attr.Value` | Attribute name and value of the element to look for |
| `search.contains` | Text that the element's HTML must contain |
| `search.insideAttr` | Optional: `{ "Name": ..., "Value": ... }` of a container element to search inside |

Environment variables:

| Variable | Description |
| --- | --- |
| `NOTIFY_CONFIG` | Path to a config file other than `config.json` next to the code |
| `NOTIFY_SMTP_PASSWORD` | SMTP password; overrides `smtp.password` from the file |

If required keys are missing or values are invalid, the program stops with an error that names
the keys (never their values).

## Command line tool

```bash
python3 cli.py --dry-run                        # one check, matches are printed, no mail is sent
python3 cli.py --config other.json              # use another config file
python3 cli.py --proxy socks5h://localhost:9050 # route all requests through a proxy (e.g. Tor)
python3 cli.py --help
```

Exit codes: `0` = no match, `1` = match found, `2` = configuration error. Useful for testing the
configuration before deploying.

## Run locally (through Tor)

```bash
# 1. create config.json (see above)
# 2. install tor, then:
./runLocallyWithTor.sh
```

The script installs the Python dependencies, adds the circuit timeouts to `/etc/tor/torrc`
(only once), starts `tor` and waits for the SOCKS port `9050`. It then checks all URLs every
40 seconds until a match has been mailed. Stop it with Ctrl+C.

## Deploy to AWS Lambda

```bash
# 1. create config.json (see above)
# 2. configure AWS credentials and the Terraform backend (bucket/table in main.tf)
./deployLambda.sh                 # add -auto-approve to skip the confirmation
```

`deployLambda.sh` validates `config.json`, builds `package/lambda_function_payload.zip`
(dependencies for the Lambda platform, python3.12, x86_64, plus the code and `config.json`) and then
runs `terraform init` and `terraform apply`. Arguments are passed on to `terraform apply`.

Terraform variables (all optional, defaults shown in `variables.tf`):

| Variable | Default | Description |
| --- | --- | --- |
| `aws_region` | `eu-central-1` | Region of all resources |
| `function_name` | `lambda_function_name` | Lambda name; the log group becomes `/aws/lambda/<name>` |
| `schedule_expression` | `rate(2 hours)` | CloudWatch schedule, `rate(...)` or `cron(...)` |
| `lambda_timeout_seconds` | `120` | Must cover all URL checks (30 s per request) |
| `log_retention_days` | `1` | Log retention in CloudWatch |

Override them with `-var` or a `terraform.tfvars` file (git-ignored). After `apply`, `terraform output`
shows the function name, its ARN, the schedule rule and the log group.

**Note:** `config.json` is packaged into the Lambda zip, so the SMTP password ends up in the
deployment artifact. Keep `package/` private, or move the password into the Lambda environment
(`NOTIFY_SMTP_PASSWORD`) and leave it out of `config.json`.

## Tests

```bash
pip3 install -r requirements.txt
python3 -m unittest -v
```

The tests run offline. HTTP and SMTP are mocked. They cover:

- `test_search.py`: matching (including `insideAttr`), dry-run, error pages, the stop-after-first-match rule, the e-mail format and the SMTP port
- `test_config.py`: loading, the environment password override, missing keys, invalid URLs, ports and `insideAttr`
- `test_cli.py`: exit codes, `--dry-run`, configuration errors and the `--proxy` option

## Continuous integration

`.github/workflows/ci.yml` runs on every push and pull request:

- **python-tests:** installs `requirements.txt` on Python 3.12, runs the unit tests and the CLI help
- **terraform:** checks `terraform fmt -check -recursive`, then `terraform init -backend=false` and `terraform validate`
  (no AWS credentials needed)

Dependabot (`.github/dependabot.yml`) opens weekly pull requests for pip, GitHub Actions and Terraform providers.

## Limitations

- Matching is a plain text check on the element's HTML; there is no JavaScript rendering, so
  content that is only added by client-side scripts is not seen.
- No deduplication across runs: once a match is found, the cloud run mails again on its next
  scheduled execution if the element is still there.
- Local mode writes to `/etc/tor/torrc` and therefore usually needs root.
- The CloudWatch rule keeps its original resource name `every-one-minute` (renaming it would replace
  the rule in an existing deployment), although it runs every two hours.
- Terraform backend settings (bucket, table, key) are hard-coded in `main.tf` because Terraform does
  not allow variables there.

## License

No license file is included in this repository yet, so all rights are reserved by the author.
