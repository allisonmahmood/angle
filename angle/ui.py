"""Reader components. Their styles live in assets/reader.css."""

import reflex as rx

from .analysis import Analysis


def wordmark() -> rx.Component:
    return rx.el.h1(rx.el.img(src="/angle.svg", alt=""), "Angle", class_name="wordmark")


def search_bar(
    on_submit: rx.event.EventCallback[dict[str, str]], busy: rx.Var[bool]
) -> rx.Component:
    return rx.el.form(
        rx.icon("search", size=18),
        rx.el.input(
            type="search",
            name="query",
            id="query",  # show_history clears the field by ID.
            placeholder="Search news",
            aria_label="Search news",
            required=True,
            pattern=r".*\S.*",
            read_only=busy,
        ),
        rx.el.button(
            rx.icon("arrow-right", size=20),
            type="submit",
            aria_label="Search",
            disabled=busy,
        ),
        on_submit=on_submit,
        role="search",
        class_name="search-bar",
    )


def history_button(
    on_click: rx.event.EventCallback[()], busy: rx.Var[bool]
) -> rx.Component:
    return rx.el.button(
        rx.icon("history", size=16),
        "Past analyses",
        on_click=on_click,
        disabled=busy,
        class_name="history",
    )


def headline(title: rx.Var[str], url: rx.Var[str]) -> rx.Component:
    return rx.el.h2(
        rx.el.a(title, rx.icon("arrow-up-right", size=16), href=url, target="_blank")
    )


def result(item: rx.vars.ObjectVar[Analysis]) -> rx.Component:
    return rx.el.article(
        rx.el.div(
            rx.el.strong(item.source),
            rx.el.span(item.sentiment, class_name=f"sentiment {item.sentiment}"),
            class_name="byline",
        ),
        headline(item.title, item.url),
        rx.el.p(item.summary),
    )
