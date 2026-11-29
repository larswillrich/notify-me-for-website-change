# notify-me-for-website-change

Watches a list of web pages and sends you an e-mail as soon as a specific HTML element
appears on one of them, for example "tickets available" or "back in stock".

The checker runs either **locally in a loop through the Tor network** or **once every two hours
on AWS Lambda**, triggered by a CloudWatch schedule.

## Features

- Monitors any number of URLs with one configuration file.
- Matches an HTML element by attribute (e.g. `class="please-find-me"`) and a text it must contain.
- Optional `insideAttr` to restrict the search to a container element (e.g. a calendar widget).
- Sends an e-mail via SMTP over TLS (port 465 by default) with the matching HTML snippet and the URL.
- Stops as soon as the first match has been reported.
- Two run modes: local (Tor SOCKS proxy, check every 40 s) and serverless (AWS Lambda + Terraform).
- Offline unit tests for the matching logic, the e-mail format and the configuration handling.

## How it works

1. Load `config.json` (SMTP settings, URLs, search rule).
2. For each URL: download the page and parse it with BeautifulSoup.
3. Find all elements with the configured attribute and check whether their HTML contains the search text.
4. On a match: send one e-mail and stop. Otherwise try the next URL.
5. Errors on a single URL are logged and the run continues with the next URL.

## Tech stack

- Python 3 (standard library `smtplib`, `zoneinfo`, `email`)
- [requests](https://pypi.org/project/requests/) for HTTP, [PySocks](https://pypi.org/project/PySocks/) for SOCKS proxies
- [Beautiful Soup 4](https://pypi.org/project/beautifulsoup4/) for HTML parsing
- [Tor](https://www.torproject.org/) (local mode) and AWS Lambda + CloudWatch Events (cloud mode)
- [Terraform](https://www.terraform.io/) with an S3 backend for the AWS infrastructure

## Project structure

| File | Purpose |
| --- | --- |
| `search.py` | Core logic: HTTP sessions, HTML matching, one check run (`do_it`) |
| `sendMail.py` | Builds the e-mail and sends it via SMTP over TLS |
| `config.py` | Loads `config.json`, applies environment overrides, validates required keys |
| `runInLambda.py` | AWS Lambda handler (`runInLambda.my_handler`) |
| `runLocallyWithTor.py` | Local loop that checks every 40 s through Tor |
| `runLocallyWithTor.sh` | Installs dependencies, configures and starts Tor, then runs the local loop |
| `deployLambda.sh` | Builds the Lambda zip (`package/`) and runs `terraform apply` |
| `main.tf` | Terraform: Lambda function, IAM role, CloudWatch rule (every 2 hours), log group |
| `test_search.py` | Offline unit tests |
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
| `smtp.port` | Optional, default `465` |
| `smtp.receiverEmail` | Recipient of the notification |
| `smtp.message` | E-mail subject |
| `URLs` | Pages to check, in order |
| `search.attr.Name` / `search.attr.Value` | Attribute name and value of the element to look for |
| `search.contains` | Text that the element's HTML must contain |
| `search.insideAttr` | Optional: `{ "Name": ..., "Value": ... }` of a container element to search inside |

Environment variables:

| Variable | Description |
| --- | --- |
| `NOTIFY_CONFIG` | Path to a config file other than `config.json` next to the code |
| `NOTIFY_SMTP_PASSWORD` | SMTP password; overrides `smtp.password` from the file |

If required keys are missing, the program stops with an error that names the keys (never their values).

## Run locally (through Tor)

```bash
# 1. create config.json (see above)
# 2. install tor, then:
./runLocallyWithTor.sh
```

The script installs the Python dependencies, adds the circuit timeouts to `/etc/tor/torrc`
(only once), starts `tor` and waits for the SOCKS port `9050`. It then checks all URLs every
40 seconds until a match has been mailed. Stop it with Ctrl+C.

For a single check without Tor, run `python3 -c "import search, config; print(search.do_it(search.make_session(), config.load_config()))"`.

## Deploy to AWS Lambda

```bash
# 1. create config.json (see above)
# 2. configure AWS credentials and the Terraform backend (bucket/table in main.tf)
./deployLambda.sh
```

`deployLambda.sh` builds `package/lambda_function_payload.zip` (dependencies for the Lambda
platform, python3.12, x86_64, plus the code and `config.json`) and then runs `terraform apply`.
The CloudWatch rule runs the check every two hours; logs are kept for one day.

**Note:** `config.json` is packaged into the Lambda zip, so the SMTP password ends up in the
deployment artifact. Keep `package/` private, or move the password into the Lambda environment
(`NOTIFY_SMTP_PASSWORD`) and leave it out of `config.json`.

## Tests

```bash
pip3 install -r requirements.txt
python3 -m unittest -v
```

The tests run offline. HTTP and SMTP are mocked.

## Limitations

- Matching is a plain text check on the element's HTML; there is no JavaScript rendering, so
  content that is only added by client-side scripts is not seen.
- No deduplication across runs: once a match is found, the cloud run mails again on its next
  scheduled execution if the element is still there.
- Local mode writes to `/etc/tor/torrc` and therefore usually needs root.

## License

No license file is included in this repository yet, so all rights are reserved by the author.
