"""Reader components. Their styles live in assets/reader.css."""

import reflex as rx

from .analysis import Analysis
from .models import RecentSearch, SearchResult
from .state import State


def wordmark() -> rx.Component:
    logo = rx.el.span(
        rx.el.img(src="/angle.svg", alt=""), "Angle", class_name="wordmark"
    )
    return rx.el.h1(
        rx.cond(
            State.on_home,
            logo,
            rx.el.button(
                logo,
                on_click=[State.home, rx.set_value("query", "")],
                disabled=State.busy,
                aria_label="Back to search",
            ),
        )
    )


def search_bar() -> rx.Component:
    return rx.el.form(
        rx.icon("search", size=18),
        rx.el.input(
            type="search",
            name="query",
            id="query",
            default_value=rx.cond(State.search, State.search.query, ""),
            placeholder="Search news",
            aria_label="Search news",
            required=True,
            max_length=200,
            pattern=r".*\S.*",
            read_only=State.busy,
        ),
        rx.el.button(
            rx.icon("arrow-right", size=20),
            type="submit",
            aria_label="Search",
            disabled=State.busy,
        ),
        on_submit=State.submit.throttle(300),
        role="search",
        class_name="search-bar",
    )


def history_button() -> rx.Component:
    return rx.el.button(
        rx.icon("history", size=16),
        "Past analyses",
        on_click=State.show_history,
        disabled=State.busy,
        class_name="history",
    )


def show_more(on_click: rx.event.EventType[()]) -> rx.Component:
    return rx.el.button(
        "Show more", on_click=on_click, disabled=State.busy, class_name="more"
    )


def recent_searches() -> rx.Component:
    def row(search: rx.vars.ObjectVar[RecentSearch]) -> rx.Component:
        return rx.el.button(
            rx.icon("history", size=15),
            rx.el.span(search.query),
            rx.moment(date=search.created_at, format="MMM D, HH:mm", interval=0),
            on_click=State.reopen(search.id),
            disabled=State.busy,
        )

    return rx.cond(
        State.recent.searches.length() > 0,
        rx.el.section(
            rx.el.h2("Recent searches"),
            rx.foreach(State.recent.searches, row),
            rx.cond(State.recent.next_before, show_more(State.more_searches)),
            class_name="recent",
        ),
    )


def publisher(source: rx.Component, recommended: rx.Var[bool] | bool) -> rx.Component:
    return rx.el.div(
        source,
        rx.cond(
            recommended,
            rx.el.span(
                rx.el.img(src="/angle.svg", alt=""),
                "Recommended",
                class_name="recommendation",
            ),
        ),
        class_name="publisher",
    )


def analysis(
    item: rx.vars.ObjectVar[Analysis], *, recommended: rx.Var[bool] | bool = False
) -> rx.Component:
    """Keep recommended keyword-only so rx.foreach can't pass the history row index."""
    return rx.el.article(
        rx.el.div(
            publisher(rx.el.strong(item.source), recommended),
            rx.el.span(item.sentiment, class_name=f"sentiment {item.sentiment}"),
            class_name="byline",
        ),
        rx.el.h2(
            rx.el.a(
                item.title,
                rx.icon("arrow-up-right", size=16),
                href=item.url,
                target="_blank",
            )
        ),
        rx.el.p(item.summary),
    )


def past_analyses() -> rx.Component:
    return rx.fragment(
        rx.foreach(State.past.analyses, analysis),
        rx.cond(State.past.next_before, show_more(State.more_analyses)),
    )


def result(item: rx.vars.ObjectVar[SearchResult]) -> rx.Component:
    article = item.article
    action = rx.cond(State.analyzing == item.result_id, "Analyzing…", "Analyze")
    return rx.cond(
        item.analysis,
        analysis(item.analysis.to(Analysis), recommended=item.recommended),
        rx.el.article(
            rx.el.div(
                publisher(
                    rx.el.a(
                        rx.el.strong(article.source.name),
                        rx.icon("arrow-up-right", size=14),
                        href=article.url,
                        target="_blank",
                    ),
                    item.recommended,
                ),
                rx.el.button(
                    rx.el.span(action),
                    aria_label=f"{action} {article.title}",
                    on_click=State.analyze(item.result_id),
                    disabled=State.busy,
                ),
                class_name="byline",
            ),
            rx.el.h2(article.title),
            rx.el.p(article.description),
            class_name="choice",
        ),
    )
