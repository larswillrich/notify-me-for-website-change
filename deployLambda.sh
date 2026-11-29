#!/usr/bin/env bash
# Builds package/lambda_function_payload.zip for AWS Lambda (python3.12, x86_64) and runs terraform apply.
set -euo pipefail
cd "$(dirname "$0")"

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

terraform apply
