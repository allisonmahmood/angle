import reflex as rx

from . import metadata, ui
from .api import api
from .state import State


def index() -> rx.Component:
    return rx.el.main(
        rx.el.header(
            ui.wordmark(),
            rx.cond(~State.on_home, ui.history_button()),
        ),
        ui.search_bar(),
        rx.el.p(rx.cond(State.searching, "Searching…", State.message), role="status"),
        rx.cond(State.on_home, rx.fragment(ui.recent_searches(), ui.history_button())),
        rx.cond(State.search, rx.foreach(State.search.results, ui.result)),
        rx.cond(State.past, ui.past_analyses()),
        class_name=rx.cond(State.on_home, "reader home", "reader"),
    )


app = rx.App(api_transformer=api, stylesheets=["/reader.css"])
app.add_page(index, title="Angle", meta=metadata.head, on_load=State.load_recent)
