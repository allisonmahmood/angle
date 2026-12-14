"""The reader uses the same Python functions as the REST endpoints."""

import asyncio

import reflex as rx
from fastapi import HTTPException

from . import api
from .analysis import Analysis
from .models import RecentSearch, Search


class State(rx.State):
    recent: rx.Field[list[RecentSearch]] = rx.field(default_factory=list)
    next_before: rx.Field[int | None] = rx.field(None)
    search: rx.Field[Search | None] = rx.field(None)
    past: rx.Field[list[Analysis]] = rx.field(default_factory=list)
    searching: rx.Field[bool] = rx.field(False)
    analyzing: rx.Field[int | None] = rx.field(None)
    message: rx.Field[str] = rx.field("")

    @rx.var
    def busy(self) -> bool:
        return self.searching or self.analyzing is not None

    @rx.var
    def on_home(self) -> bool:
        return self.search is None and not self.past

    @rx.event
    async def load_recent(self):
        # Reflex also calls on_load after reconnecting. Keep the open search intact.
        page = await asyncio.to_thread(api.recent_searches)
        self.recent = page.searches
        self.next_before = page.next_before

    @rx.event
    async def show_more(self):
        if self.next_before is not None:
            page = await asyncio.to_thread(api.recent_searches, before=self.next_before)
            self.recent.extend(page.searches)
            self.next_before = page.next_before

    @rx.event
    async def home(self):
        self.search = None
        self.past = []
        self.message = ""
        await self.load_recent()

    @rx.event
    async def show_history(self):
        self.past = await asyncio.to_thread(api.history)
        if not self.past:
            return rx.toast("No past analyses yet.")
        self.search = None
        self.message = ""
        return rx.set_value("query", "")

    def _show_search(self, search: Search):
        self.search = search
        self.past = []
        self.message = "" if search.results else "No articles found."
        return rx.set_value("query", search.query)

    @rx.event
    async def reopen(self, search_id: int):
        search = await asyncio.to_thread(api.get_search, search_id)
        return self._show_search(search)

    @rx.event
    async def submit(self, form: dict[str, str]):
        query = form["query"].strip()
        if not query:
            return

        self.searching = True
        self.message = ""
        yield
        try:
            search = await asyncio.to_thread(api.create_search, query)
            yield self._show_search(search)
        except HTTPException as error:
            await self.home()
            self.message = error.detail
        finally:
            self.searching = False

    @rx.event
    async def analyze(self, result_id: int):
        if self.search is None:
            return

        self.analyzing = result_id
        yield
        try:
            await asyncio.to_thread(api.analyze_result, result_id)
            self.search = await asyncio.to_thread(api.get_search, self.search.id)
        except HTTPException as error:
            yield rx.toast.error(error.detail)
        finally:
            self.analyzing = None
