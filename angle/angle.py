import asyncio

import reflex as rx

from .analysis import Analysis
from .api import api, history, search


class State(rx.State):
    query: str = ""
    results: list[Analysis] = []
    busy: bool = False
    message: str = ""

    @rx.event
    def set_query(self, value: str):
        self.query = value

    @rx.event
    async def load(self):
        self.results = await asyncio.to_thread(history)

    @rx.event
    async def submit(self):
        query = self.query.strip()
        if not query or self.busy:
            return

        self.busy = True
        self.message = ""
        yield
        try:
            matches = await asyncio.to_thread(search, query)
            ids = {item.article_id for item in matches}
            self.results = matches + [old for old in self.results if old.article_id not in ids]
            if not matches:
                self.message = "No articles found."
        finally:
            self.busy = False


def result(item: Analysis) -> rx.Component:
    return rx.vstack(
        rx.link(item.title, href=item.url, is_external=True),
        rx.text(item.summary),
        rx.text(item.source, " · ", item.sentiment),
        rx.divider(),
        spacing="1",
    )


def index() -> rx.Component:
    return rx.container(
        rx.vstack(
            rx.heading("Angle"),
            rx.hstack(
                rx.input(placeholder="Search news", on_change=State.set_query, flex="1"),
                rx.button("Search", on_click=State.submit, disabled=State.busy),
                width="100%",
            ),
            rx.cond(State.busy, rx.text("Analyzing…"), rx.text(State.message)),
            rx.foreach(State.results, result),
            align="stretch",
            spacing="4",
        ),
        size="2",
        padding="2em",
    )


app = rx.App(api_transformer=api)
app.add_page(index, on_load=State.load)
