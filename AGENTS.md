# Angle

I'm Allison. Angle is a little project I'm building as part of an engineering case study.

The idea is to let people search for news, pick a few articles and compare how different publications cover the same story. We use AI to summarize the articles and analyze their sentiment.

We're building this in Python with Reflex, FastAPI, PostgreSQL and OpenAI. We use uv for dependency management and Railway for deployment.

# A little context

There's something quite important to understand about this project.

I'm going to have to sit down and work on this codebase by hand, without access to AI. I'll have access to documentation, but that's about it.

**The most important developer experience to optimize for here is mine as a human being.**

I want to be able to open the project, understand what's going on, find where I need to make a change and make it without having to understand half the codebase first.

Keep that in mind with every decision you make.

# Writing code

- Channel some serious YAGNI energy here.
- I love simple solutions to complex problems. Take the time to find them.
- Write clean, idiomatic Python. Take advantage of type hints.
- Modularize things in a way that makes it obvious where functionality lives.
- Keep the business logic in ordinary Python wherever possible.
- Think twice before introducing another dependency. That's another thing I might have to learn.
- Avoid abstractions for problems we don't have yet. We can always add them later.
- Comments are great. Particularly when they help me understand why something works the way it does. Keep them concise and up to date.

A good sanity check is to ask yourself whether I'd be happy writing the code you're about to write myself, with nothing but the docs open.

# Agent tooling

You're welcome to build out whatever testing, tooling and development environments you need to do a great job.

**Anything specific to you as an agent lives in `agent/`.**

This includes your test suites, fixtures, harnesses, scripts and any additional development tooling you need.

I want my experience of running and working on the app to be as simple as possible. Keep agent-specific dependencies and checks out of my normal development workflow.

Research, planning documents, scratch work and other temporary stuff live outside the repo entirely. Let's keep the repo clean.

# Reviews

Include screenshots of the working app in every UI pull request. Show the affected states on desktop and mobile.

Unlike most of my other projects, we don't have automated review bots on GitHub here. We'll handle reviews ourselves.

When preparing a PR for review, use the following agents.

| Model | Effort | Responsibility |
|---|---|---|
| Fable 5.2 | High | General code review, correctness, bugs and edge cases |
| Neon | High | Simplicity, readability and YAGNI |
| Grok 4.7 | High | Simplicity, readability and YAGNI |

Have Neon and Grok review the changes independently. I want them thinking about how easy this code will be for a human to understand, modify and extend.

Some particularly good questions for them to ask:

- What can we delete?
- What have we overengineered?
- Where would someone reasonably expect to find this functionality?
- Could we achieve the same thing with something considerably simpler?
- How painful would it be to modify this by hand?

Use your judgment when addressing feedback. Review agents are perfectly capable of suggesting a bunch of unnecessary complexity themselves.

If a requested reviewer is unavailable, tell me.
