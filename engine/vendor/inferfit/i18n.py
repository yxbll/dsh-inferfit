"""Language selection is scoped to a CLI invocation, never to model prompts."""
import argparse
from contextvars import ContextVar
import os

LANGUAGES = ("zh-CN", "en")
LANG = ContextVar("language", default="en" if os.getenv("INFERFIT_LANG","").lower()=="en" else "zh-CN")


def text(zh, en):
    return en if LANG.get()=="en" else zh


def extract(argv):
    parser=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    parser.add_argument("--lang",choices=LANGUAGES,default=LANG.get())
    options,remaining=parser.parse_known_args(argv)
    return options.lang,remaining


def invoke(argv, dispatch):
    lang,rest=extract(argv)
    token=LANG.set(lang)
    try:
        return dispatch(rest)
    finally:
        LANG.reset(token)


def language_help(parser):
    parser.add_argument("--lang",choices=LANGUAGES,help=text("界面与报告语言","Interface and report language"))
