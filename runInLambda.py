"""AWS Lambda entry point. Runs one check per invocation (triggered by CloudWatch)."""
import search
from config import load_config

session = search.make_session()
config = load_config()


def my_handler(event, context):
    found = search.do_it(session, config)
    return {"found": found}
