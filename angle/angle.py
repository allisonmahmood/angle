import asyncio

import reflex as rx

from . import metadata, ui
from .analysis import Analysis
from .api import api, history, search


class State(rx.State):
    results: rx.Field[list[Analysis]] = rx.field(default_factory=list)
    busy: rx.Field[bool] = rx.field(False)
    message: rx.Field[str] = rx.field("")

    @rx.event
    async def show_history(self):
        self.results = await asyncio.to_thread(history)
        self.message = (
            "Past analyses loaded." if self.results else "No past analyses yet."
        )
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
            self.message = (
                "Search results loaded." if self.results else "No articles found."
            )
        finally:
            self.busy = False


def index() -> rx.Component:
    has_results = State.results.length() > 0
    past = ui.history_button(State.show_history, State.busy)
    return rx.el.main(
        rx.el.header(ui.wordmark(), rx.cond(has_results, past)),
        ui.search_bar(State.submit, State.busy),
        rx.cond(~has_results, past),
        rx.el.p(
            rx.cond(State.busy, "Analyzing…", State.message),
            role="status",
            class_name=rx.cond(has_results & ~State.busy, "sr-only", ""),
        ),
        rx.foreach(State.results, ui.result),
        class_name=rx.cond(has_results, "reader", "reader home"),
    )


app = rx.App(api_transformer=api, stylesheets=["/reader.css"])
app.add_page(index, title="Angle", meta=metadata.head)
