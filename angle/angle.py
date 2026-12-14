import asyncio

import reflex as rx

from . import ui
from .analysis import Analysis
from .api import api, history, search


class State(rx.State):
    results: list[Analysis] = []
    busy: bool = False
    message: str = ""

    @rx.event
    async def show_history(self):
        self.results = await asyncio.to_thread(history)
        self.message = "" if self.results else "No past analyses yet."
        return rx.set_value("query", "")

    @rx.event
    async def submit(self, form: dict[str, str]):
        query = form["query"].strip()
        if not query or self.busy:
            return

        self.busy = True
        self.message = ""
        yield
        try:
            self.results = await asyncio.to_thread(search, query)
            if not self.results:
                self.message = "No articles found."
        finally:
            self.busy = False


def index() -> rx.Component:
    return rx.el.main(
        ui.wordmark(),
        ui.search_bar(State.submit, State.busy),
        ui.history_button(State.show_history, State.busy),
        rx.el.p(rx.cond(State.busy, "Analyzing…", State.message), role="status"),
        rx.foreach(State.results, ui.result),
        class_name=rx.cond(State.results, "reader", "reader home"),
    )


app = rx.App(api_transformer=api, stylesheets=["/reader.css"])
app.add_page(index, title="Angle")
