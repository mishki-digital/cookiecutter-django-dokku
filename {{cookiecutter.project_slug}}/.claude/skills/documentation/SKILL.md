---
name: documentation
description: Write, extend, build and publish the documentation of this site - the Sphinx docs in docs/ with a guide for content managers and pages for developers, a local preview server, building and deploying. Use to preview, build or deploy the docs, after a plugin, page template or editing workflow was added or changed, when editors need instructions, or when the guide does not build or is out of date on the server.
---

# Documentation

## Preview, build, deploy

| Task | Command |
|---|---|
| **Preview while writing**, on http://localhost:8001, updated on every change | `nim docs_live robot.nims` |
| **Build** into `docs/build/html` | `nim build_docs robot.nims` |
| **Build and upload** to the server | `nim deploy_docs robot.nims`, or `nim deploy_docs robot.nims live` |

Run them in the project's root folder. They install Sphinx by themselves. Stop the
preview with Ctrl+C. Without nim, the preview is:

```shell
uv run --group docs sphinx-autobuild docs/source docs/build/html --port 8001
```

The local Django site shows the last build at http://localhost:8000/en/admin/docs/,
for logged-in staff.

**Check before deploying.** The normal build also succeeds with mistakes in the pages.
This one reports them all and fails (pages missing in a list, broken links between
pages, missing pictures):

```shell
uv run --group docs sphinx-build -M html docs/source docs/build -W --keep-going
```

**Deploying:**

- `nim deploy` does **not** update the documentation. Run `deploy_docs` after a deploy
  that changed something for editors, and after an update of milton.
- Without an environment it goes to `dev`. It replaces the whole documentation there.
- It needs `rsync` on your computer, which Windows does not have by itself (WSL has
  it), and on the server the storage folder that `nim create_and_link_statics` creates.
- Afterwards open `/admin/docs/` on the site and look at the changed page.

The build is never committed. Commit `docs/source/` together with the change it
describes.

## What belongs where

| For | Where |
|---|---|
| Editors: how do I do this in the CMS? | `docs/source/`, served to staff at `/admin/docs/` |
| Developers: how the site's own plugins are built | `docs/source/developer/`, on the same site |
| Developers: setup and commands | `README.md` |
| Rules for work on the code | `CLAUDE.md`, and skills for longer procedures |
| milton's plugins | Nowhere here: the guide takes them from the installed milton |

Every staff account can read all of `docs/`, the developer pages too. No passwords, server addresses or
internal notes.

Do not touch:

- `docs/source/content/plugins/milton/`: written again on every build, not in git. Something wrong in it
  is changed in the milton repository.
- `docs/build/`: the result, not in git either.

## What to write about

The guide should answer what milton's part cannot know:

- who publishes, and how a page gets from draft to live
- the page templates of this site, and when to take which
- the site's own plugins
- types and themes that this site added to milton's plugins, with a picture of each
- recurring tasks, step by step: a news entry, a team member, an exchanged image
- rules of the design: image sizes, text lengths, tone

Read the code before you describe something: form labels in `models.py` and
`cms_plugins.py`, `CMS_TEMPLATES`, `web/settings/sections/milton.py`, and what the editors'
group may do (`web/settings/sections/permissions.py`). If you do not know how the
client works, ask; do not invent a workflow.

## How to write for editors

- For people who know the site but no code. No class names, no HTML, no "instance"
  or "placeholder".
- Name buttons and fields **exactly** as on the screen, in bold, in the language of
  the admin the editors use.
- A task is a numbered list with one action per step, and ends with what they
  should see.
- Say what a choice is good for, not only that it exists.
- Short pages. One plugin or one task each.

## A plugin has two entries

Every plugin of this project has both. A plugin without them is not finished.

| Entry | File | Contains |
|---|---|---|
| Content managers | `docs/source/content/plugins/quote.rst` | What it is, when to use it, how to use it step by step, every field, a screenshot of the **form** and one of the **result on the site** |
| Developers | `docs/source/developer/plugins/quote.rst` | How it is built, settings, what depends on it, what to watch out for |

### Entry for content managers

```rst
Quote
=====

A quote shows what somebody said, with their name and, if you like, a
picture. Use it for one or two sentences; longer texts are better in a text
plugin.

.. figure:: ../../images/quote/example.png
   :alt: A quote with the picture and name of a person
   :width: 100%

   A quote on the website.

Adding a quote
--------------

#. Open the page, click **Edit** and open the **Structure** view.
#. Click the plus sign of the column where the quote should appear, and choose
   **Quote**.
#. Enter the text and the name, and choose a picture.
#. Click **Save**. The quote appears on the page.

The form
--------

.. figure:: ../../images/quote/form.png
   :alt: The form of the Quote plugin
   :width: 100%

Quote
   The text, without quotation marks.

Name
   Who said it. Can be left empty.

Image
   A picture of the person from the media library.

Tips
----

* Ask before you publish a person's picture and name.
```

### Entry for developers

```rst
Quote
=====

:App: ``web/apps/quotes``
:Plugin: ``QuotePlugin``, model ``Quote``
:Styles: ``web/static/styles/components/_quote.scss``
:For editors: :doc:`../../content/plugins/quote`

Purpose
-------

Why the plugin exists and why no installed plugin does the job.

How it works
------------

Base classes, templates, which plugins it can hold or must be inside of,
scripts. What the code does not say by itself; do not repeat the list of
fields.

Settings
--------

Settings and permissions it needs, types and themes, size sets.

Watch out
---------

Caching, relations that are copied, data from other models or services, and
decisions that look odd but have a reason.
```

### Add them to the lists

In `docs/source/content/plugins/index.rst`, before milton's chapter:

```rst
.. toctree::
   :maxdepth: 2

   quote
   milton/index
```

In `docs/source/developer/plugins/index.rst`, for the first plugin replacing the comment there:

```rst
.. toctree::
   :maxdepth: 1

   quote
```

When a plugin changes, update both entries and the screenshots in the same commit.
When it is removed, remove them.

## Other pages

A how-to goes to `docs/source/content/howto/`, with an `index.rst` of its own that is listed in
`docs/source/index.rst`.

Link to other pages with `` :doc:`quote` ``, and into milton's part with
`` :doc:`milton/content/card` `` (the path is relative to the page).

## Screenshots

- In `docs/source/images/<page>/`, as PNG, about 1200 px wide, cut to what matters.
- From a local or staging site with example content. No real names, addresses or drafts.
- Always with an `:alt:` text. The text must be understandable without the picture.
- For a plugin both are required: `form.png`, the editing form filled in with an example,
  and `example.png`, the result on the site as a visitor sees it, without the toolbar.
- Take the form with an editor's account. A superuser sees more.

With a browser at hand, take them yourself from the local site. If you cannot, do not
use a placeholder and do not call the page finished: leave the figures in, so that the
check above reports them, and tell the user exactly which pictures are missing.

## Another language

The guide is in the language of `language` in `docs/source/conf.py`. If editors need only one
language, write your pages in it. milton's pages are in English; their translation
works as described in `conf.py`, with files in `docs/source/locale/`, which are committed.
Translate only if somebody keeps it up to date: an old translation is worse than an
English page.
