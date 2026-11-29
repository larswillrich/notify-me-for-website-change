#!/usr/bin/env bash
# Builds package/lambda_function_payload.zip for AWS Lambda (python3.12, x86_64) and runs terraform apply.
# Extra arguments are passed to terraform apply, e.g. ./deployLambda.sh -auto-approve
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f config.json ]; then
  echo "config.json not found; create it first (see README)." >&2
  exit 1
fi
# Fail before building anything if the configuration is incomplete or invalid.
python3 -c "import config; config.load_config('config.json')"

rm -rf package
# Wheels are fetched for the Lambda platform, so the build works on macOS/ARM too.
pip3 install -r requirements.txt --target ./package \
  --platform manylinux2014_x86_64 --implementation cp --python-version 3.12 \
  --only-binary=:all: --upgrade

cp runInLambda.py sendMail.py search.py config.py config.json package/

(
  cd package
  zip -r9 lambda_function_payload.zip . -x lambda_function_payload.zip
)

terraform init -input=false
terraform apply "$@"
